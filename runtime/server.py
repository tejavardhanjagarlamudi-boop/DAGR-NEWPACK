from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from typing import Dict
import time
import logging

from runtime.models import DAGExecutionRequest, DAGExecutionResponse, NodeExecutionResult, ExecutionStatus
from runtime.dag.dag import DAG, Node, Edge
from runtime.dag.execution_engine import ExecutionEngine

logger = logging.getLogger(__name__)

app = FastAPI(title="DAGR Execution Server", version="1.0.0")

@app.post("/execute", response_model=DAGExecutionResponse)
async def execute_dag(request: DAGExecutionRequest):
    """
    Execute a DAG and return node-wise results.
    
    Accepts a DAG definition with nodes and edges, executes it,
    and returns comprehensive results including node-wise outputs.
    """
    start_time = time.time()
    
    try:
        # Convert request to DAG object
        nodes_dict = {}
        for node_input in request.nodes:
            node = Node(
                id=node_input.id,
                name=node_input.name,
                description=node_input.description,
                blockId=node_input.blockId,
                inputs=node_input.inputs
            )
            nodes_dict[node.id] = node
        
        edges = request.edges
        
        # Validate edges reference existing nodes
        node_ids = set(nodes_dict.keys())
        for edge in edges:
            if edge.source not in node_ids:
                raise HTTPException(
                    status_code=400,
                    detail=f"Edge source node '{edge.source}' not found in nodes"
                )
            if edge.target not in node_ids:
                raise HTTPException(
                    status_code=400,
                    detail=f"Edge target node '{edge.target}' not found in nodes"
                )
        
        dag = DAG(nodes=nodes_dict, edges=edges)
        
        # Validate DAG structure (check for cycles)
        try:
            execution_order = dag.get_execution_order()
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid DAG structure: {str(e)}"
            )
        
        # Create execution engine and execute
        engine = ExecutionEngine(dag)
        results = engine.execute()
        
        # Convert results to response format
        execution_order_ids = [node.id for node in execution_order]
        node_results = {}
        overall_status = ExecutionStatus.COMPLETED
        
        for node_id, node_result in results.items():
            node = dag.nodes[node_id]
            
            # Determine status
            status = node_result.get("status", ExecutionStatus.PENDING)
            if status == ExecutionStatus.FAILED:
                overall_status = ExecutionStatus.FAILED
            elif status != ExecutionStatus.COMPLETED:
                if overall_status == ExecutionStatus.COMPLETED:
                    overall_status = ExecutionStatus.FAILED
                else:
                    overall_status = ExecutionStatus.FAILED
            
            node_exec_result = NodeExecutionResult(
                node_id=node_id,
                status=status,
                outputs=node_result.get("outputs"),
                error=node_result.get("error"),
                execution_time_ms=node_result.get("execution_time_ms")
            )
            node_results[node_id] = node_exec_result
        
        if overall_status == ExecutionStatus.COMPLETED and any(r.status != ExecutionStatus.COMPLETED for r in node_results.values()):
            overall_status = ExecutionStatus.FAILED
        
        total_execution_time = (time.time() - start_time) * 1000  # Convert to ms
        
        response = DAGExecutionResponse(
            status=overall_status,
            execution_order=execution_order_ids,
            results=node_results,
            total_execution_time_ms=int(total_execution_time)
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error executing DAG: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
