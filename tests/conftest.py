import pytest
import sys
import os
from fastapi.testclient import TestClient

# # Add the project root to the path
# sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# # Add runtime directory to path
# sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runtime"))

@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    from runtime.server import app
    return TestClient(app)

@pytest.fixture
def sample_dag_single_node():
    """Sample DAG with a single node."""
    return {
        "nodes": [
            {
                "id": "node1",
                "name": "Test Node 1",
                "description": "A test node",
                "blockId": "Block01",
                "inputs": {}
            }
        ],
        "edges": []
    }

@pytest.fixture
def sample_dag_linear():
    """Sample DAG with linear execution (node1 -> node2 -> node3)."""
    return {
        "nodes": [
            {
                "id": "node1",
                "name": "First Node",
                "description": "First node in the chain",
                "blockId": "Block01",
                "inputs": {}
            },
            {
                "id": "node2",
                "name": "Second Node",
                "description": "Second node in the chain",
                "blockId": "Block02",
                "inputs": {}
            },
            {
                "id": "node3",
                "name": "Third Node",
                "description": "Third node in the chain",
                "blockId": "Block03",
                "inputs": {}
            }
        ],
        "edges": [
            {"source": "node1", "target": "node2"},
            {"source": "node2", "target": "node3"}
        ]
    }

@pytest.fixture
def sample_dag_parallel():
    """Sample DAG with parallel execution (node1 -> node2, node1 -> node3)."""
    return {
        "nodes": [
            {
                "id": "node1",
                "name": "Root Node",
                "description": "Root node that feeds into parallel nodes",
                "blockId": "Block01",
                "inputs": {}
            },
            {
                "id": "node2",
                "name": "Parallel Node 1",
                "description": "First parallel node",
                "blockId": "Block02",
                "inputs": {}
            },
            {
                "id": "node3",
                "name": "Parallel Node 2",
                "description": "Second parallel node",
                "blockId": "Block03",
                "inputs": {}
            }
        ],
        "edges": [
            {"source": "node1", "target": "node2"},
            {"source": "node1", "target": "node3"}
        ]
    }

@pytest.fixture
def sample_dag_complex():
    """Sample DAG with complex structure."""
    return {
        "nodes": [
            {
                "id": "node1",
                "name": "Start Node",
                "description": "Starting node",
                "blockId": "Block01",
                "inputs": {}
            },
            {
                "id": "node2",
                "name": "Middle Node 1",
                "description": "First middle node",
                "blockId": "Block02",
                "inputs": {}
            },
            {
                "id": "node3",
                "name": "Middle Node 2",
                "description": "Second middle node",
                "blockId": "Block03",
                "inputs": {}
            },
            {
                "id": "node4",
                "name": "End Node",
                "description": "Final node",
                "blockId": "Block04",
                "inputs": {}
            }
        ],
        "edges": [
            {"source": "node1", "target": "node2"},
            {"source": "node1", "target": "node3"},
            {"source": "node2", "target": "node4"},
            {"source": "node3", "target": "node4"}
        ]
    }

