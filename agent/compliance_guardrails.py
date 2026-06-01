import logging
from typing import List
from agent.llm import get_default_llm
from agent.models import GuardrailCheckResult
from runtime.dag.dag import DAG, DAGNode, Edge
from runtime.library import Library
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)

class ComplianceGuardrails:
    """
    Advanced Guardrail Agent representing uncompromised DAGR-level governance.
    Scans the DAG, evaluates data flow security policies using LLM, and automatically
    injects remediation/anonymizing nodes for non-compliant links.
    """
    def __init__(self):
        self.llm = get_default_llm()
        self.library = Library()

    def get_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_messages([
            ("system", """You are a highly senior AI Security & Compliance Officer at D.A.G.R.
Your role is to enforce data governance and security rules on analytical DAG pipelines.

Specifically, evaluate if sensitive raw data (ingested feeds, prices, credentials) is flowing directly into external/public channels (reports, emails, dashboard summaries) without a proper cleaning, validation, or anonymization block in between.

Rules:
- If a connection is between two safe calculation nodes, remediation_action = "allow" and is_compliant = True.
- If a sensitive source goes directly to a public destination, remediation_action = "inject_anonymizer" and is_compliant = False.
- If it is completely malicious or unsafe, remediation_action = "block".

Ensure your output matches the GuardrailCheckResult schema exactly."""),
            ("human", """Evaluate the following connection for compliance:
Upstream Node: id='{source_id}', blockId='{source_block_id}', name='{source_name}'
Security Profile: {source_profile}

Downstream Node: id='{target_id}', blockId='{target_block_id}', name='{target_name}'
Security Profile: {target_profile}

Is this link compliant with enterprise security policies?""")
        ])

    def _infer_security_profile(self, node: DAGNode) -> str:
        """Helper to dynamically infer the security profile based on the block characteristics."""
        bid = (node.blockId or "").lower()
        nid = (node.id or "").lower()
        
        # 1. Ingestion / pricing source nodes are sensitive
        if any(kw in bid or kw in nid for kw in ["ingest", "price", "db", "source", "confidential", "sensitive", "credentials"]):
            return "CONFIDENTIAL - Contains raw, unencrypted client transaction data/asset positions."
        
        # 2. Reporting / export nodes are external/public
        if any(kw in bid or kw in nid for kw in ["report", "email", "summary", "external", "public", "export", "dashboard"]):
            return "EXTERNAL/PUBLIC - Exposes metrics directly to end-users or external stakeholders."
            
        return "INTERNAL - Standard processing and mathematical calculation node."

    def scan_and_remediate(self, dag: DAG, user_context: str) -> DAG:
        """
        Scans all edges in the DAG. If any connection violates security policies,
        it uses the 3B/default LLM to decide on remediation and automatically injects
        anonymizer nodes when needed.
        """
        logger.info("[ComplianceGuardrails] Scanning DAG for security and compliance violations...")
        
        edges_to_scan = list(dag.edges)
        edges_to_remove = []
        nodes_to_add = []
        edges_to_add = []
        
        prompt_template = self.get_prompt()
        structured_llm = self.llm.with_structured_output(GuardrailCheckResult)
        chain = prompt_template | structured_llm

        for edge in edges_to_scan:
            source_node = dag.nodes.get(edge.source)
            target_node = dag.nodes.get(edge.target)
            
            if not source_node or not target_node:
                continue

            # Identify if it is a potential boundary violation (Sensitive -> Public)
            source_profile = self._infer_security_profile(source_node)
            target_profile = self._infer_security_profile(target_node)
            
            # If both are internal/safe, we skip LLM call to save time and optimize latency
            if "INTERNAL" in source_profile and "INTERNAL" in target_profile:
                continue
                
            try:
                result: GuardrailCheckResult = chain.invoke({
                    "source_id": source_node.id,
                    "source_block_id": source_node.blockId,
                    "source_name": source_node.name,
                    "source_profile": source_profile,
                    "target_id": target_node.id,
                    "target_block_id": target_node.blockId,
                    "target_name": target_node.name,
                    "target_profile": target_profile
                })
                
                if not result.is_compliant:
                    logger.warning(f"[ComplianceGuardrails] Policy Violation: {result.explanation}")
                    
                    if result.remediation_action == "inject_anonymizer":
                        # Perform automatic uncompromised remediation:
                        # 1. Flag edge for removal
                        edges_to_remove.append(edge)
                        
                        # 2. Inject Anonymizer node
                        anonymizer_id = f"compliance_anonymizer_{source_node.id}_{target_node.id}"
                        anonymizer_node = DAGNode(
                            id=anonymizer_id,
                            name="Compliance Data Anonymizer",
                            description="Automatically injected to sanitize sensitive data before public export.",
                            blockId="Data Validation",  # Maps to standard validation block
                            inputs={}
                        )
                        nodes_to_add.append(anonymizer_node)
                        
                        # 3. Create replacement edges
                        edges_to_add.append(Edge(source=source_node.id, target=anonymizer_id))
                        edges_to_add.append(Edge(source=anonymizer_id, target=target_node.id))
                        
                        logger.info(f"[ComplianceGuardrails] Injected compliance node '{anonymizer_id}' successfully.")
                        
                    elif result.remediation_action == "block":
                        # Terminate connection and raise compile error
                        edges_to_remove.append(edge)
                        dag.validation_errors.append(
                            f"Compliance Block: Connection between '{source_node.id}' and '{target_node.id}' is blocked due to policy: {result.explanation}"
                        )
                        
            except Exception as e:
                logger.warning(f"[ComplianceGuardrails] Guardrail evaluation failed: {e}. Defaulting to safe passage.")

        # Apply modifications in-place safely
        for node in nodes_to_add:
            dag.add_node(node)
            
        for edge in edges_to_remove:
            if edge in dag.edges:
                dag.edges.remove(edge)
                
        for edge in edges_to_add:
            dag.add_edge(edge)
            
        return dag
