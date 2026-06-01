"""
Conversation Agent — Phase 2.

Reads raw user input and converts it into a StructuredTask using the LLM.
This is always the FIRST step in the pipeline before anything else runs.
"""

import json
import logging
from agent.llm import get_default_llm
from agent.models import StructuredTask
from agent.prompts import get_conversation_agent_prompt

logger = logging.getLogger(__name__)


class ConversationAgent:
    """
    Parses a raw user message into a clean StructuredTask.

    If the LLM returns malformed JSON (e.g. when using MockLLM),
    it falls back to a heuristic keyword-based parser so the system
    never crashes and always produces a valid StructuredTask.
    """

    # Keywords that strongly suggest a pipeline/DAG is needed
    DAG_KEYWORDS = [
        "build", "create", "run", "generate", "design", "make",
        "pipeline", "workflow", "analysis", "calculate", "compute",
        "ingest", "fetch", "analyse", "analyze", "process",
        "var", "volatility", "stress", "exposure", "returns",
        "risk", "report", "portfolio", "backtest",
    ]

    DATA_KEYWORDS = ["ingest", "fetch", "load", "price", "fx", "currency", "validate", "adjustment", "data"]
    RISK_KEYWORDS = ["var", "volatility", "risk", "returns", "stress", "factor", "exposure", "shortfall", "beta", "drawdown"]
    REPORT_KEYWORDS = ["report", "summary", "profile", "output", "export", "generate report", "display"]

    def __init__(self):
        self.llm = get_default_llm()
        self.prompt = get_conversation_agent_prompt()

    def _heuristic_parse(self, message: str) -> StructuredTask:
        """
        Fallback parser used when the LLM does not return valid JSON
        (e.g. when running with MockLLM in offline/test mode).
        Uses keyword matching to make a best-guess StructuredTask.
        """
        lower = message.lower()

        requires_dag = any(kw in lower for kw in self.DAG_KEYWORDS)

        domains = []
        if any(kw in lower for kw in self.DATA_KEYWORDS):
            domains.append("data")
        if any(kw in lower for kw in self.RISK_KEYWORDS):
            domains.append("risk")
        if any(kw in lower for kw in self.REPORT_KEYWORDS):
            domains.append("report")

        # Default: if DAG is needed but no domain found, assume risk
        if requires_dag and not domains:
            domains = ["risk"]

        # Determine routing pattern heuristic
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

        task_description = (
            f"Build an analytical pipeline for: {message}"
            if requires_dag
            else f"Answer the question: {message}"
        )

        logger.info(
            "[ConversationAgent] Heuristic parse — requires_dag=%s, domains=%s, routing_pattern=%s",
            requires_dag, domains, routing_pattern
        )

        return StructuredTask(
            original_intent=message,
            requires_dag=requires_dag,
            task_description=task_description,
            domains_involved=domains,
            routing_pattern=routing_pattern,
        )

    def parse(self, message: str) -> StructuredTask:
        """
        Main method. Sends the user's message to the LLM and returns a StructuredTask.
        Falls back to heuristic parsing if the LLM reply or structured generation fails.
        """
        try:
            # Bind StructuredTask directly to the LLM to guarantee schema compliance
            structured_llm = self.llm.with_structured_output(StructuredTask)
            chain = self.prompt | structured_llm
            
            task = chain.invoke({"message": message})
            logger.info("[ConversationAgent] LLM parsed task: %s", task.model_dump())
            return task

        except Exception as e:
            logger.warning(
                "[ConversationAgent] Structured generation failed (%s). Falling back to heuristic parser.", e
            )
            return self._heuristic_parse(message)

