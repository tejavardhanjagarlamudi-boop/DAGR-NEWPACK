import logging
from typing import Dict
from agent.llm import get_default_llm
from agent.models import OntologicalMapping
from runtime.dag.dag import DAG, TransitionDAGNode, DAGNode
from runtime.library import Library
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)

class OntologicalStitcher:
    """
    Advanced agent that performs semantic ontological stitching.
    Connects variables across pipeline nodes, mapping upstream schemas to downstream inputs.
    """
    def __init__(self):
        self.llm = get_default_llm()
        self.library = Library()
        
    def get_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_messages([
            ("system", """You are an Ontological Stitching specialist at D.A.G.R.
Your goal is to analyze an edge between two connected financial calculation blocks and write a precise data-transformation config.

You will be given:
1. Upstream block details (its name, block type, and list of output descriptions).
2. Downstream block details (its name, block type, and list of input descriptions).
3. The overall user prompt context.

Analyze the schemas. Generate:
- An explanation of the semantic relationship.
- A mapping configuration of how the outputs of the upstream block should flow into the inputs of the downstream block (e.g., matching tickers, dates, dataframes, or list parameters).

Ensure it is mathematically and semantically correct, keeping it simple and structured."""),
            ("human", """Upstream Block: id='{source_id}', blockId='{source_block_id}', name='{source_name}'
Outputs:
{source_outputs}

Downstream Block: id='{target_id}', blockId='{target_block_id}', name='{target_name}'
Inputs:
{target_inputs}

User Context: {user_context}""")
        ])

    def stitch_transition(self, source_node: DAGNode, target_node: DAGNode, user_context: str) -> str:
        """
        Uses the 3B/default LLM to semantically align and map outputs of the source node
        to inputs of the target node, returning a precise data_transformation_config string.
        """
        source_block = self.library.get_block_by_id(source_node.blockId)
        target_block = self.library.get_block_by_id(target_node.blockId)
        
        if not source_block or not target_block:
            return "Pass-through transition"

        # Extract outputs and inputs description strings
        out_desc = source_block.get_output_descriptions()
        in_desc = target_block.get_input_descriptions()
        
        source_outputs_str = "\n".join([f"  - {k}: {v}" for k, v in (out_desc or {}).items()]) or "  - None (Generic Output)"
        target_inputs_str = "\n".join([f"  - {k}: {v}" for k, v in (in_desc or {}).items()]) or "  - None (Generic Input)"

        prompt_template = self.get_prompt()
        try:
            # Bind OntologicalMapping for robust schema compliance under 3B/default models
            structured_llm = self.llm.with_structured_output(OntologicalMapping)
            chain = prompt_template | structured_llm
            result: OntologicalMapping = chain.invoke({
                "source_id": source_node.id,
                "source_block_id": source_node.blockId,
                "source_name": source_node.name,
                "source_outputs": source_outputs_str,
                "target_id": target_node.id,
                "target_block_id": target_node.blockId,
                "target_name": target_node.name,
                "target_inputs": target_inputs_str,
                "user_context": user_context
            })
            
            logger.info(f"[OntologicalStitcher] Mapped '{source_node.id}' to '{target_node.id}' successfully.")
            return f"Explanation: {result.explanation}\nMapping Configuration:\n{result.mapping_code_or_config}"
            
        except Exception as e:
            logger.warning(f"[OntologicalStitcher] Failed to perform semantic stitch: {e}. Falling back to static pass-through.")
            # Fallback to a nice, human-readable schema matching layout
            lines = [
                "Upstream outputs:",
                source_outputs_str,
                "Downstream expects:",
                target_inputs_str,
                "Transformation: Pass-through (local heuristics)."
            ]
            return "\n".join(lines)
