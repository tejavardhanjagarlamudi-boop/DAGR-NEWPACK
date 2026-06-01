from pydantic import BaseModel, Field
from typing import List, Optional, Literal


class StructuredTask(BaseModel):
   
    original_intent: str = Field(description="The user's original message, preserved exactly.")
    requires_dag: bool = Field(description="True if the user is asking for a pipeline/workflow. False if it is a simple question.")
    task_description: str = Field(description="A clean one-sentence summary of what needs to be done.")
    domains_involved: List[Literal["data", "risk", "report"]] = Field(
        default_factory=list,
        description="Which analytical domains are involved: data ingestion, risk computation, or reporting."
    )
    routing_pattern: Literal["centralized", "hybrid", "delegated"] = Field(
        default="centralized",
        description="Orchestration pattern: centralized (full build), hybrid (multi-agent stitch), or delegated (single expert)"
    )


class LedgerEntry(BaseModel):
    
    variable_name: str = Field(description="The name of the output variable (e.g. 'portfolio_returns').")
    source_node: str = Field(description="The node ID that produces this variable.")
    description: str = Field(description="Plain English description of what this variable contains.")


class SubgraphResult(BaseModel):
   
    atomic_actions: List[str] = Field(description="Ordered list of action descriptions for this subgraph.")
    action_edges: List[List[str]] = Field(description="List of [source_action, target_action] dependency pairs.")
    output_variables: List[LedgerEntry] = Field(
        default_factory=list,
        description="Variables this subgraph produces, available to downstream agents."
    )


class TemplateFindResult(BaseModel):
    
    template_id: str = Field(description="The dag_id of the best matching predefined template.")
    similarity_score: float = Field(description="Match score between 0.0 and 1.0. Higher = closer match.")
    routing: Literal["patch", "heavy_edit", "scratch"] = Field(
        description="How to proceed: 'patch' (>85%), 'heavy_edit' (50-85%), or 'scratch' (<50%)."
    )


class PatchInstruction(BaseModel):
    
    nodes_to_add: List[dict] = Field(
        default_factory=list,
        description="List of new nodes to add. Each dict has: id, name, description, blockId."
    )
    nodes_to_remove: List[str] = Field(
        default_factory=list,
        description="List of node IDs to remove from the template."
    )
    edges_to_add: List[List[str]] = Field(
        default_factory=list,
        description="List of [source_node_id, target_node_id] edges to add."
    )
    edges_to_remove: List[List[str]] = Field(
        default_factory=list,
        description="List of [source_node_id, target_node_id] edges to remove."
    )


class ValidationResult(BaseModel):
    
    is_valid: bool = Field(description="True if the DAG passed all validation checks.")
    errors: List[str] = Field(default_factory=list, description="List of validation error messages.")
    missing_blocks: List[str] = Field(default_factory=list, description="Block IDs that were not found in the library.")
    attempt_number: int = Field(default=1, description="Which retry attempt this is (1, 2, or 3).")


class DAGSummary(BaseModel):
    """Output model for generating a conversational summary of a DAG."""
    conversational_explanation: str = Field(description="A clean, friendly, professional explanation of the pipeline, describing the steps (ingestion, calculation, reporting) in a way a financial analyst easily understands. Do NOT include raw code, Graphviz notation, or raw JSON.")
    key_highlights: List[str] = Field(description="List of 2-4 key features or highlights of this pipeline (e.g., 'Calculates historical simulation VaR', 'Validates prices before computation').")


class OntologicalMapping(BaseModel):
    """Pydantic model representing semantic mapping config."""
    explanation: str = Field(description="A clean, logical explanation of how upstream outputs map to downstream inputs.")
    mapping_code_or_config: str = Field(description="Structured instructions or mapping expressions (e.g. 'input_field = upstream_field') for this transition.")


class GuardrailCheckResult(BaseModel):
    """Pydantic model representing security compliance check result."""
    is_compliant: bool = Field(description="True if the connection complies with security policies.")
    explanation: str = Field(description="Detailed explanation of the security and compliance reasoning.")
    remediation_action: Literal["allow", "block", "inject_anonymizer"] = Field(description="The action to take: allow the link, block it with an error, or automatically inject a sanitization node.")


class NodeRiskCategory(BaseModel):
    """Pydantic model representing node risk profile."""
    node_id: str = Field(description="The ID of the node being classified.")
    risk_level: Literal["SAFE", "WARNING", "CRITICAL"] = Field(description="Operational risk category: SAFE, WARNING, or CRITICAL.")
    reason: str = Field(description="Operational justification for the risk classification.")


class SemanticOntologicalMapping(BaseModel):
    """Pydantic model representing dynamic variable mapping between parsed workspace datasets and block inputs."""
    mappings: dict = Field(
        default_factory=dict,
        description="A dictionary mapping expected block input argument names (keys) to available workspace variables (values)."
    )
    explanation: str = Field(
        description="Detailed semantic reasoning explaining why these fields were matched."
    )


