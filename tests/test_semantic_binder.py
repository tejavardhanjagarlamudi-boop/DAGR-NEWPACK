import os
os.environ["USE_LOCAL_LLM"] = "false"
os.environ["USE_MOCK_LLM"] = "true"

import pytest
from agent.data_binder import DataBinder
from runtime.dag.dag import DAG, DAGNode

def test_semantic_ontological_binder_integration(tmp_path):
    # 1. Create a dummy workspace layout
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    exces = workspace / "exces"
    exces.mkdir()
    
    # Write a minimal portfolio file
    portfolio_content = """# Portfolio Overview
| Metric | Value |
| --- | --- |
| **Total Value** | USD 1000000.00 |
| **Total Assets** | 1 |

## Portfolio Holdings (1 Assets)

| date | asset_id | fund_price | nominal_value | security_units |
| --- | --- | --- | --- | --- |
| 2025-01-01 | TSLA | 100.0 | 1000000.0 | 10000.0 |
"""
    with open(exces / "mock_portfolio_v2.md", "w", encoding="utf-8") as f:
        f.write(portfolio_content)
        
    binder = DataBinder(workspace_root=str(workspace))
    
    # Create a DAG with an ingestion node and a returns calculation node
    dag = DAG()
    ingest_node = DAGNode(
        id="data_ingestion",
        name="Data Ingestion",
        description="Ingest prices",
        blockId="DataIngestionBlock"
    )
    returns_node = DAGNode(
        id="returns_calculation",
        name="Returns Calculation",
        description="Calculate daily returns",
        blockId="ReturnsCalculationBlock"
    )
    dag.add_node(ingest_node)
    dag.add_node(returns_node)
    
    # 2. Bind portfolio data using the user query
    binder.bind_portfolio_data(dag, "Calculate VaR and returns for TSLA portfolio")
    
    # 3. Assertions to verify conformed parameters
    # The ingestion node should have conformed inputs mapped semantically
    assert ingest_node.inputs is not None
    assert "prices" in ingest_node.inputs
    assert "positions" in ingest_node.inputs
    
    # The returns calculation node should have conformed inputs mapped semantically
    assert returns_node.inputs is not None
    assert "adjusted_prices" in returns_node.inputs
    assert "positions" in returns_node.inputs
    assert "base_ccy" in returns_node.inputs
