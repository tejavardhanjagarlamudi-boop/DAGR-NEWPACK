import os
os.environ["USE_LOCAL_LLM"] = "false"
os.environ["USE_MOCK_LLM"] = "true"

import pytest
from agent.F1_agent import F1
from runtime.dag.dag import DAG, DAGNode

def test_f1_sandboxed_critic_corrector_loop():
    # Instantiate F1
    f1 = F1()
    
    # Create an invalid DAG (with a missing block to trigger LLM repair)
    dag = DAG()
    node = DAGNode(
        id="broken_node",
        name="Broken Node",
        description="A faulty node that triggers self correction",
        blockId="faulty_yahoo_fetcher"
    )
    dag.add_node(node)
    
    # Run the sandboxed critic-corrector loop
    corrected_dag, was_valid = f1.validate_and_correct(dag)
    
    # Assertions
    # Original dag should not have the injected node (safe, read-only sandboxed validation)
    assert "healing_node" not in dag.nodes
    
    # Corrected dag should have the injected healing node from the mock correction patch
    assert corrected_dag is not None
    assert "healing_node" in corrected_dag.nodes
    assert was_valid is False
