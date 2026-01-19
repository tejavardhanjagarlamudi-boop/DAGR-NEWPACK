from pydantic import BaseModel
from dataclasses import dataclass
from runtime.dag.dag import DAG

@dataclass
class ExecutionRun:
    id: str
    name: str
    description: str
    dag_inputs: BaseModel
    dag_outputs: BaseModel
    dag: DAG
