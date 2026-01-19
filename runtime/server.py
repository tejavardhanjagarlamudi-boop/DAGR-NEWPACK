from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from typing import Dict
import time
import logging

from runtime.models import DAGExecutionRequest, DAGExecutionResponse, NodeExecutionResult, ExecutionStatus
from runtime.dag.dag import DAG, Node, Edge
from runtime.dag.execution_engine import ExecutionEngine
from runtime.dag.exceptions import DAGValidationError, InvalidStateTransitionError

logger = logging.getLogger(__name__)

app = FastAPI(title="DAGR Execution Server", version="1.0.0")

@app.post("/execute", response_model=DAGExecutionResponse)
async def execute_dag(request: DAGExecutionRequest):
    """
    Execute a DAG and return node-wise results.
    
    Flow:
    1. Create DAG object
    2. Validate DAG (blocks exist, structure valid) - returns 400 if validation fails
    3. Execute DAG (if validation succeeds) - returns 500 if execution fails
    4. Return results with proper status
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
        dag = DAG(nodes=nodes_dict, edges=edges)
        
        # Create execution engine
        engine = ExecutionEngine(dag)
        
        # Phase 1: Validate DAG (VALIDATING -> PENDING/FAILED)
        try:
            engine.validate_dag()
        except DAGValidationError as e:
            # Return 400 for validation errors with structured response
            error_detail = {
                "error_type": "validation_error",
                "message": e.message,
                "missing_blocks": e.missing_blocks,
                "validation_errors": e.validation_errors
            }
            logger.warning(f"DAG validation failed: {e.message}")
            raise HTTPException(
                status_code=400,
                detail=error_detail
            )
        
        # Phase 2: Execute DAG (PENDING -> RUNNING -> COMPLETED/FAILED)
        # Get execution order before execution (for response)
        try:
            execution_order = dag.get_execution_order()
            execution_order_ids = [node.id for node in execution_order]
        except Exception as e:
            # This should not happen if validation passed, but handle it
            logger.error(f"Error getting execution order: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error determining execution order: {str(e)}"
            )
        
        try:
            results = engine.execute()
        except InvalidStateTransitionError as e:
            logger.error(f"Invalid state transition: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Execution state error: {str(e)}"
            )
        except Exception as e:
            logger.error(f"Error during DAG execution: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Execution error: {str(e)}"
            )
        
        # Convert results to response format
        node_results = {}
        
        for node_id, node_result in results.items():
            # Get status from result (already converted to string by get_results)
            status_str = node_result.get("status", ExecutionStatus.PENDING.value)
            # Convert string back to ExecutionStatus enum
            try:
                status = ExecutionStatus(status_str)
            except ValueError:
                # Fallback to PENDING if status string is invalid
                status = ExecutionStatus.PENDING
            
            node_exec_result = NodeExecutionResult(
                node_id=node_id,
                status=status,
                outputs=node_result.get("outputs"),
                error=node_result.get("error"),
                execution_time_ms=node_result.get("execution_time_ms")
            )
            node_results[node_id] = node_exec_result
        
        # Use DAG status for overall status
        overall_status = dag.dag_status or ExecutionStatus.FAILED
        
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
        logger.error(f"Unexpected error executing DAG: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
