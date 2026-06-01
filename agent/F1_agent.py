import logging
from copy import deepcopy
from typing import Optional
from agent.llm import get_default_llm
from agent.models import PatchInstruction
from agent.prompts import get_self_correction_prompt
from runtime.library import Library
from runtime.dag.dag import DAG, DAGNode, Edge
from runtime.dag.execution_engine import ExecutionEngine
from runtime.dag.exceptions import DAGValidationError
import json

logger = logging.getLogger(__name__)

MAX_RETRIES = 3


class F1:

    def __init__(self):
        self.library = Library()
        self.llm = get_default_llm()
        self.prompt = get_self_correction_prompt()

    def _apply_instruction(self, dag: DAG, instruction: PatchInstruction) -> DAG:
        # Create a deep copy to be safe
        dag_copy = deepcopy(dag)
        
        # 1. Add nodes
        for node_data in getattr(instruction, "nodes_to_add", []):
            if isinstance(node_data, dict):
                node_id = node_data.get("id")
                if node_id:
                    dag_copy.add_node(DAGNode(
                        id=node_id,
                        name=node_data.get("name", node_id),
                        description=node_data.get("description", ""),
                        blockId=node_data.get("blockId", ""),
                        inputs=node_data.get("inputs", {})
                    ))
            elif hasattr(node_data, "id"):
                dag_copy.add_node(DAGNode(
                    id=node_data.id,
                    name=getattr(node_data, "name", node_data.id),
                    description=getattr(node_data, "description", ""),
                    blockId=getattr(node_data, "blockId", ""),
                    inputs=getattr(node_data, "inputs", {})
                ))

        # 2. Remove nodes
        for node_id in getattr(instruction, "nodes_to_remove", []):
            if node_id in dag_copy.nodes:
                del dag_copy.nodes[node_id]

        # 3. Add edges
        for edge_data in getattr(instruction, "edges_to_add", []):
            if len(edge_data) == 2:
                dag_copy.add_edge(Edge(source=edge_data[0], target=edge_data[1]))

        # 4. Remove edges
        for edge_data in getattr(instruction, "edges_to_remove", []):
            if len(edge_data) == 2:
                dag_copy.edges = [
                    e for e in dag_copy.edges
                    if not (e.source == edge_data[0] and e.target == edge_data[1])
                ]
                
        return dag_copy

    def _build_nodes_description(self, dag: DAG) -> str:
        lines = []
        for node_id, node in dag.nodes.items():
            lines.append(f"  - id={node_id}, blockId={node.blockId}")
        return "\n".join(lines) if lines else "  (no nodes)"

    def _build_edges_description(self, dag: DAG) -> str:
        lines = [f"  - {e.source} → {e.target}" for e in dag.edges]
        return "\n".join(lines) if lines else "  (no edges)"

    def _build_available_blocks(self) -> str:
        lines = [
            f"  - blockId={block_id}"
            for block_id in self.library.blocks.keys()
        ]
        return "\n".join(lines) if lines else "  (no blocks)"

    def _validate(self, dag: DAG) -> tuple[bool, list[str], list[str]]:
        """
        Run the real DAG validator.
        Returns (is_valid, validation_errors, missing_blocks).
        """
        try:
            engine = ExecutionEngine(dag)
            engine.validate_dag()
            return True, [], []
        except DAGValidationError as e:
            return False, e.validation_errors, e.missing_blocks
        except Exception as e:
            return False, [str(e)], []

    def _apply_llm_fix(
        self, dag: DAG, errors: list[str], missing_blocks: list[str]
    ) -> DAG:
        all_errors = errors + [f"Missing block: {b}" for b in missing_blocks]
        errors_text = "\n".join(f"  - {e}" for e in all_errors)
        nodes_desc = self._build_nodes_description(dag)
        edges_desc = self._build_edges_description(dag)
        blocks_desc = self._build_available_blocks()

        try:
            # Bind PatchInstruction directly to the LLM to get validated output natively
            structured_llm = self.llm.with_structured_output(PatchInstruction)
            chain = self.prompt | structured_llm
            
            instruction = chain.invoke({
                "errors": errors_text,
                "current_nodes": nodes_desc,
                "current_edges": edges_desc,
                "available_blocks": blocks_desc,
            })

            logger.info("[F1] Applying fix: %s", instruction.model_dump())
            return self._apply_instruction(dag, instruction)

        except Exception as e:
            logger.warning(
                "[F1] LLM fix failed (%s). DAG unchanged for this attempt.", e
            )
            return dag


    def _safe_fallback_dag(self) -> Optional[DAG]:
    
        for dag_id, dag in self.library.predefined_dags.items():
            logger.warning(
                "[F1] All retries exhausted. "
                "Falling back to safe template: %s", dag_id
            )
            return deepcopy(dag)
        return None

    def validate_and_correct(self, dag: DAG) -> tuple[DAG, bool]:
       
        # Reset DAG state before validation (engine mutates dag_status)
        dag.dag_status = None
        dag.validation_errors = []

        is_valid, errors, missing_blocks = self._validate(dag)

        if is_valid:
            logger.info("[F1] DAG is valid on first check. ")
            return dag, True

        logger.warning(
            "[F1] DAG invalid. Starting correction loop (max %d retries).",
            MAX_RETRIES
        )

        for attempt in range(1, MAX_RETRIES + 1):
            logger.info("[F1] Correction attempt %d/%d", attempt, MAX_RETRIES)

            # Reset state before each retry
            dag.dag_status = None
            dag.validation_errors = []

            dag = self._apply_llm_fix(dag, errors, missing_blocks)

            # Reset state before re-validating
            dag.dag_status = None
            dag.validation_errors = []

            is_valid, errors, missing_blocks = self._validate(dag)

            if is_valid:
                logger.info(
                    "[F1] DAG corrected successfully on attempt %d. ", attempt
                )
                return dag, False

        # All retries exhausted — use safe fallback template
        logger.error(
            "[F1] All %d correction attempts failed. Using safe fallback.", MAX_RETRIES
        )
        fallback = self._safe_fallback_dag()
        if fallback:
            return fallback, False

        # Absolute last resort: return the last attempted DAG as-is
        return dag, False
