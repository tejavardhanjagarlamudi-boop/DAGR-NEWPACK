"""Metadata-only AI workflow planner with JSON validation, single retry, and rule-based fallback."""

from dataclasses import dataclass
import json
import re
from typing import Any, Callable, Dict, List, Optional

from pydantic import BaseModel, Field

from backend.app.ai.providers import LLMProvider, RuleBasedProvider, get_llm_provider
from backend.app.core.config import get_settings
from backend.app.services.scanner import extract_planner_metadata
from backend.app.workflows.registry import APPROVED_REGISTRY
from backend.app.workflows.validator import validate_spec


class WorkflowSpecPayload(BaseModel):
    """Expected JSON schema returned by an LLM planner."""

    nodes: List[str] = Field(min_length=2)
    edges: List[List[str]] = Field(default_factory=list)


@dataclass
class PlanOutput:
    """Planner response containing validated workflow spec and planner provenance."""

    spec: Dict[str, Any]
    planner_used: str
    planner_reason: Optional[str] = None
    metadata_sent: Dict[str, Any] | None = None


def build_planner_prompt(
    metadata: Dict[str, Any],
    nl_prompt: Optional[str] = None,
    previous_error: Optional[str] = None,
) -> str:
    """
    Build a metadata-only prompt instructing the LLM to emit JSON workflow specs
    using ONLY approved node names. Never includes raw dataset rows.
    """
    approved = list(APPROVED_REGISTRY.keys())
    lines = [
        "You are a data-analytics workflow planner.",
        f"Using ONLY these approved node types: {approved}",
        'Return strictly valid JSON matching {"nodes": ["validate", ...], "edges": [["a", "b"], ...]}.',
        "Rules:",
        "- Always start with 'validate' followed by 'clean'.",
        "- Include 'monthly_revenue' before 'trends', 'forecast', or 'risk'.",
        "- Only include nodes supported by the dataset column roles.",
        "- Always finish with 'charts' and 'report'.",
        "- Return JSON only, with no markdown prose.",
    ]
    if nl_prompt:
        lines.append(f"User analysis request: {nl_prompt}")
    if previous_error:
        lines.append(f"Your previous output failed validation with error: {previous_error}. Fix it.")
    lines.append("Dataset metadata (schema & aggregate counts only, no raw rows):")
    lines.append(json.dumps(metadata))
    return "\n".join(lines)


def _extract_json_object(raw_text: str) -> Dict[str, Any]:
    """Parse JSON from raw LLM output, stripping optional markdown code fences."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_match = re.search(r"\{[\s\S]*\}", cleaned)
        if brace_match:
            cleaned = brace_match.group(0)
    parsed = json.loads(cleaned)
    validated = WorkflowSpecPayload.model_validate(parsed)
    return {"nodes": validated.nodes, "edges": validated.edges}


def rule_based_plan(
    profile: Dict[str, Any],
    column_mapping: Optional[Dict[str, str]] = None,
    nl_prompt: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Deterministic, column-role-aware rule-based planner producing a valid workflow spec
    for sales, finance, customer, or arbitrary tabular datasets.
    """
    mapping = dict(column_mapping or profile.get("suggested_mapping", {}))
    cols = profile.get("columns", {})
    prompt_lower = (nl_prompt or "").lower()

    has_date = bool(mapping.get("date") or any(v.get("kind") == "datetime" for v in cols.values()))
    has_revenue = bool(mapping.get("revenue") or any(v.get("kind") == "numeric" for v in cols.values()))
    has_cost = bool(mapping.get("cost") or mapping.get("profit"))
    has_product = bool(mapping.get("product"))
    has_region = bool(mapping.get("region") or mapping.get("department"))
    cust_col = mapping.get("customer_id")
    cust_unique = int(cols.get(cust_col, {}).get("unique", 0)) if cust_col else 0
    has_customers = bool(cust_col and cust_unique >= 4)

    skip_forecast = any(
        phrase in prompt_lower
        for phrase in ("without forecast", "no forecast", "skip forecast", "descriptive only")
    )

    nodes: List[str] = ["validate", "clean"]
    if has_date and has_revenue:
        nodes.append("monthly_revenue")
    if has_revenue and has_cost:
        nodes.append("profit")
    if has_product and has_revenue:
        nodes.append("top_products")
    if has_region and has_revenue:
        nodes.append("regional")
    if "monthly_revenue" in nodes:
        nodes.append("trends")
        if not skip_forecast:
            nodes.append("forecast")
        nodes.append("risk")
    if has_customers and has_revenue:
        nodes.append("customer_segmentation")
    if has_customers and has_date:
        nodes.append("retention")

    nodes.extend(["charts", "report"])
    edges = [[a, b] for a, b in zip(nodes, nodes[1:])]
    return {"nodes": nodes, "edges": edges}


