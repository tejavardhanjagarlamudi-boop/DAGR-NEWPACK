from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from datetime import datetime
import re


@dataclass
class ExecutionError:
    """
    Standardized class for execution errors with severity levels (P0, P1, P2, ..., PN).
    """
    code: str
    severity: str
    message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: Optional[str] = None
    run_id: Optional[str] = None
    node_id: Optional[str] = None
    block_id: Optional[str] = None

    def __post_init__(self):
        """Validate severity format and set timestamp if not provided."""
        if not self._validate_severity(self.severity):
            raise ValueError(f"Invalid severity format: {self.severity}. Must be 'P' followed by an integer (e.g., P0, P1, P2, P10)")
        
        if self.timestamp is None:
            self.timestamp = datetime.utcnow().isoformat() + "Z"

    @staticmethod
    def _validate_severity(severity: str) -> bool:
        """Validate severity format (P followed by integer)."""
        pattern = r'^P\d+$'
        return bool(re.match(pattern, severity))

    def is_critical(self) -> bool:
        """Returns True if severity is P0."""
        return self.severity == "P0"

    def is_warning(self) -> bool:
        """Returns True if severity is P1."""
        return self.severity == "P1"

    def is_info(self) -> bool:
        """Returns True if severity is P2 or higher."""
        if self.severity == "P0" or self.severity == "P1":
            return False
        return True

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "details": self.details,
            "timestamp": self.timestamp,
            "run_id": self.run_id,
            "node_id": self.node_id,
            "block_id": self.block_id
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExecutionError":
        """Deserialize from dictionary."""
        return cls(
            code=data["code"],
            severity=data["severity"],
            message=data["message"],
            details=data.get("details"),
            timestamp=data.get("timestamp"),
            run_id=data.get("run_id"),
            node_id=data.get("node_id"),
            block_id=data.get("block_id")
        )

