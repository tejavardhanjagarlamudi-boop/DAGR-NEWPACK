import os
os.environ["USE_LOCAL_LLM"] = "false"
os.environ["USE_MOCK_LLM"] = "true"

import json
import shutil
import pytest
from agent.action_engine import ActionEngine
from agent.data_binder import DataBinder
from runtime.dag.dag import DAG, DAGNode

@pytest.fixture
def temp_workspace(tmp_path):
    """Fixture to create a temporary conformed workspace containing mock portfolio files."""
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    exces = workspace / "exces"
    exces.mkdir()
    
    # Copy conformed templates to temp workspace
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    real_exces = os.path.join(project_root, "exces")
    shutil.copy(os.path.join(real_exces, "mock_portfolio_v2.md"), exces / "mock_portfolio_v2.md")
    shutil.copy(os.path.join(real_exces, "benchmark_portfolio_v2.md"), exces / "benchmark_portfolio_v2.md")
    
    return str(workspace)

def test_action_engine_add_holding(temp_workspace):
    action = ActionEngine(workspace_root=temp_workspace)
    
    # 1. Add a new holding
    result = action.add_portfolio_holding(
        symbol="TSLA",
        security_name="Tesla, Inc.",
        nominal_value=2000000.0,
        fund_price=100.0,
        sector_gics="Consumer Cyclical",
        industry_gics="Auto Manufacturers"
    )
    
    assert result["status"] == "success"
    assert result["action"] == "ADDED"
    assert result["asset_id"] == "TSLA"
    assert result["nominal_value"] == 2000000.0
    
    # 2. Add same holding again to trigger updates
    result_update = action.add_portfolio_holding(
        symbol="TSLA",
        security_name="Tesla, Inc.",
        nominal_value=1000000.0,
        fund_price=100.0
    )
    
    assert result_update["status"] == "success"
    assert result_update["action"] == "UPDATED"
    assert result_update["nominal_value"] == 3000000.0

def test_action_engine_logout(temp_workspace):
    os.environ["USERNAME"] = "TestUser"
    action = ActionEngine(workspace_root=temp_workspace)
    result = action.logout_user_session()
    
    assert result["status"] == "success"
    assert os.path.exists(action.session_path)
    with open(action.session_path, 'r') as f:
        data = json.load(f)
        assert data["authenticated"] is False
        assert data["user"] == "TestUser"

def test_action_engine_base_currency(temp_workspace):
    action = ActionEngine(workspace_root=temp_workspace)
    result = action.set_base_currency("eur")
    
    assert result["status"] == "success"
    assert result["base_currency"] == "EUR"
    assert os.path.exists(action.settings_path)
    with open(action.settings_path, 'r') as f:
        data = json.load(f)
        assert data["base_currency"] == "EUR"

def test_data_binder(temp_workspace):
    binder = DataBinder(workspace_root=temp_workspace)
    
    # Create simple DAG with data ingestion node
    dag = DAG()
    ingest_node = DAGNode(
        id="data_ingestion",
        name="Data Ingestion",
        description="Ingest prices",
        blockId="DataIngestionBlock"
    )
    dag.add_node(ingest_node)
    
    # Bind
    binder.bind_portfolio_data(dag, "Calculate VaR for portfolio")
    
    # Check node inputs were populated conformed
    inputs = ingest_node.inputs
    assert inputs is not None
    assert "file_paths" in inputs
    assert "positions" in inputs
    assert "prices" in inputs

@pytest.mark.anyio
async def test_parent_agent_image_scan(temp_workspace):
    from agent.parent_agent import ParentAgent
    agent = ParentAgent()
    agent.workspace_root = temp_workspace
    
    # Create a mock image file
    mock_img_path = os.path.join(temp_workspace, "dashboard.png")
    with open(mock_img_path, "wb") as f:
        f.write(b"fake image data")
        
    # Execute image scan query
    query = f"scan image {mock_img_path}"
    result = await agent.chat_complete(query)
    
    assert "DAGR Multimodal Scanner" in result
    assert "SUCCESS" in result
    assert os.path.basename(mock_img_path) in result
