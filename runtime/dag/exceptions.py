"""Custom exceptions for DAG execution system."""

from typing import Optional, Any, List


class DAGExecutionError(Exception):
    """Base exception for DAG execution errors."""
    pass


class BlockNotFoundError(DAGExecutionError):
    """Raised when a block is not found in the library."""
    
    def __init__(self, block_id: str, message: Optional[str] = None):
        self.block_id = block_id
        if message is None:
            message = f"Block with id '{block_id}' not found in library"
        super().__init__(message)


class DAGValidationError(DAGExecutionError):
    """Raised when DAG validation fails."""
    
    def __init__(self, message: str, missing_blocks: Optional[List[Any]] = None, validation_errors: Optional[List[Any]] = None):
        self.message = message
        self.missing_blocks = missing_blocks or []
        self.validation_errors = validation_errors or []
        super().__init__(message)


class InvalidStateTransitionError(DAGExecutionError):
    """Raised when an invalid state transition is attempted."""
    
    def __init__(self, current_state: str, attempted_transition: str, message: Optional[str] = None):
        self.current_state = current_state
        self.attempted_transition = attempted_transition
        if message is None:
            message = f"Cannot transition from {current_state} to {attempted_transition}"
        super().__init__(message)


class NodeExecutionError(DAGExecutionError):
    """Raised when node execution fails."""
    
    def __init__(self, node_id: str, message: str, original_error: Optional[Exception] = None):
        self.node_id = node_id
        self.original_error = original_error
        super().__init__(message)

