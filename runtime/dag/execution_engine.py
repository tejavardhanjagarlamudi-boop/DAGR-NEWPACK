from networkx import topological_sort
from runtime.dag.dag import DAG
import logging
import time
from typing import Dict, Any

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

    def execute(self) -> Dict[str, Dict[str, Any]]:
        """Execute DAG nodes in topological order and return structured results."""
        execution_order = self.dag.get_execution_order()
        start_time = time.time()
        
        for node in execution_order:
            node_start_time = time.time()
            try:
                logger.info(f"Executing node {node.id} ({node.name})")
                node.execute()
                node_execution_time = (time.time() - node_start_time) * 1000  # Convert to ms
                node.execution_time_ms = int(node_execution_time)
                logger.info(f"Node {node.id} executed successfully in {node_execution_time:.2f}ms")
            except Exception as e:
                node_execution_time = (time.time() - node_start_time) * 1000
                node.execution_time_ms = int(node_execution_time)
                logger.error(f"Node {node.id} failed: {str(e)}")
                # Error is already stored in node.execution_error by node.execute()
        
        total_execution_time = (time.time() - start_time) * 1000
        logger.info(f"DAG execution completed in {total_execution_time:.2f}ms")
        
        return self.dag.get_results()
