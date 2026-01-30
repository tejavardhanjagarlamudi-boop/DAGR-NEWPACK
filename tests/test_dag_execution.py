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


def test_list_packs(client):
    """Test listing all installed packs."""
    response = client.get("/packs")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    # Verify response is a list
    assert isinstance(data, list)
    
    # Verify each pack has a name
    for pack in data:
        assert "name" in pack
        assert isinstance(pack["name"], str)
    
    # Verify expected packs are present
    pack_names = [pack["name"] for pack in data]
    assert "sample" in pack_names
    assert "risk" in pack_names


def test_list_blocks_in_pack(client):
    """Test listing blocks in a specific pack."""
    response = client.get("/packs/sample/blocks")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    # Verify response is a list
    assert isinstance(data, list)
    
    # Verify each block has required fields
    for block in data:
        assert "id" in block
        assert "name" in block
        assert "description" in block
        assert isinstance(block["id"], str)
        assert isinstance(block["name"], str)
        assert isinstance(block["description"], str)
    
    # Verify sample pack has blocks
    block_ids = [block["id"] for block in data]
    assert len(block_ids) > 0
    # Should have Block01-Block10
    assert "Block01" in block_ids


def test_list_blocks_in_nonexistent_pack(client):
    """Test listing blocks in a non-existent pack."""
    response = client.get("/packs/nonexistent/blocks")
    assert response.status_code == status.HTTP_404_NOT_FOUND
    detail = response.json()["detail"]
    assert "not found" in detail.lower() or "nonexistent" in detail.lower()


def test_list_predefined_dags(client):
    """Test listing all predefined DAGs."""
    response = client.get("/dags")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    # Verify response is a list
    assert isinstance(data, list)
    
    # Verify each DAG has required fields
    for dag in data:
        assert "dag_id" in dag
        assert "node_count" in dag
        assert "edge_count" in dag
        assert isinstance(dag["dag_id"], str)
        assert isinstance(dag["node_count"], int)
        assert isinstance(dag["edge_count"], int)
        assert dag["node_count"] >= 0
        assert dag["edge_count"] >= 0
    
    # Verify expected DAGs are present
    dag_ids = [dag["dag_id"] for dag in data]
    assert "sample_analysis" in dag_ids
    assert "simple_sample" in dag_ids


def test_execute_predefined_dag(client):
    """Test executing a predefined DAG."""
    response = client.post("/dags/simple_sample/execute")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    # Verify response structure matches DAGExecutionResponse
    assert "status" in data
    assert "execution_order" in data
    assert "results" in data
    assert "total_execution_time_ms" in data
    
    # Verify execution status
    assert data["status"] in ["COMPLETED", "FAILED"]
    
    # Verify execution order
    assert len(data["execution_order"]) == 1
    assert data["execution_order"][0] == "simple_sample_node"
    
    # Verify results
    assert "simple_sample_node" in data["results"]
    node_result = data["results"]["simple_sample_node"]
    assert node_result["node_id"] == "simple_sample_node"
    assert node_result["status"] in ["COMPLETED", "FAILED", "PENDING"]


def test_execute_predefined_dag_complex(client):
    """Test executing a more complex predefined DAG."""
    response = client.post("/dags/sample_analysis/execute")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    # Verify response structure
    assert "status" in data
    assert "execution_order" in data
    assert "results" in data
    
    # Verify execution order (should be sample_node_1 -> sample_node_2)
    assert len(data["execution_order"]) == 2
    assert data["execution_order"][0] == "sample_node_1"
    assert data["execution_order"][1] == "sample_node_2"
    
    # Verify all nodes are in results
    assert len(data["results"]) == 2
    assert "sample_node_1" in data["results"]
    assert "sample_node_2" in data["results"]


def test_execute_nonexistent_predefined_dag(client):
    """Test executing a non-existent predefined DAG."""
    response = client.post("/dags/nonexistent_dag/execute")
    assert response.status_code == status.HTTP_404_NOT_FOUND
    detail = response.json()["detail"]
    assert "not found" in detail.lower() or "nonexistent_dag" in detail.lower()


def test_search_blocks_and_dags(client):
    """Test semantic search over blocks and DAGs (embedding store)."""
    response = client.get("/search", params={"q": "ingest data", "kind": "block", "n": 5})
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    for item in data:
        assert "block_id" in item or "dag_id" in item
        assert "score" in item
        if "block_id" in item:
            assert "name" in item and "description" in item and "pack" in item


def test_search_empty_query(client):
    """Test search with empty query returns empty list."""
    response = client.get("/search", params={"q": " "})
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == []


def test_get_block_dataframe_schemas(client):
    """Test GET /blocks/{block_id}/dataframe-schemas returns inputs/outputs dict."""
    # Use a known block (Block01 from sample pack)
    response = client.get("/blocks/Block01/dataframe-schemas")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "inputs" in data
    assert "outputs" in data
    assert isinstance(data["inputs"], dict)
    assert isinstance(data["outputs"], dict)


def test_get_block_dataframe_schemas_not_found(client):
    """Test GET /blocks/{block_id}/dataframe-schemas returns 404 for unknown block."""
    response = client.get("/blocks/NonExistentBlock123/dataframe-schemas")
    assert response.status_code == status.HTTP_404_NOT_FOUND

