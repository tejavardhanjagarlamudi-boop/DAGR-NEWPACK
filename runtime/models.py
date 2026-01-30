from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from runtime.dag.dag import Edge
from runtime.execution_status import ExecutionStatus




class NodeInput(BaseModel):
    id: str
    name: str
    description: str
    blockId: str
    inputs: Dict[str, Any]
    data_transformation_config: Optional[str] = None  # for transition nodes when sent from client

class DAGExecutionRequest(BaseModel):
    nodes: List[NodeInput]
    edges: List[Edge]

class NodeExecutionResult(BaseModel):
    node_id: str
    status: ExecutionStatus
    outputs: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    execution_time_ms: Optional[int] = None

class DAGExecutionResponse(BaseModel):
    status: ExecutionStatus
    execution_order: List[str]
    results: Dict[str, NodeExecutionResult]
    total_execution_time_ms: Optional[int] = None

class PackInfo(BaseModel):
    name: str

class BlockInfo(BaseModel):
    id: str
    name: str
    description: str

class PredefinedDAGInfo(BaseModel):
    dag_id: str
    node_count: int
    edge_count: int

