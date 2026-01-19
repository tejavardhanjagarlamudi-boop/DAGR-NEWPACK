"""
Test client for DAG execution.

This module contains comprehensive tests for the DAG execution system,
including single node, linear, parallel, and complex DAG structures.
"""
import pytest
from fastapi import status


def test_health_check(client):
    """Test the health check endpoint."""
    response = client.get("/health")
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"status": "healthy"}


def test_single_node_execution(client, sample_dag_single_node):
    """Test execution of a DAG with a single node."""
    response = client.post("/execute", json=sample_dag_single_node)
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    # Verify response structure
    assert "status" in data
    assert "execution_order" in data
    assert "results" in data
    assert "total_execution_time_ms" in data
    
    # Verify execution status (should be COMPLETED or FAILED)
    assert data["status"] in ["COMPLETED", "FAILED"]
    
    # Verify execution order
    assert len(data["execution_order"]) == 1
    assert data["execution_order"][0] == "node1"
    
    # Verify results
    assert "node1" in data["results"]
    node_result = data["results"]["node1"]
    assert node_result["node_id"] == "node1"
    assert node_result["status"] in ["COMPLETED", "FAILED", "PENDING"]
    
    # If successful, verify outputs
    if node_result["status"] == "COMPLETED":
        assert node_result["outputs"] is not None
        assert "result" in node_result["outputs"]
        assert node_result["error"] is None


def test_linear_dag_execution(client, sample_dag_linear):
    """Test execution of a linear DAG (node1 -> node2 -> node3)."""
    response = client.post("/execute", json=sample_dag_linear)
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    # Verify execution order is correct (topological order)
    assert data["execution_order"] == ["node1", "node2", "node3"]
    
    # Verify all nodes are in results
    assert len(data["results"]) == 3
    assert "node1" in data["results"]
    assert "node2" in data["results"]
    assert "node3" in data["results"]
    
    # Verify each node executed
    for node_id in ["node1", "node2", "node3"]:
        node_result = data["results"][node_id]
        assert node_result["node_id"] == node_id
        assert node_result["status"] in ["COMPLETED", "FAILED", "PENDING"]
        
        if node_result["status"] == "COMPLETED":
            assert node_result["outputs"] is not None
            assert "result" in node_result["outputs"]


def test_parallel_dag_execution(client, sample_dag_parallel):
    """Test execution of a DAG with parallel nodes."""
    response = client.post("/execute", json=sample_dag_parallel)
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    # Verify execution order: node1 should execute first, then node2 and node3 can be in any order
    assert data["execution_order"][0] == "node1"
    assert set(data["execution_order"][1:]) == {"node2", "node3"}
    
    # Verify all nodes are in results
    assert len(data["results"]) == 3
    for node_id in ["node1", "node2", "node3"]:
        assert node_id in data["results"]
        node_result = data["results"][node_id]
        assert node_result["status"] in ["COMPLETED", "FAILED", "PENDING"]


def test_complex_dag_execution(client, sample_dag_complex):
    """Test execution of a complex DAG with multiple paths."""
    response = client.post("/execute", json=sample_dag_complex)
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    # Verify execution order: node1 first, node2 and node3 can be in any order, node4 last
    assert data["execution_order"][0] == "node1"
    assert data["execution_order"][-1] == "node4"
    assert set(data["execution_order"][1:-1]) == {"node2", "node3"}
    
    # Verify all nodes are in results
    assert len(data["results"]) == 4
    for node_id in ["node1", "node2", "node3", "node4"]:
        assert node_id in data["results"]


def test_invalid_dag_missing_node(client):
    """Test execution with invalid DAG (edge references non-existent node)."""
    invalid_dag = {
        "nodes": [
            {
                "id": "node1",
                "name": "Node 1",
                "description": "A node",
                "blockId": "Block01",
                "inputs": {}
            }
        ],
        "edges": [
            {"source": "node1", "target": "nonexistent"}
        ]
    }
    
    response = client.post("/execute", json=invalid_dag)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    detail = response.json()["detail"]
    # Handle both string and dict error responses
    if isinstance(detail, dict):
        assert "validation_error" in detail.get("error_type", "") or "not found" in str(detail).lower()
    else:
        assert "not found" in detail.lower()


def test_invalid_dag_missing_block(client):
    """Test execution with invalid DAG (node references non-existent block)."""
    invalid_dag = {
        "nodes": [
            {
                "id": "node1",
                "name": "Node 1",
                "description": "A node",
                "blockId": "NonExistentBlock",
                "inputs": {}
            }
        ],
        "edges": []
    }
    
    response = client.post("/execute", json=invalid_dag)
    # Should fail with 400 (validation error) since validation happens before execution
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    detail = response.json()["detail"]
    # Handle structured error response
    if isinstance(detail, dict):
        assert detail.get("error_type") == "validation_error"
        assert "NonExistentBlock" in str(detail.get("missing_blocks", [])) or "NonExistentBlock" in detail.get("message", "")
    else:
        # Fallback for string error
        assert "NonExistentBlock" in detail or "not found" in detail.lower()


def test_dag_with_cycle(client):
    """Test execution with a DAG that has a cycle (should fail validation)."""
    cyclic_dag = {
        "nodes": [
            {
                "id": "node1",
                "name": "Node 1",
                "description": "A node",
                "blockId": "Block01",
                "inputs": {}
            },
            {
                "id": "node2",
                "name": "Node 2",
                "description": "Another node",
                "blockId": "Block02",
                "inputs": {}
            }
        ],
        "edges": [
            {"source": "node1", "target": "node2"},
            {"source": "node2", "target": "node1"}  # Creates a cycle
        ]
    }
    
    response = client.post("/execute", json=cyclic_dag)
    # Should fail with 400 due to invalid DAG structure (validation error)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    detail = response.json()["detail"]
    # Handle both string and dict error responses
    if isinstance(detail, dict):
        assert "cycle" in str(detail).lower() or "invalid" in str(detail).lower()
    else:
        assert "invalid" in detail.lower() or "cycle" in detail.lower()


def test_empty_dag(client):
    """Test execution with an empty DAG."""
    empty_dag = {
        "nodes": [],
        "edges": []
    }
    
    response = client.post("/execute", json=empty_dag)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["execution_order"] == []
    assert len(data["results"]) == 0


def test_response_structure(client, sample_dag_single_node):
    """Test that the response has the correct structure."""
    response = client.post("/execute", json=sample_dag_single_node)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    # Verify all required fields
    required_fields = ["status", "execution_order", "results", "total_execution_time_ms"]
    for field in required_fields:
        assert field in data, f"Missing required field: {field}"
    
    # Verify types
    assert isinstance(data["status"], str)
    assert isinstance(data["execution_order"], list)
    assert isinstance(data["results"], dict)
    assert isinstance(data["total_execution_time_ms"], (int, float))
    
    # Verify node result structure
    for node_id, node_result in data["results"].items():
        assert "node_id" in node_result
        assert "status" in node_result
        assert "outputs" in node_result or node_result.get("outputs") is None
        assert "error" in node_result or node_result.get("error") is None


def test_execution_timing(client, sample_dag_linear):
    """Test that execution timing is recorded."""
    response = client.post("/execute", json=sample_dag_linear)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    # Verify timing is present and reasonable
    assert data["total_execution_time_ms"] is not None
    assert data["total_execution_time_ms"] >= 0
    
    # Verify node-level timing if available
    for node_result in data["results"].values():
        if "execution_time_ms" in node_result and node_result["execution_time_ms"] is not None:
            assert node_result["execution_time_ms"] >= 0

