import logging
from typing import List, Dict
from pydantic import BaseModel
from agent.llm import get_default_llm
from agent.models import SubgraphResult, LedgerEntry
from runtime.library import Library
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)

class BaseSubAgent:
    def __init__(self, domain: str, system_prompt: str):
        self.domain = domain
        self.llm = get_default_llm()
        self.system_prompt = system_prompt
        self.library = Library()

    def get_prompt_template(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_messages([
            ("system", self.system_prompt),
            ("human", "Generate a subgraph for this subtask: {subtask}\n\nAvailable blocks in our library:\n{available_blocks}")
        ])

    def generate_subgraph(self, subtask: str) -> SubgraphResult:
        # Retrieve block templates matching this domain
        all_blocks = self.library.get_blocks()
        domain_blocks = [b for b in all_blocks if self.domain in b.__class__.__module__.lower()]
        if not domain_blocks:
            domain_blocks = all_blocks  # Fallback to all blocks

        blocks_desc = "\n".join([f"  • blockId={b.get_block_id()} - {b.get_block_description()}" for b in domain_blocks])

        prompt = self.get_prompt_template()
        try:
            # Bind Pydantic model for absolute schema normalization (no parser creases)
            structured_llm = self.llm.with_structured_output(SubgraphResult)
            chain = prompt | structured_llm
            result = chain.invoke({
                "subtask": subtask,
                "available_blocks": blocks_desc
            })
            logger.info(f"[{self.__class__.__name__}] Successfully generated subgraph with {len(result.atomic_actions)} actions.")
            return result
        except Exception as e:
            logger.error(f"[{self.__class__.__name__}] Failed to generate subgraph: {e}. Using fallback empty subgraph.")
            return SubgraphResult(atomic_actions=[], action_edges=[], output_variables=[])

class DataAgent(BaseSubAgent):
    def __init__(self):
        super().__init__(
            domain="data",
            system_prompt="""You are a Data Ingestion and Validation specialist subagent.
Your goal is to parse requirements related to loading, parsing, cleaning, and preparing financial data, and return a subgraph.
Always prioritize using available data blocks like ingestors, price adjusters, FX rate loaders, etc.
Output a structured JSON list of atomic actions, edges (dependencies), and output variables."""
        )

class RiskAgent(BaseSubAgent):
    def __init__(self):
        super().__init__(
            domain="risk",
            system_prompt="""You are a Risk Computation expert subagent.
Your goal is to analyze task descriptions regarding returns calculation, volatility, VaR, stress testing, sensitivity, or drawdown, and return a computational subgraph.
Always prioritize using risk blocks.
Output a structured JSON list of atomic actions, edges (dependencies), and output variables."""
        )

class ReportAgent(BaseSubAgent):
    def __init__(self):
        super().__init__(
            domain="report",
            system_prompt="""You are a Report Generation and Output Formatting specialist subagent.
Your goal is to handle requirements related to summarizing results, exporting reports, profiles, or output formats, and return a subgraph.
Always prioritize using reporting or summary blocks.
Output a structured JSON list of atomic actions, edges (dependencies), and output variables."""
        )
