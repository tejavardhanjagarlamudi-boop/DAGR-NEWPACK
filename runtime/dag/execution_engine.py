from networkx import topological_sort, is_directed_acyclic_graph
from runtime.dag.dag import DAG
from runtime.dag.exceptions import DAGValidationError, BlockNotFoundError, InvalidStateTransitionError
from runtime.execution_status import ExecutionStatus
import logging
import time
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class ExecutionEngine:
    def __init__(self, dag: DAG):
        self.dag = dag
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
        self.library = Library()

    def validate_dag(self):
        """
        Validate DAG before execution.
        Sets DAG status to VALIDATING, then PENDING (success) or FAILED (error).
        Raises DAGValidationError if validation fails.
        """
        from runtime.execution_status import ExecutionStatus
        
        # Set DAG to VALIDATING state
        self.dag.validate()
        
        missing_blocks = []
        validation_errors = []
        
        # Check all blocks exist in library
        for node_id, node in self.dag.nodes.items():
            block = self.library.get_block_by_id(node.blockId)
            if block is None:
                missing_blocks.append(node.blockId)
                validation_errors.append(f"Node '{node_id}' references block '{node.blockId}' which is not found in library")
        
        # Validate DAG structure (check for cycles)
        try:
            graph = self.dag.create_graph()
            if not is_directed_acyclic_graph(graph):
                validation_errors.append("DAG contains cycles")
        except Exception as e:
            validation_errors.append(f"Error validating DAG structure: {str(e)}")
        
        # Validate edges reference existing nodes
        node_ids = set(self.dag.nodes.keys())
        for edge in self.dag.edges:
            if edge.source not in node_ids:
                validation_errors.append(f"Edge source node '{edge.source}' not found in nodes")
            if edge.target not in node_ids:
                validation_errors.append(f"Edge target node '{edge.target}' not found in nodes")
        
        # If validation failed, set status to FAILED and raise exception
        if missing_blocks or validation_errors:
            error_message = "DAG validation failed"
            if missing_blocks:
                error_message += f": Missing blocks: {', '.join(missing_blocks)}"
            if validation_errors:
                error_message += f". Errors: {'; '.join(validation_errors)}"
            
            self.dag.mark_failed(error_message)
            raise DAGValidationError(
                message=error_message,
                missing_blocks=missing_blocks,
                validation_errors=validation_errors
            )
        
        # Validation succeeded - set status to PENDING (queued for execution)
        self.dag.queue_for_execution()
        logger.info("DAG validation successful, queued for execution")

    async def execute(self) -> Dict[str, Dict[str, Any]]:
        """
        Execute DAG nodes in parallel topological order.
        Assumes DAG is already validated and in PENDING state.
        Transitions: PENDING -> RUNNING -> COMPLETED/FAILED
        """
        from runtime.execution_status import ExecutionStatus
        import json
        import os
        import asyncio
        import networkx as nx
        from dataclasses import asdict
        from pydantic import BaseModel
        
        # Verify DAG is in PENDING state (enforce state machine)
        if self.dag.dag_status != ExecutionStatus.PENDING:
            raise InvalidStateTransitionError(
                current_state=self.dag.dag_status.value if self.dag.dag_status else "None",
                attempted_transition=ExecutionStatus.RUNNING.value,
                message=f"Cannot execute DAG: must be in PENDING state, current state is {self.dag.dag_status.value if self.dag.dag_status else 'None'}"
            )
        
        # Transition to RUNNING
        self.dag.start_execution()
        
        # Load execution cache
        cache_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "execution_cache.json")
        cache = {}
        if os.path.exists(cache_path):
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    cache = json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load execution cache: {e}")
                
        def _get_cache_key(node) -> str:
            inputs_str = ""
            if node.inputs:
                try:
                    inputs_str = json.dumps(node.inputs, sort_keys=True, default=str)
                except Exception:
                    inputs_str = str(node.inputs)
            return f"{node.blockId}:{inputs_str}"
            
        start_time = time.time()
        has_failures = False
        
        # Build dependency graph and group into generations (parallel layers)
        graph = self.dag.create_graph()
        generations = list(nx.topological_generations(graph))
        
        async def execute_node_async(node):
            nonlocal has_failures
            
            # Check if this node requires supervisor approval before running (Staged Execution Blueprint)
            if node.inputs and node.inputs.get("requires_approval") == True:
                # If not approved yet, we pause execution
                if node.inputs.get("approval_status") != "APPROVED":
                    logger.warning(f"[Staged Blueprint] Node '{node.id}' requires human approval. Pausing execution.")
                    node.execution_status = ExecutionStatus.SKIPPED
                    node.execution_error = "Paused: Pending supervisor approval hook."
                    has_failures = True
                    return

            cache_key = _get_cache_key(node)
            
            # Check cache
            if cache_key in cache:
                logger.info(f"[Execution Engine Cache] Hit for node '{node.id}' ({node.name}). Resuming from cache...")
                cached_data = cache[cache_key]
                block = self.library.get_block_by_id(node.blockId)
                if block:
                    try:
                        output_schema_class = block.get_block_outputs()
                        node.outputs_model = output_schema_class.model_validate(cached_data)
                        node.execution_status = ExecutionStatus.COMPLETED
                        node.execution_time_ms = 0
                        return
                    except Exception as parse_err:
                        logger.warning(f"Failed to validate cached output for node '{node.id}': {parse_err}")
            
            node_start_time = time.time()
            try:
                logger.info(f"Executing node {node.id} ({node.name})")
                await asyncio.to_thread(node.execute)
                node_execution_time = (time.time() - node_start_time) * 1000  # Convert to ms
                node.execution_time_ms = int(node_execution_time)
                logger.info(f"Node {node.id} executed successfully in {node_execution_time:.2f}ms")
                
                # Save to cache
                if node.outputs_model is not None:
                    if isinstance(node.outputs_model, BaseModel):
                        cache[cache_key] = node.outputs_model.model_dump()
                    else:
                        cache[cache_key] = asdict(node.outputs_model) if hasattr(node.outputs_model, '__dict__') else node.outputs_model
                    
                    try:
                        with open(cache_path, "w", encoding="utf-8") as f:
                            json.dump(cache, f, indent=2, default=str)
                    except Exception as cache_err:
                        logger.warning(f"Failed to write execution cache: {cache_err}")
                        
            except Exception as e:
                logger.warning(f"[Runtime Exception Interceptor] Intercepted crash on node '{node.id}': {e}")
                try:
                    from agent.repair_agent import RuntimeRepairAgent
                    from agent.patch_agent import PatchAgent
                    
                    repair_agent = RuntimeRepairAgent()
                    patcher = PatchAgent()
                    
                    # Generate dynamic repair instruction
                    patch_instruction = repair_agent.diagnose_and_repair(self.dag, node, e)
                    
                    if patch_instruction.nodes_to_add or patch_instruction.nodes_to_remove or patch_instruction.edges_to_add or patch_instruction.edges_to_remove:
                        logger.info(f"[Live Healing] Applying dynamic runtime repair patch...")
                        patcher._apply_instruction(self.dag, patch_instruction)
                        
                        # Re-run the node with updated block ID or inputs
                        # Clear failed status and re-execute
                        node.execution_status = ExecutionStatus.PENDING
                        logger.info(f"[Live Healing] Re-running repaired node '{node.id}'...")
                        await asyncio.to_thread(node.execute)
                        
                        node_execution_time = (time.time() - node_start_time) * 1000
                        node.execution_time_ms = int(node_execution_time)
                        logger.info(f"[Self-Healed] Success! Node '{node.id}' completed on retry.")
                        
                        # Save to cache
                        if node.outputs_model is not None:
                            if isinstance(node.outputs_model, BaseModel):
                                cache[cache_key] = node.outputs_model.model_dump()
                            else:
                                cache[cache_key] = asdict(node.outputs_model) if hasattr(node.outputs_model, '__dict__') else node.outputs_model
                            
                            try:
                                with open(cache_path, "w", encoding="utf-8") as f:
                                    json.dump(cache, f, indent=2, default=str)
                            except Exception as cache_err:
                                logger.warning(f"Failed to write execution cache: {cache_err}")
                        return
                except Exception as repair_error:
                    logger.error(f"[Live Healing] Repair attempt failed: {repair_error}")
                
                has_failures = True
                node_execution_time = (time.time() - node_start_time) * 1000
                node.execution_time_ms = int(node_execution_time)
                logger.error(f"Node {node.id} failed permanently: {str(e)}")

        # Execute generation by generation (level by level)
        for gen in generations:
            # Get node objects for the IDs in this generation
            nodes_in_gen = [self.dag.nodes[node_id] for node_id in gen if node_id in self.dag.nodes]
            # Run all nodes in the current generation concurrently
            await asyncio.gather(*(execute_node_async(node) for node in nodes_in_gen))
        
        total_execution_time = (time.time() - start_time) * 1000
        logger.info(f"DAG execution completed in {total_execution_time:.2f}ms")
        
        # Update DAG status based on results
        if has_failures:
            self.dag.mark_failed("One or more nodes failed during execution")
        else:
            self.dag.mark_completed()
        
        return self.dag.get_results()
