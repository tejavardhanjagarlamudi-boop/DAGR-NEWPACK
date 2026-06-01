from dataclasses import dataclass, field, asdict
from enum import Enum as EnumType
from typing import List, Dict, Any, Optional, Type
from networkx import topological_sort
from networkx import DiGraph
import json
from template.block_template import BlockTemplate
from runtime.execution_status import ExecutionStatus
from runtime.dag.exceptions import InvalidStateTransitionError
from pydantic import BaseModel

@dataclass
class DAGNode:
    id: str
    name: str
    description: str
    blockId: str
    inputs: Optional[Dict[str, Any]] = None
    inputs_model: Optional[BaseModel] = None
    outputs_model: Optional[BaseModel] = None
    block_instance: Optional[BlockTemplate] = None
    execution_status: Optional[ExecutionStatus] = ExecutionStatus.PENDING
    execution_error: Optional[str] = None
    execution_time_ms: Optional[int] = None
    
    def _transition_to(self, new_status: ExecutionStatus):
        """Enforce valid state transitions for node."""
        current = self.execution_status or ExecutionStatus.PENDING
        
        # Define valid transitions
        valid_transitions = {
            ExecutionStatus.PENDING: [ExecutionStatus.RUNNING, ExecutionStatus.SKIPPED],
            ExecutionStatus.RUNNING: [ExecutionStatus.COMPLETED, ExecutionStatus.FAILED],
            ExecutionStatus.SKIPPED: [],  # Terminal state
            ExecutionStatus.COMPLETED: [],  # Terminal state
            ExecutionStatus.FAILED: [],  # Terminal state
        }
        
        if new_status not in valid_transitions.get(current, []):
            raise InvalidStateTransitionError(
                current_state=current.value,
                attempted_transition=new_status.value,
                message=f"Node {self.id}: Cannot transition from {current.value} to {new_status.value}"
            )
        
        self.execution_status = new_status
    
    def can_execute(self) -> bool:
        """Check if node is ready to execute (must be in PENDING state)."""
        return self.execution_status == ExecutionStatus.PENDING
    
    def execute(self) -> Optional[BaseModel]:
        """Execute the node by getting the block, validating inputs, executing, and validating outputs."""
        # Lazy import to avoid circular dependencies
        try:
            from runtime.library import Library
        except ImportError:
            # Try alternative import path
            import sys
            import os
            runtime_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            if runtime_dir not in sys.path:
                sys.path.insert(0, runtime_dir)
            from runtime.library import Library
        
        # Enforce state machine: must be PENDING to execute
        if not self.can_execute():
            raise InvalidStateTransitionError(
                current_state=(self.execution_status or ExecutionStatus.PENDING).value,
                attempted_transition=ExecutionStatus.RUNNING.value,
                message=f"Node {self.id} cannot execute: not in PENDING state"
            )
        
        try:
            # Transition to RUNNING
            self._transition_to(ExecutionStatus.RUNNING)
            
            # Get block instance from Library (should already be validated, but keep for safety)
            library = Library()
            block = library.get_block_by_id(self.blockId)
            
            if block is None:
                raise ValueError(f"Block with id '{self.blockId}' not found in library")
            
            self.block_instance = block

            # Prepare inputs for execution (validation will happen in _extract_inputs)
            if self.inputs is None:
                self.inputs = {}
            
            # Execute the block with inputs as kwargs (validation happens in _extract_inputs)
            result = block.execute(**self.inputs)
            
            # Store inputs_model for reference (extracted by _extract_inputs during execution)
            # Note: This is set after execution for potential debugging/reference
            # The actual validation happens inside block.execute() via _extract_inputs()
            
            # Validate that result matches the block's output schema
            output_schema_class = block.get_block_outputs()
            
            if not issubclass(output_schema_class, BaseModel):
                raise TypeError(f"Block {self.blockId} get_block_outputs() must return a BaseModel class")
            
            # If result is not already a BaseModel instance, validate it
            if not isinstance(result, BaseModel):
                self.outputs_model = output_schema_class.model_validate(result)
            else:
                # Validate it's the correct type
                if not isinstance(result, output_schema_class):
                    # Try to convert it
                    self.outputs_model = output_schema_class.model_validate(result.model_dump())
                else:
                    self.outputs_model = result
            
            # Transition to COMPLETED
            self._transition_to(ExecutionStatus.COMPLETED)
            return self.outputs_model
            
        except Exception as e:
            # Transition to FAILED
            self._transition_to(ExecutionStatus.FAILED)
            self.execution_error = str(e)
            raise


class TransitionDAGNode(DAGNode):
    """
    DAG node representing a transition between two blocks (output → input).
    Holds source/target node ids and data_transformation_config; applies
    config to the transition block in execute().
    """

    def __init__(
        self,
        id: str,
        source_node_id: str,
        target_node_id: str,
        data_transformation_config: str,
    ):
        self.source_node_id = source_node_id
        self.target_node_id = target_node_id
        self.data_transformation_config = data_transformation_config
        name = f"Transition: {source_node_id} → {target_node_id}"
        description = f"Map output of '{source_node_id}' to input of '{target_node_id}'"
        super().__init__(
            id=id,
            name=name,
            description=description,
            blockId="transition",
        )

    def execute(self) -> Optional[BaseModel]:
        """Set transition block config from this node's data_transformation_config, then run block."""
        try:
            from runtime.library import Library
        except ImportError:
            import sys
            import os
            runtime_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            if runtime_dir not in sys.path:
                sys.path.insert(0, runtime_dir)
            from runtime.library import Library
        library = Library()
        block = library.get_block_by_id(self.blockId)
        if block is not None:
            config_cls = block.get_block_config()
            block.set_config(config_cls(data_transformation_config=self.data_transformation_config))
        return super().execute()


