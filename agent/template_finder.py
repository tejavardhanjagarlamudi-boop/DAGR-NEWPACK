"""
Template Finder — Phase 3.

Searches the library's predefined DAG templates and finds the closest match
to the user's task. Returns a TemplateFindResult with a similarity score
and routing decision (patch / heavy_edit / scratch).
"""

import json
import logging
from typing import List
from agent.llm import get_default_llm
from agent.models import TemplateFindResult
from agent.prompts import get_template_finder_prompt
from runtime.library import Library

logger = logging.getLogger(__name__)

# Score thresholds that control routing
PATCH_THRESHOLD = 0.85
HEAVY_EDIT_THRESHOLD = 0.50


class TemplateFinder:
    """
    Finds the best-matching predefined DAG template for a given task.

    Strategy:
    1. Build a human-readable description of every predefined template
       (using the template's nodes and edges).
    2. Send the task + template list to the LLM for scoring.
    3. Parse the LLM response into a TemplateFindResult.
    4. If the LLM fails (e.g. MockLLM), fall back to ChromaDB semantic search
       on the task description and use word-overlap scoring.
    """

    def __init__(self):
        self.library = Library()
        self.llm = get_default_llm()
        self.prompt = get_template_finder_prompt()

    def _build_templates_description(self) -> str:
        """
        Build a human-readable list of all predefined templates for the LLM.
        """
        lines = []
        for dag_id, dag in self.library.predefined_dags.items():
            node_names = [n.name for n in dag.nodes.values()]
            lines.append(f"- Template ID: {dag_id}")
            lines.append(f"  Steps: {', '.join(node_names)}")
        return "\n".join(lines) if lines else "No predefined templates available."

    def _keyword_score(self, task_description: str, dag_id: str, dag) -> float:
        """
        Simple keyword overlap scoring used as a fallback when the LLM
        does not return valid JSON (e.g. MockLLM mode).
        """
        task_words = set(task_description.lower().split())
        dag_words = set()
        dag_words.update(dag_id.lower().replace("_", " ").split())
        for node in dag.nodes.values():
            dag_words.update(node.name.lower().split())
            dag_words.update(node.blockId.lower().split())

        if not dag_words:
            return 0.0

        overlap = len(task_words & dag_words)
        return min(overlap / max(len(task_words), 1), 1.0)

    def _heuristic_find(self, task_description: str) -> TemplateFindResult:
        """
        Fallback: Score every predefined template by keyword overlap
        and return the best match.
        """
        best_id = "none"
        best_score = 0.0

        for dag_id, dag in self.library.predefined_dags.items():
            score = self._keyword_score(task_description, dag_id, dag)
            if score > best_score:
                best_score = score
                best_id = dag_id

        if best_score >= PATCH_THRESHOLD:
            routing = "patch"
        elif best_score >= HEAVY_EDIT_THRESHOLD:
            routing = "heavy_edit"
        else:
            routing = "scratch"
            best_id = "none"

        logger.info(
            "[TemplateFinder] Heuristic match — template=%s, score=%.2f, routing=%s",
            best_id, best_score, routing
        )

        return TemplateFindResult(
            template_id=best_id,
            similarity_score=best_score,
            routing=routing,
        )

    def find(self, task_description: str) -> TemplateFindResult:
        """
        Main method. Returns the best matching template and routing decision.
        """
        if not self.library.predefined_dags:
            logger.warning("[TemplateFinder] No predefined templates in library. Routing to scratch.")
            return TemplateFindResult(template_id="none", similarity_score=0.0, routing="scratch")

        templates_list = self._build_templates_description()

        try:
            structured_llm = self.llm.with_structured_output(TemplateFindResult)
            chain = self.prompt | structured_llm
            result = chain.invoke({
                "task_description": task_description,
                "templates_list": templates_list,
            })

            logger.info(
                "[TemplateFinder] LLM match — template=%s, score=%.2f, routing=%s",
                result.template_id, result.similarity_score, result.routing
            )
            return result

        except Exception as e:
            logger.warning(
                "[TemplateFinder] Structured generation failed (%s). Falling back to heuristic.", e
            )
            return self._heuristic_find(task_description)
