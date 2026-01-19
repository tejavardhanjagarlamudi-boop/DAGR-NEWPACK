from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional, Type
from networkx import topological_sort
from networkx import DiGraph
import json
from template.block_template import BlockTemplate
from runtime.execution_status import ExecutionStatus
from pydantic import BaseModel

@dataclass
class Node:
    id: str
    name: str
    description: str
    blockId: str
    inputs: Optional[Dict[str, Any]] = None
    inputs_model: Optional[BaseModel] = None
    outputs_model: Optional[BaseModel] = None
    block_instance: Optional[BlockTemplate] = None
    execution_status: Optional[ExecutionStatus] = None
    execution_error: Optional[str] = None
    execution_time_ms: Optional[int] = None
    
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
        
        try:
            self.execution_status = ExecutionStatus.RUNNING
            
            # Get block instance from Library
            library = Library()
            block = library.get_block_by_id(self.blockId)
            
            if block is None:
                raise ValueError(f"Block with id '{self.blockId}' not found in library")
            
            self.block_instance = block
            
            # Get the block's input schema class
            input_schema_class = block.get_block_inputs()
            
            if not issubclass(input_schema_class, BaseModel):
                raise TypeError(f"Block {self.blockId} get_block_inputs() must return a BaseModel class")
            
            # Validate and deserialize inputs dict to BaseModel
            if self.inputs is None:
                self.inputs = {}
            
            self.inputs_model = input_schema_class.model_validate(self.inputs)
            
            # Execute the block with validated BaseModel inputs
            result = block.execute(self.inputs_model)
            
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
            
            self.execution_status = ExecutionStatus.COMPLETED
            return self.outputs_model
            
        except Exception as e:
            self.execution_status = ExecutionStatus.FAILED
            self.execution_error = str(e)
            raise

@dataclass
class Edge:
    source: str
    target: str

@dataclass
class DAG:
    nodes: Dict[str, Node] = field(default_factory=dict)
    edges: List[Edge] = field(default_factory=list)


    def execute(self):
        for node in self.nodes.values():
            node.execute()

    def add_node(self, node: Node):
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

    def get_execution_order(self) -> List[Node]:
        graph = self.create_graph()
        node_ids = list(topological_sort(graph))
        return [self.nodes[node_id] for node_id in node_ids]


    def serialize(self) -> str:
        """Serialize DAG to JSON string."""
        def serialize_obj(obj):
            """Recursively serialize objects, handling dataclasses and Pydantic models."""
            if isinstance(obj, BaseModel):
                return obj.model_dump()
            elif hasattr(obj, '__dict__'):
                # Handle dataclasses and regular objects
                if hasattr(obj, '__dataclass_fields__'):
                    return asdict(obj)
                else:
                    return {k: serialize_obj(v) for k, v in obj.__dict__.items()}
            elif isinstance(obj, dict):
                return {k: serialize_obj(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [serialize_obj(item) for item in obj]
            elif isinstance(obj, (str, int, float, bool, type(None))):
                return obj
            else:
                return str(obj)
        
        dag_dict = {
            "nodes": {node_id: serialize_obj(node) for node_id, node in self.nodes.items()},
            "edges": [serialize_obj(edge) for edge in self.edges]
        }
        return json.dumps(dag_dict)