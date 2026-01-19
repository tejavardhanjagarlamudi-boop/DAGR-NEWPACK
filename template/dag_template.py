from abc import ABC, abstractmethod
from runtime.dag.dag import DAG

class DAGTemplate(ABC):
    """
    Abstract base class for all predefined DAGs.
    
    All predefined DAGs must implement the following methods:
    - get_dag_id - Returns a unique identifier for the DAG
    - create_dag - Creates and returns a DAG instance
    """
    
    @abstractmethod
    def get_dag_id(self) -> str:
        """Returns a unique identifier for this DAG."""
        raise NotImplementedError("get_dag_id method must be implemented")
    
    @abstractmethod
    def create_dag(self) -> DAG:
        """Creates and returns a DAG instance."""
        raise NotImplementedError("create_dag method must be implemented")