def plan_workflow(
    profile: Dict[str, Any],
    *,
    column_mapping: Optional[Dict[str, str]] = None,
    nl_prompt: Optional[str] = None,
    provider_override: Optional[str] = None,
    llm_callable: Optional[Callable[[str], str]] = None,
) -> PlanOutput:
    """
    Generate and validate a workflow specification using the configured LLM provider
    (with 1 retry on invalid JSON/spec) and automatic fallback to the rule-based planner.
    """
    metadata = extract_planner_metadata(profile, column_mapping=column_mapping)
    settings = get_settings()

    if llm_callable is not None:
        last_err: Optional[str] = None
        for attempt in range(2):
            prompt = build_planner_prompt(metadata, nl_prompt=nl_prompt, previous_error=last_err)
            try:
                raw = llm_callable(prompt)
                spec = _extract_json_object(raw)
                report = validate_spec(spec)
                if report.valid:
                    return PlanOutput(
                        spec=spec,
                        planner_used="llm:custom",
                        metadata_sent=metadata,
                    )
                last_err = "; ".join(report.errors)
            except Exception as exc:
                last_err = str(exc)

        fallback = rule_based_plan(profile, column_mapping=column_mapping, nl_prompt=nl_prompt)
        return PlanOutput(
            spec=fallback,
            planner_used="rule_based",
            planner_reason=f"LLM fallback after retry ({last_err})",
            metadata_sent=metadata,
        )

    provider: LLMProvider = get_llm_provider(provider_override)
    if isinstance(provider, RuleBasedProvider) or not provider.is_configured():
        reason = (
            "Configured provider is rule_based"
            if isinstance(provider, RuleBasedProvider)
            else f"Provider '{provider.provider_name}' missing API credentials; used rule-based planner"
        )
        fallback = rule_based_plan(profile, column_mapping=column_mapping, nl_prompt=nl_prompt)
        return PlanOutput(
            spec=fallback,
            planner_used="rule_based",
            planner_reason=reason,
            metadata_sent=metadata,
        )

    system_prompt = "You output strictly valid JSON workflow specs for a business analytics engine."
    last_err = None
    for _ in range(2):
        user_prompt = build_planner_prompt(metadata, nl_prompt=nl_prompt, previous_error=last_err)
        try:
            raw = provider.generate_text(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                timeout=settings.LLM_TIMEOUT_SECONDS,
            )
            spec = _extract_json_object(raw)
            report = validate_spec(spec)
            if report.valid:
                return PlanOutput(
                    spec=spec,
                    planner_used=f"llm:{provider.provider_name}",
                    metadata_sent=metadata,
                )
            last_err = "; ".join(report.errors)
        except Exception as exc:
            last_err = str(exc)

    fallback = rule_based_plan(profile, column_mapping=column_mapping, nl_prompt=nl_prompt)
    return PlanOutput(
        spec=fallback,
        planner_used="rule_based",
        planner_reason=f"Automatic fallback from '{provider.provider_name}' ({last_err})",
        metadata_sent=metadata,
    )
