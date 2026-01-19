from enum import Enum

class ExecutionStatus(Enum):
    VALIDATING = "VALIDATING"  # Currently validating (blocks exist, DAG structure valid)
    PENDING = "PENDING"  # Validated and queued for execution in global execution queue
    RUNNING = "RUNNING"  # Currently executing
    COMPLETED = "COMPLETED"  # Successfully completed
    FAILED = "FAILED"  # Execution failed (can happen at validation or execution stage)
    SKIPPED = "SKIPPED"  # Skipped due to dependency failure (optional, for nodes)