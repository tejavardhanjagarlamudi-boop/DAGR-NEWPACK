"""
Patch Agent — Phase 3.

Takes an existing predefined DAG template as a base and applies
surgical, minimal changes (adding/removing nodes and edges) to make
it match the user's specific request precisely.
"""

import json
import logging
from copy import deepcopy
from typing import Dict
from agent.llm import get_default_llm
from agent.models import PatchInstruction
from agent.prompts import get_patch_agent_prompt
from runtime.library import Library
from runtime.dag.dag import DAG, DAGNode, Edge

logger = logging.getLogger(__name__)


class PatchAgent:
    """
    Applies a minimal patch to an existing predefined DAG template.

    Steps:
    1. Deep-copy the base template (never mutate the original).
    2. Ask the LLM to produce a PatchInstruction (which nodes/edges to add or remove).
    3. Apply the instruction to the copied DAG.
    4. Return the modified DAG ready for validation.

    Fallback: If the LLM returns invalid JSON (MockLLM mode), the agent
    returns the base template unchanged — it is already a valid, working pipeline.
    """

    def __init__(self):
        self.library = Library()
        self.llm = get_default_llm()
        self.prompt = get_patch_agent_prompt()

    def _build_nodes_description(self, dag: DAG) -> str:
        """Human-readable summary of a DAG's nodes for the LLM prompt."""
        lines = []
        for node_id, node in dag.nodes.items():
            lines.append(f"  - id={node_id}, name={node.name}, blockId={node.blockId}")
        return "\n".join(lines) if lines else "  (no nodes)"

    def _build_edges_description(self, dag: DAG) -> str:
        """Human-readable summary of a DAG's edges for the LLM prompt."""
        lines = [f"  - {e.source} → {e.target}" for e in dag.edges]
        return "\n".join(lines) if lines else "  (no edges)"

    def _build_available_blocks(self) -> str:
        """List of all available block IDs and their names for the LLM."""
        lines = []
        for block_id, block in self.library.blocks.items():
            lines.append(f"  - blockId={block_id}, name={block.get_block_name()}")
        return "\n".join(lines) if lines else "  (no blocks available)"

    def _apply_instruction(self, dag: DAG, instruction: PatchInstruction) -> DAG:
        """
        Applies the PatchInstruction to the DAG in-place.
        Safe: removes first, then adds, to avoid ID conflicts.
        """
        # Step 1 — Remove nodes
        for node_id in instruction.nodes_to_remove:
            if node_id in dag.nodes:
                del dag.nodes[node_id]
                logger.info("[PatchAgent] Removed node: %s", node_id)

        # Step 2 — Remove edges
        edges_to_remove_set = {
            (src, tgt)
            for src, tgt in instruction.edges_to_remove
        }
        dag.edges = [
            e for e in dag.edges
            if (e.source, e.target) not in edges_to_remove_set
        ]
        if edges_to_remove_set:
            logger.info("[PatchAgent] Removed %d edge(s).", len(edges_to_remove_set))

        # Step 3 — Add new nodes
        for node_data in instruction.nodes_to_add:
            node = DAGNode(
                id=node_data.get("id", ""),
                name=node_data.get("name", ""),
                description=node_data.get("description", ""),
                blockId=node_data.get("blockId", ""),
                inputs={},
            )
            dag.nodes[node.id] = node
            logger.info("[PatchAgent] Added node: %s (block=%s)", node.id, node.blockId)

        # Step 4 — Add new edges
        for src, tgt in instruction.edges_to_add:
            dag.edges.append(Edge(source=src, target=tgt))
            logger.info("[PatchAgent] Added edge: %s → %s", src, tgt)

        return dag

    def patch(self, base_dag: DAG, task_description: str) -> DAG:
        """
        Main method.
        Returns a patched copy of the base_dag matching the user's task_description.
        If the LLM fails, returns the original base template unchanged.
        """
        # Always work on a deep copy — never mutate the library's template
        dag_copy = deepcopy(base_dag)

        nodes_desc = self._build_nodes_description(dag_copy)
        edges_desc = self._build_edges_description(dag_copy)
        blocks_desc = self._build_available_blocks()

        try:
            structured_llm = self.llm.with_structured_output(PatchInstruction)
            chain = self.prompt | structured_llm
            instruction = chain.invoke({
                "task_description": task_description,
                "template_nodes": nodes_desc,
                "template_edges": edges_desc,
                "available_blocks": blocks_desc,
            })
            logger.info("[PatchAgent] Applying patch instruction: %s", instruction.model_dump())
            return self._apply_instruction(dag_copy, instruction)

        except Exception as e:
            logger.warning(
                "[PatchAgent] Structured generation failed (%s). "
                "Returning base template unchanged.", e
            )
            # Safe fallback: the base template is already a valid DAG
            return dag_copy
