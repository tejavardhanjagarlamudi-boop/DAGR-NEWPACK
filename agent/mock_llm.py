import os
import re
from typing import List, Any, Optional
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.callbacks import AsyncCallbackManagerForLLMRun, CallbackManagerForLLMRun

# Mock response that will always be returned
MOCK_LLM_RESPONSE = """This is a mock LLM response. The chatbot agent is working correctly!

I can help you with:
- Creating and managing DAGs (Directed Acyclic Graphs)
- Finding and using blocks from the library
- Understanding data pipelines and workflows

The WebSocket connection is functioning properly, and the entire pipeline from the frontend chat interface through FastAPI to the chatbot agent is operational."""


class MockLLM(BaseChatModel):
    """Mock LLM that always returns the same response for testing purposes."""

    response: str = MOCK_LLM_RESPONSE

    @property
    def _llm_type(self) -> str:
        return "mock"

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Generate a response - always returns the same mock response."""
        message = AIMessage(content=self.response)
        generation = ChatGeneration(message=message)
        return ChatResult(generations=[generation])

    async def _agenerate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[AsyncCallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Async generate - always returns the same mock response."""
        message = AIMessage(content=self.response)
        generation = ChatGeneration(message=message)
        return ChatResult(generations=[generation])

    def with_structured_output(self, schema: Any, **kwargs: Any) -> Any:
        """Override with_structured_output to return a mock object conforming to the schema."""
        from langchain_core.runnables import RunnableLambda

        def _mock_structured_invoke(input_data: Any, *args: Any, **kwargs: Any) -> Any:
            # Dynamically import inside the function to prevent circular dependency
            from agent.models import StructuredTask, PatchInstruction, DAGSummary, SubgraphResult, LedgerEntry, TemplateFindResult, OntologicalMapping, GuardrailCheckResult, NodeRiskCategory, SemanticOntologicalMapping
            from agent.dag_generator import AtomicActionsOutput
            
            schema_name = getattr(schema, "__name__", str(schema))
            
            if schema_name == "StructuredTask" or schema is StructuredTask:
                # Robustly extract the raw message text from the input data (which is a ChatPromptValue in LCEL)
                message_text = ""
                if isinstance(input_data, dict):
                    message_text = input_data.get("message", "") or input_data.get("prompt", "")
                elif hasattr(input_data, "messages"):
                    msgs = input_data.messages
                    message_text = getattr(msgs[-1], "content", "") if msgs else ""
                elif hasattr(input_data, "to_messages"):
                    msgs = input_data.to_messages()
                    message_text = getattr(msgs[-1], "content", "") if msgs else ""
                elif isinstance(input_data, (list, tuple)):
                    message_text = getattr(input_data[-1], "content", "") if input_data else ""
                else:
                    message_text = str(input_data)
                
                message_text = str(message_text).strip()

                lower = message_text.lower()
                requires_dag = any(kw in lower for kw in [
                    "build", "create", "run", "generate", "design", "make",
                    "pipeline", "workflow", "analysis", "calculate", "compute",
                    "ingest", "fetch", "analyse", "analyze", "process",
                    "var", "volatility", "stress", "exposure", "returns",
                    "risk", "report", "portfolio", "backtest",
                ])
                domains = []
                if any(kw in lower for kw in ["ingest", "fetch", "load", "price", "fx", "currency", "validate", "adjustment", "data"]):
                    domains.append("data")
                if any(kw in lower for kw in ["var", "volatility", "risk", "returns", "stress", "factor", "exposure", "shortfall", "beta", "drawdown"]):
                    domains.append("risk")
                if any(kw in lower for kw in ["report", "summary", "profile", "output", "export", "generate report", "display"]):
                    domains.append("report")
                if requires_dag and not domains:
                    domains = ["risk"]
                
                # Determine routing pattern
                routing_pattern = "centralized"
                if "hybrid" in lower:
                    routing_pattern = "hybrid"
                elif "delegated" in lower:
                    routing_pattern = "delegated"
                elif "centralized" in lower:
                    routing_pattern = "centralized"
                else:
                    if len(domains) > 1:
                        routing_pattern = "hybrid"
                    elif len(domains) == 1:
                        routing_pattern = "delegated"
                    else:
                        routing_pattern = "centralized"
                
                return StructuredTask(
                    original_intent=message_text,
                    requires_dag=requires_dag,
                    task_description=f"Build an analytical pipeline for: {message_text}" if requires_dag else f"Answer: {message_text}",
                    domains_involved=domains,
                    routing_pattern=routing_pattern,
                )
            
            elif schema_name == "SubgraphResult" or schema is SubgraphResult:
                input_str = str(input_data).lower()
                
                if "data" in input_str:
                    return SubgraphResult(
                        atomic_actions=["load csv price data", "clean null values", "adjust daily split factors"],
                        action_edges=[
                            ["load csv price data", "clean null values"],
                            ["clean null values", "adjust daily split factors"]
                        ],
                        output_variables=[
                            LedgerEntry(variable_name="adjusted_prices", source_node="adjust daily split factors", description="Cleaned and adjusted asset prices")
                        ]
                    )
                elif "report" in input_str:
                    return SubgraphResult(
                        atomic_actions=["generate dashboard summary", "export to pdf report", "email status notification"],
                        action_edges=[
                            ["generate dashboard summary", "export to pdf report"],
                            ["export to pdf report", "email status notification"]
                        ],
                        output_variables=[
                            LedgerEntry(variable_name="report_status", source_node="email status notification", description="Confirmation status of the generated report")
                        ]
                    )
                else:  # default or "risk"
                    return SubgraphResult(
                        atomic_actions=["calculate daily asset returns", "compute rolling historical volatility", "run historical simulation VaR"],
                        action_edges=[
                            ["calculate daily asset returns", "compute rolling historical volatility"],
                            ["calculate daily asset returns", "run historical simulation VaR"]
                        ],
                        output_variables=[
                            LedgerEntry(variable_name="asset_returns", source_node="calculate daily asset returns", description="Daily asset returns"),
                            LedgerEntry(variable_name="portfolio_var", source_node="run historical simulation VaR", description="Value at Risk metric")
                        ]
                    )
            
            elif schema_name == "AtomicActionsOutput" or schema is AtomicActionsOutput:
                return AtomicActionsOutput(
                    atomic_actions=["ingest price data", "calculate VaR", "generate report"],
                    action_edges=[["ingest price data", "calculate VaR"], ["calculate VaR", "generate report"]]
                )
                
            elif schema_name == "PatchInstruction" or schema is PatchInstruction:
                input_str = str(input_data).lower()
                if "faulty_yahoo_fetcher" in input_str or "connectionerror" in input_str:
                    return PatchInstruction(
                        nodes_to_add=[{
                            "id": "healing_node",
                            "name": "Healing Node",
                            "description": "Injected node to repair connection",
                            "blockId": "Sample 1",
                            "inputs": {}
                        }],
                        nodes_to_remove=["broken_node"],
                        edges_to_add=[],
                        edges_to_remove=[]
                    )
                else:
                    return PatchInstruction(
                        nodes_to_add=[],
                        nodes_to_remove=[],
                        edges_to_add=[],
                        edges_to_remove=[]
                    )
            elif schema_name == "TemplateFindResult" or schema is TemplateFindResult:
                input_str = str(input_data).lower()
                if "returns" in input_str or "portfolio" in input_str:
                    return TemplateFindResult(
                        template_id="risk_portfolio_returns",
                        similarity_score=0.95,
                        routing="patch"
                    )
                elif "var" in input_str or "shortfall" in input_str:
                    return TemplateFindResult(
                        template_id="risk_var_es",
                        similarity_score=0.95,
                        routing="patch"
                    )
                elif "distribution" in input_str or "drawdown" in input_str:
                    return TemplateFindResult(
                        template_id="risk_distribution",
                        similarity_score=0.95,
                        routing="patch"
                    )
                elif "factor" in input_str:
                    return TemplateFindResult(
                        template_id="risk_factor",
                        similarity_score=0.95,
                        routing="patch"
                    )
                elif "stress" in input_str:
                    return TemplateFindResult(
                        template_id="risk_stress_test",
                        similarity_score=0.95,
                        routing="patch"
                    )
                elif "exposure" in input_str or "concentration" in input_str:
                    return TemplateFindResult(
                        template_id="risk_exposure",
                        similarity_score=0.95,
                        routing="patch"
                    )
                else:
                    return TemplateFindResult(
                        template_id="none",
                        similarity_score=0.1,
                        routing="scratch"
                    )
 
            elif schema_name == "DAGSummary" or schema is DAGSummary:
                return DAGSummary(
                    conversational_explanation="I have constructed a comprehensive financial analytics pipeline to calculate the Value at Risk (VaR) for your portfolio. The workflow ingests price data, computes asset-level daily returns, runs a historical simulation VaR model, aggregates the metrics, and generates a PDF report.",
                    key_highlights=[
                        "Automated ingestion of price and FX data",
                        "Historical simulation VaR computation",
                        "Formatted PDF report generation"
                    ]
                )
            
            elif schema_name == "OntologicalMapping" or schema is OntologicalMapping:
                return OntologicalMapping(
                    explanation="Seamless mapping of upstream outputs to downstream parameters based on semantic financial context.",
                    mapping_code_or_config="input_data = output_data"
                )
            
            elif schema_name == "GuardrailCheckResult" or schema is GuardrailCheckResult:
                input_str = str(input_data).lower()
                if "sensitive" in input_str or "confidential" in input_str or "unsecure" in input_str:
                    return GuardrailCheckResult(
                        is_compliant=False,
                        explanation="Detected direct flow of sensitive raw financial prices/PII into external reporting block without sanitation.",
                        remediation_action="inject_anonymizer"
                    )
                else:
                    return GuardrailCheckResult(
                        is_compliant=True,
                        explanation="Data flow connections comply with standard internal governance policy rules.",
                        remediation_action="allow"
                    )
            
            elif schema_name == "NodeRiskCategory" or schema is NodeRiskCategory:
                input_str = str(input_data).lower()
                if "report" in input_str or "email" in input_str or "export" in input_str or "db" in input_str:
                    return NodeRiskCategory(
                        node_id="mock_node",
                        risk_level="CRITICAL",
                        reason="Database write or external data dissemination presents high operational risk."
                    )
                elif "returns" in input_str or "var" in input_str or "volatility" in input_str:
                    return NodeRiskCategory(
                        node_id="mock_node",
                        risk_level="WARNING",
                        reason="Calculation node representing key analytics computation."
                    )
                else:
                    return NodeRiskCategory(
                        node_id="mock_node",
                        risk_level="SAFE",
                        reason="Standard low-impact data ingestion or preparation block."
                    )
            
            elif schema_name == "SemanticOntologicalMapping" or schema is SemanticOntologicalMapping:
                input_str = str(input_data).lower()
                mappings = {}
                if "ingest" in input_str or "dataingestion" in input_str:
                    mappings = {
                        "file_paths": "file_paths",
                        "positions": "positions",
                        "prices": "prices",
                        "fx_rates": "fx_rates",
                        "transactions": "transactions",
                        "benchmarks": "benchmarks"
                    }
                elif "returns" in input_str:
                    mappings = {
                        "adjusted_prices": "prices",
                        "positions": "positions",
                        "transactions": "transactions",
                        "base_ccy": "base_ccy"
                    }
                elif "var" in input_str:
                    mappings = {
                        "weights": "weights",
                        "historical_prices": "prices",
                        "historical_fx": "fx_rates",
                        "valuations": "positions"
                    }
                elif "adjustment" in input_str:
                    mappings = {
                        "prices": "prices",
                        "corporate_actions": "corporate_actions"
                    }
                elif "fx" in input_str or "currency" in input_str:
                    mappings = {
                        "positions": "positions",
                        "fx_rates": "fx_rates",
                        "base_ccy": "base_ccy"
                    }
                elif "alpha" in input_str:
                    mappings = {
                        "portfolio_returns": "portfolio_returns",
                        "benchmark_returns": "benchmark_returns",
                        "risk_free_rate": "risk_free_rate",
                        "market_returns": "market_returns"
                    }
                else:
                    mappings = {
                        "positions": "positions",
                        "prices": "prices",
                        "weights": "weights",
                        "base_ccy": "base_ccy"
                    }
                return SemanticOntologicalMapping(
                    mappings=mappings,
                    explanation="Synthesized dynamic semantic mapping based on block name and metadata."
                )
            
            # General fallback if schema supports dictionary instantiation
            if hasattr(schema, "model_validate"):
                return schema.model_validate({})
            return schema()

        return RunnableLambda(_mock_structured_invoke)