@dataclass
class Edge:
    source: str
    target: str

@dataclass
class DAG:
    nodes: Dict[str, DAGNode] = field(default_factory=dict)
    edges: List[Edge] = field(default_factory=list)
    dag_status: Optional[ExecutionStatus] = None
    validation_errors: List[str] = field(default_factory=list)


    def _transition_to(self, new_status: ExecutionStatus):
        """Enforce valid state transitions for DAG."""
        current = self.dag_status
        
        # Define valid transitions
        valid_transitions = {
            None: [ExecutionStatus.VALIDATING],  # Initial state
            ExecutionStatus.VALIDATING: [ExecutionStatus.PENDING, ExecutionStatus.FAILED, ExecutionStatus.VALIDATING],
            ExecutionStatus.PENDING: [ExecutionStatus.RUNNING, ExecutionStatus.VALIDATING],
            ExecutionStatus.RUNNING: [ExecutionStatus.COMPLETED, ExecutionStatus.FAILED],
            ExecutionStatus.COMPLETED: [],  # Terminal state
            ExecutionStatus.FAILED: [],  # Terminal state
        }
        
        if current is None:
            # Allow transition from None to VALIDATING
            if new_status == ExecutionStatus.VALIDATING:
                self.dag_status = new_status
                return
        elif new_status not in valid_transitions.get(current, []):
            raise InvalidStateTransitionError(
                current_state=current.value if current else "None",
                attempted_transition=new_status.value,
                message=f"DAG: Cannot transition from {current.value if current else 'None'} to {new_status.value}"
            )
        
        self.dag_status = new_status
    
    def validate(self):
        """Mark DAG as validating (called before validation starts)."""
        self._transition_to(ExecutionStatus.VALIDATING)
    
    def queue_for_execution(self):
        """Mark DAG as pending (queued for execution after successful validation)."""
        self._transition_to(ExecutionStatus.PENDING)
        # Set all nodes to PENDING state
        for node in self.nodes.values():
            node.execution_status = ExecutionStatus.PENDING
    
    def start_execution(self):
        """Mark DAG as running (execution started from queue)."""
        self._transition_to(ExecutionStatus.RUNNING)
    
    def mark_completed(self):
        """Mark DAG as completed (all nodes executed successfully)."""
        self._transition_to(ExecutionStatus.COMPLETED)
    
    def mark_failed(self, error: Optional[str] = None):
        """Mark DAG as failed."""
        self._transition_to(ExecutionStatus.FAILED)
        if error:
            self.validation_errors.append(error)

    def execute(self):
        for node in self.nodes.values():
            node.execute()

    def add_node(self, node: DAGNode):
        self.nodes[node.id] = node

    def add_edge(self, edge: Edge):
        self.edges.append(edge)

    def create_graph(self) -> DiGraph:
        graph: DiGraph = DiGraph()
        for node in self.nodes.values():
            graph.add_node(node.id, name=node.name, description=node.description)
        for edge in self.edges:
            graph.add_edge(edge.source, edge.target)
        return graph

    def get_results(self) -> Dict[str, Dict[str, Any]]:
        """Get serialized results from all nodes."""
        results: Dict[str, Dict[str, Any]] = {}
        for node in self.nodes.values():
            status = node.execution_status or ExecutionStatus.PENDING
            node_result: Dict[str, Any] = {
                "status": status.value if isinstance(status, ExecutionStatus) else status,
                "outputs": None,
                "error": node.execution_error,
                "execution_time_ms": node.execution_time_ms
            }
            
            if node.outputs_model is not None:
                # If outputs_model is a Pydantic model, use model_dump(), otherwise use asdict()
                if isinstance(node.outputs_model, BaseModel):
                    node_result["outputs"] = node.outputs_model.model_dump()
                else:
                    node_result["outputs"] = asdict(node.outputs_model) if hasattr(node.outputs_model, '__dict__') else node.outputs_model
            
            results[node.id] = node_result
        return results

    def get_execution_order(self) -> List[DAGNode]:
        graph = self.create_graph()
        node_ids = list(topological_sort(graph))
        return [self.nodes[node_id] for node_id in node_ids]


    def serialize(self) -> str:
        """Serialize DAG to JSON string."""
        def serialize_obj(obj):
            """Recursively serialize objects, handling dataclasses, Pydantic models, and enums."""
            if isinstance(obj, BaseModel):
                return obj.model_dump()
            if isinstance(obj, EnumType):
                return obj.value
            if hasattr(obj, '__dict__'):
                # Handle dataclasses and regular objects
                if hasattr(obj, '__dataclass_fields__'):
                    return {k: serialize_obj(v) for k, v in asdict(obj).items()}
                return {k: serialize_obj(v) for k, v in obj.__dict__.items()}
            if isinstance(obj, dict):
                return {k: serialize_obj(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [serialize_obj(item) for item in obj]
            if isinstance(obj, (str, int, float, bool, type(None))):
                return obj
            return str(obj)
        
        dag_dict = {
            "nodes": {node_id: serialize_obj(node) for node_id, node in self.nodes.items()},
            "edges": [serialize_obj(edge) for edge in self.edges]
        }
        return json.dumps(dag_dict)