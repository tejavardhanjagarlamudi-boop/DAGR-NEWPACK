import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root before any other imports that may use env vars
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict
import time
import logging
import json

from runtime.models import (
    DAGExecutionRequest, DAGExecutionResponse, NodeExecutionResult, ExecutionStatus,
    PackInfo, BlockInfo, PredefinedDAGInfo
)
from runtime.dag.dag import DAG, DAGNode, Edge, TransitionDAGNode
from runtime.dag.execution_engine import ExecutionEngine
from runtime.dag.exceptions import DAGValidationError, InvalidStateTransitionError
from runtime.library import Library
from typing import List, Literal, Optional, cast
from agent.conversational_agent import ConversationalAgent

logger = logging.getLogger(__name__)

app = FastAPI(title="DAGR Execution Server", version="1.0.0")

# Add CORS middleware - allow all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=False,  # Cannot be True when allow_origins=["*"]
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],  # Explicitly allow all common methods
    allow_headers=["*"],  # Allows all headers
    expose_headers=["*"],  # Expose all headers in response
    max_age=3600,  # Cache preflight requests for 1 hour
)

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
        nodes_dict: Dict[str, DAGNode] = {}
        for node_input in request.nodes:
            node: DAGNode
            if node_input.blockId == "transition":
                # Parse id "transition_{source}_{target}" to get source and target
                prefix = "transition_"
                if node_input.id.startswith(prefix):
                    rest = node_input.id[len(prefix):]
                    parts = rest.split("_", 1)
                    source_node_id = parts[0] if parts else ""
                    target_node_id = parts[1] if len(parts) > 1 else ""
                else:
                    source_node_id = ""
                    target_node_id = ""
                node = TransitionDAGNode(
                    id=node_input.id,
                    source_node_id=source_node_id,
                    target_node_id=target_node_id,
                    data_transformation_config=node_input.data_transformation_config or "",
                )
            else:
                node = DAGNode(
                    id=node_input.id,
                    name=node_input.name,
                    description=node_input.description,
                    blockId=node_input.blockId,
                    inputs=node_input.inputs,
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


@app.get("/search")
async def search_blocks_and_dags(
    q: str,
    kind: Optional[str] = None,
    n: int = 10,
):
    """
    Semantic search over blocks and predefined DAGs using the embedding store.

    - q: query text (e.g. "ingest prices", "VaR backtesting")
    - kind: restrict to "block" or "dag"; omit for both
    - n: max results (default 10)

    Returns BlockSearchResult and/or DAGSearchResult ordered by similarity.
    """
    if not q or not q.strip():
        return []
    kind_arg: Optional[Literal["block", "dag"]] = (
        cast(Literal["block", "dag"], kind) if kind in ("block", "dag") else None
    )
    store = Library().get_embedding_store()
    return store.search(query=q.strip(), kind=kind_arg, n_results=max(1, min(n, 100)))

@app.get("/packs", response_model=List[PackInfo])
async def list_packs():
    """List all installed packs."""
    library = Library()
    pack_names = library.get_pack_names()
    return [PackInfo(name=name) for name in pack_names]

@app.get("/packs/{pack_name}/blocks", response_model=List[BlockInfo])
async def list_blocks_in_pack(pack_name: str):
    """List all blocks in a specific pack."""
    library = Library()
    pack_blocks = library.get_blocks_by_pack(pack_name)
    
    if not pack_blocks:
        # Check if pack exists
        pack_names = library.get_pack_names()
        if pack_name not in pack_names:
            raise HTTPException(
                status_code=404,
                detail=f"Pack '{pack_name}' not found"
            )
    
    return [
        BlockInfo(
            id=block.get_block_id(),
            name=block.get_block_name(),
            description=block.get_block_description()
        )
        for block in pack_blocks
    ]


@app.get("/blocks/{block_id}/dataframe-schemas")
async def get_block_dataframe_schemas(block_id: str):
    """
    Return DataFrame schemas for the block's inputs and outputs.

    Returns {"inputs": {field_name: schema_dict}, "outputs": {...}} with
    table name, description, and columns (name, dtype, description, optional).
    Returns 404 if the block is not found.
    """
    library = Library()
    schemas = library.get_block_dataframe_schemas(block_id)
    if schemas is None:
        raise HTTPException(status_code=404, detail=f"Block '{block_id}' not found")
    return schemas


@app.get("/dags", response_model=List[PredefinedDAGInfo])
async def list_predefined_dags():
    """List all predefined DAGs."""
    library = Library()
    dags = library.get_predefined_dags()
    
    return [
        PredefinedDAGInfo(
            dag_id=dag_id,
            node_count=len(dag.nodes),
            edge_count=len(dag.edges)
        )
        for dag_id, dag in library.predefined_dags.items()
    ]

@app.post("/dags/{dag_id}/execute", response_model=DAGExecutionResponse)
async def execute_predefined_dag(dag_id: str):
    """
    Execute a predefined DAG by its ID.
    
    Flow:
    1. Retrieve predefined DAG by ID
    2. Validate DAG (blocks exist, structure valid) - returns 400 if validation fails
    3. Execute DAG (if validation succeeds) - returns 500 if execution fails
    4. Return results with proper status
    """
    start_time = time.time()
    
    try:
        library = Library()
        dag = library.get_predefined_dag_by_id(dag_id)
        
        if dag is None:
            raise HTTPException(
                status_code=404,
                detail=f"Predefined DAG with id '{dag_id}' not found"
            )
        
        # Create a copy of the DAG to avoid modifying the original
        # We need to create new Node instances with fresh state
        nodes_dict_copy: Dict[str, DAGNode] = {}
        for node_id, original_node in dag.nodes.items():
            node: DAGNode
            if isinstance(original_node, TransitionDAGNode):
                node = TransitionDAGNode(
                    id=original_node.id,
                    source_node_id=original_node.source_node_id,
                    target_node_id=original_node.target_node_id,
                    data_transformation_config=original_node.data_transformation_config,
                )
            else:
                node = DAGNode(
                    id=original_node.id,
                    name=original_node.name,
                    description=original_node.description,
                    blockId=original_node.blockId,
                    inputs=original_node.inputs,
                )
            nodes_dict_copy[node.id] = node
        
        edges = [Edge(source=edge.source, target=edge.target) for edge in dag.edges]
        dag_copy = DAG(nodes=nodes_dict_copy, edges=edges)
        
        # Create execution engine
        engine = ExecutionEngine(dag_copy)
        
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
            execution_order = dag_copy.get_execution_order()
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
        overall_status = dag_copy.dag_status or ExecutionStatus.FAILED
        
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
        logger.error(f"Unexpected error executing predefined DAG: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    """
    WebSocket endpoint for chat interface.
    Handles bidirectional communication with the frontend chat interface.
    """
    await websocket.accept()
    logger.info("WebSocket connection established")
    
    # Create a new agent instance for this connection
    agent = ConversationalAgent()
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            
            try:
                message_data = json.loads(data)
                message_type = message_data.get("type", "message")
                content = message_data.get("content", "")
                
                if message_type == "message" and content:
                    # Stream response back to client with sequence numbers
                    async for sequence, chunk in agent.chat(content):
                        await websocket.send_text(json.dumps({
                            "type": "chunk",
                            "sequence": sequence,
                            "content": chunk
                        }))
                    
                    # Send completion signal; attach DAG if the agent generated one
                    complete_payload: Dict = {"type": "complete", "content": ""}
                    if agent.last_dag is not None:
                        complete_payload["dag"] = json.loads(agent.last_dag.serialize())
                    await websocket.send_text(json.dumps(complete_payload))
                else:
                    # Invalid message format
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "message": "Invalid message format"
                    }))
                    
            except json.JSONDecodeError:
                # If it's not JSON, treat as plain text message
                async for sequence, chunk in agent.chat(data):
                    await websocket.send_text(json.dumps({
                        "type": "chunk",
                        "sequence": sequence,
                        "content": chunk
                    }))
                
                # Send completion signal; attach DAG if the agent generated one
                complete_payload = {"type": "complete", "content": ""}
                if agent.last_dag is not None:
                    complete_payload["dag"] = json.loads(agent.last_dag.serialize())
                await websocket.send_text(json.dumps(complete_payload))
            except Exception as e:
                logger.error(f"Error processing message: {str(e)}", exc_info=True)
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": f"Error processing message: {str(e)}"
                }))
                
    except WebSocketDisconnect:
        logger.info("WebSocket connection closed")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}", exc_info=True)
        try:
            await websocket.send_text(json.dumps({
                "type": "error",
                "message": f"Server error: {str(e)}"
            }))
        except:
            pass


DEFAULT_PORT = 8090


def main() -> None:
    """Run the API with reload; default port matches sample-website VITE_* fallbacks."""
    import uvicorn

    port = int(os.environ.get("PORT", str(DEFAULT_PORT)))
    uvicorn.run(
        "runtime.server:app",
        host="127.0.0.1",
        port=port,
        reload=True,
    )


if __name__ == "__main__":
    main()
