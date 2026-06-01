import logging
from agent.llm import get_default_llm
from agent.models import NodeRiskCategory
from runtime.dag.dag import DAG, DAGNode
from runtime.library import Library
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)

class RiskStager:
    """
    Advanced Operational Risk Staging Agent.
    Evaluates every node in a validated DAG for operational impact, classifies them into
    risk levels, and injects runtime approval guardrail flags for Critical stages.
    """
    def __init__(self):
        self.llm = get_default_llm()
        self.library = Library()

    def get_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_messages([
            ("system", """You are a highly analytical Operational Risk Specialist at D.A.G.R.
Your goal is to inspect a computational node and classify its operational risk profile.

Operational Risk Categories:
- CRITICAL: Any block that writes to external databases, exports public data, generates final PDF files, or triggers notifications/actions. These require STRICT human staging/approvals before running.
- WARNING: Core computational blocks (VaR, Expected Shortfall, factor calculation) that consume considerable CPU/memory or produce key metric values.
- SAFE: Standard preparation, loading, or local internal formatting nodes with zero external impact.

Return your response strictly matching the NodeRiskCategory schema."""),
            ("human", """Classify the risk level of this node:
Node ID: '{node_id}'
Block Type: '{block_id}'
Node Name: '{node_name}'
Description: '{description}'

Under which operational risk category does this node fall?""")
        ])

    def stage_dag(self, dag: DAG) -> DAG:
        """
        Walks through all nodes in the DAG, classifies their operational risk levels,
        and injects required_approval staging flags on critical execution nodes.
        """
        logger.info("[RiskStager] Generating Staged Execution Blueprint...")
        
        prompt_template = self.get_prompt()
        structured_llm = self.llm.with_structured_output(NodeRiskCategory)
        chain = prompt_template | structured_llm

        for node in dag.nodes.values():
            # Skip transition nodes since they are local pass-throughs (always safe)
            if getattr(node, "blockId", "") == "transition":
                continue
                
            try:
                result: NodeRiskCategory = chain.invoke({
                    "node_id": node.id,
                    "block_id": node.blockId,
                    "node_name": node.name,
                    "description": node.description
                })
                
                # Assign classified risk properties in-place
                if node.inputs is None:
                    node.inputs = {}
                    
                node.inputs["risk_level"] = result.risk_level
                node.inputs["risk_reason"] = result.reason
                
                if result.risk_level == "CRITICAL":
                    node.inputs["requires_approval"] = True
                    node.inputs["approval_status"] = "PENDING"
                    logger.info(f"[RiskStager] Staged approval hook injected on node '{node.id}' (Reason: {result.reason})")
                else:
                    node.inputs["requires_approval"] = False
                    node.inputs["approval_status"] = "APPROVED"
                    
            except Exception as e:
                logger.warning(f"[RiskStager] Failed to stage node '{node.id}': {e}. Defaulting to SAFE.")
                if node.inputs is None:
                    node.inputs = {}
                node.inputs["risk_level"] = "SAFE"
                node.inputs["requires_approval"] = False

        return dag
