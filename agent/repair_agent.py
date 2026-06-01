import logging
from agent.llm import get_default_llm
from agent.models import PatchInstruction
from runtime.dag.dag import DAG, DAGNode
from runtime.library import Library
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)

class RuntimeRepairAgent:
    """
    Advanced Runtime Self-Healing Agent.
    Triggered when a node throws an exception during execution. Captures trace details,
    diagnoses the root cause, and generates a PatchInstruction to repair/swap the failing
    block live during execution.
    """
    def __init__(self):
        self.llm = get_default_llm()
        self.library = Library()

    def get_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_messages([
            ("system", """You are a highly skilled Site Reliability Engineer & Agent Runtime Repair specialist at D.A.G.R.
A node in the active computational DAG has crashed during execution. Your role is to formulate a precise, surgical PatchInstruction to heal the pipeline.

You will be given:
1. Details of the failed node (id, blockId, name).
2. The runtime inputs that were passed to the node.
3. The exact exception traceback/error message.
4. Available alternative blocks in the library.

Remediation Strategies:
- If the inputs are incorrectly named or have bad formatting: correct/update the inputs or inject/add a correction block.
- If the block itself is failing (e.g. API down, file missing): swap the failed blockId to a safe fallback blockId (e.g. changing an online Fetch block to a static CSV Load block).

Ensure your output matches the PatchInstruction schema exactly."""),
            ("human", """Failed Node: id='{node_id}', blockId='{node_block_id}', name='{node_name}'
Runtime Inputs: {node_inputs}
Exception/Error: {error_message}

Available Library Blocks:
{available_blocks}

Formulate a surgical patch to repair this failure and let the execution continue.""")
        ])

    def diagnose_and_repair(self, dag: DAG, failed_node: DAGNode, error: Exception) -> PatchInstruction:
        """
        Queries the LLM with the crash context to produce a surgical PatchInstruction
        for dynamic runtime healing.
        """
        logger.info(f"[RuntimeRepairAgent] Diagnosing runtime failure on node '{failed_node.id}'...")
        
        all_blocks = self.library.get_blocks()
        blocks_desc = "\n".join([f"  • blockId={b.get_block_id()} - {b.get_block_description()}" for b in all_blocks])

        prompt_template = self.get_prompt()
        try:
            # Bind PatchInstruction for absolute schema safety under 3B/default models
            structured_llm = self.llm.with_structured_output(PatchInstruction)
            chain = prompt_template | structured_llm
            instruction: PatchInstruction = chain.invoke({
                "node_id": failed_node.id,
                "node_block_id": failed_node.blockId,
                "node_name": failed_node.name,
                "node_inputs": str(failed_node.inputs or {}),
                "error_message": str(error),
                "available_blocks": blocks_desc
            })
            
            logger.info(f"[RuntimeRepairAgent] Compiled repair patch successfully: {instruction.model_dump()}")
            return instruction
            
        except Exception as e:
            logger.error(f"[RuntimeRepairAgent] Repair prompt failed: {e}. Returning empty patch.")
            return PatchInstruction(nodes_to_add=[], nodes_to_remove=[], edges_to_add=[], edges_to_remove=[])
