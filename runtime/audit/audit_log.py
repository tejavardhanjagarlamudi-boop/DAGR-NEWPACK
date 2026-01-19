from typing import Dict, Any, Optional, List
from datetime import datetime
import hashlib
import json


class AuditLog:
    """
    Core audit logging service for capturing run metadata for every DAG execution.
    """
    
    def __init__(self):
        self.logs: List[Dict[str, Any]] = []
    
    def create_log_entry(
        self,
        run_id: str,
        dag_id: Optional[str] = None,
        node_id: Optional[str] = None,
        block_id: Optional[str] = None,
        model_version: Optional[str] = None,
        parameter_hash: Optional[str] = None,
        input_hashes: Optional[Dict[str, str]] = None,
        execution_time_ms: Optional[int] = None,
        status: Optional[str] = None,
        dag_structure: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Create an audit log entry."""
        entry = {
            "run_id": run_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "dag_id": dag_id,
            "node_id": node_id,
            "block_id": block_id,
            "model_version": model_version,
            "parameter_hash": parameter_hash,
            "input_hashes": input_hashes,
            "execution_time_ms": execution_time_ms,
            "status": status,
            "dag_structure": dag_structure
        }
        self.logs.append(entry)
        return entry
    
    @staticmethod
    def generate_hash(data: Any) -> str:
        """Generate a hash for data (for parameter_hash, input_hashes)."""
        if isinstance(data, (dict, list)):
            data_str = json.dumps(data, sort_keys=True)
        else:
            data_str = str(data)
        return hashlib.sha256(data_str.encode()).hexdigest()
    
    @staticmethod
    def generate_parameter_hash(parameters: Dict[str, Any]) -> str:
        """Generate hash for configuration parameters."""
        return AuditLog.generate_hash(parameters)
    
    @staticmethod
    def generate_input_hash(inputs: Dict[str, Any]) -> str:
        """Generate hash for input data."""
        return AuditLog.generate_hash(inputs)
    
    def get_logs_by_run_id(self, run_id: str) -> List[Dict[str, Any]]:
        """Get all log entries for a specific run_id."""
        return [log for log in self.logs if log.get("run_id") == run_id]
    
    def get_logs_by_block_id(self, block_id: str) -> List[Dict[str, Any]]:
        """Get all log entries for a specific block_id."""
        return [log for log in self.logs if log.get("block_id") == block_id]
    
    def clear(self):
        """Clear all logs."""
        self.logs.clear()

