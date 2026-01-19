from typing import List, Dict, Optional
from runtime.exceptions.execution_error import ExecutionError


class ExceptionQueue:
    """
    Core exception queue service for collecting and managing exceptions during DAG execution.
    """
    
    def __init__(self):
        self.exceptions: List[ExecutionError] = []
    
    def add_exception(self, error: ExecutionError):
        """Add an exception to the queue."""
        self.exceptions.append(error)
    
    def get_exceptions(self) -> List[ExecutionError]:
        """Get all exceptions."""
        return self.exceptions.copy()
    
    def get_exceptions_by_severity(self, severity: str) -> List[ExecutionError]:
        """Get exceptions filtered by severity level."""
        return [e for e in self.exceptions if e.severity == severity]
    
    def get_exceptions_by_code(self, code: str) -> List[ExecutionError]:
        """Get exceptions filtered by error code."""
        return [e for e in self.exceptions if e.code == code]
    
    def get_critical_exceptions(self) -> List[ExecutionError]:
        """Get all P0 (critical) exceptions."""
        return self.get_exceptions_by_severity("P0")
    
    def get_warnings(self) -> List[ExecutionError]:
        """Get all P1 (warning) exceptions."""
        return self.get_exceptions_by_severity("P1")
    
    def get_info(self) -> List[ExecutionError]:
        """Get all P2+ (info) exceptions."""
        return [e for e in self.exceptions if e.is_info()]
    
    def has_critical(self) -> bool:
        """Check if there are any critical exceptions."""
        return len(self.get_critical_exceptions()) > 0
    
    def clear(self):
        """Clear all exceptions from the queue."""
        self.exceptions.clear()
    
    def to_dict(self) -> Dict:
        """Serialize exception queue to dictionary."""
        return {
            "exceptions": [e.to_dict() for e in self.exceptions],
            "count": len(self.exceptions),
            "critical_count": len(self.get_critical_exceptions()),
            "warning_count": len(self.get_warnings()),
            "info_count": len(self.get_info())
        }

