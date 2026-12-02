"""Strict workflow specification validator enforcing approved registry, DAG acyclicity, and dependencies."""

from dataclasses import dataclass, field
from typing import Any, Dict, List

import networkx as nx

from backend.app.workflows.registry import APPROVED_REGISTRY, NODE_DEPENDENCIES

MAX_NODES = 20


@dataclass
class ValidationReport:
    """Result of validating a workflow specification."""

    valid: bool
    errors: List[str] = field(default_factory=list)
    execution_order: List[str] = field(default_factory=list)


def validate_spec(spec: Dict[str, Any]) -> ValidationReport:
    """
    Validate a workflow JSON specification strictly before LangGraph compilation.

    Rejects:
    - missing/empty `nodes` or exceeding MAX_NODES
    - duplicate node names
    - unapproved node names outside APPROVED_REGISTRY
    - malformed edges, self-loops, or edges referencing missing nodes
    - cyclic graphs
    - missing prerequisite nodes or reversed dependency order
    """
    errors: List[str] = []
    if not isinstance(spec, dict):
        return ValidationReport(valid=False, errors=["Workflow specification must be a JSON object."])

    nodes = spec.get("nodes")
    edges = spec.get("edges")

    if not isinstance(nodes, list) or len(nodes) == 0:
        return ValidationReport(valid=False, errors=["Workflow must contain a non-empty 'nodes' list."])

    if len(nodes) > MAX_NODES:
        errors.append(f"Workflow has {len(nodes)} nodes, exceeding maximum limit of {MAX_NODES}.")

    if not all(isinstance(n, str) and n.strip() for n in nodes):
        errors.append("Every node name must be a non-empty string.")
        return ValidationReport(valid=False, errors=errors)

    if len(set(nodes)) != len(nodes):
        errors.append("Workflow contains duplicate node IDs.")

    unapproved = [n for n in nodes if n not in APPROVED_REGISTRY]
    if unapproved:
        errors.append(f"Unapproved nodes rejected: {unapproved}")

    if edges is None:
        edges = []
    if not isinstance(edges, list):
        errors.append("'edges' must be a list of [source, target] pairs.")
        return ValidationReport(valid=False, errors=errors)

    node_set = set(nodes)
    clean_edges: List[tuple[str, str]] = []
    for edge in edges:
        if not isinstance(edge, (list, tuple)) or len(edge) != 2:
            errors.append(f"Malformed edge '{edge}'; expected [source, target].")
            continue
        src, dst = edge[0], edge[1]
        if src not in node_set or dst not in node_set:
            errors.append(f"Bad edge {src}->{dst}: references missing node.")
            continue
        if src == dst:
            errors.append(f"Self-loop edge rejected: {src}->{dst}.")
            continue
        clean_edges.append((src, dst))

    if errors:
        return ValidationReport(valid=False, errors=errors)

    graph: nx.DiGraph = nx.DiGraph()
    for n in nodes:
        graph.add_node(n)
    for src, dst in clean_edges:
        graph.add_edge(src, dst)

    if not nx.is_directed_acyclic_graph(graph):
        errors.append("Workflow graph contains a cycle; cycles are prohibited.")
        return ValidationReport(valid=False, errors=errors)

    # Topological order preserving declared node order for tie-breaks
    topo_order = list(nx.lexicographical_topological_sort(graph, key=lambda n: nodes.index(n)))

    # Semantic prerequisite & order checks
    if "validate" not in node_set:
        errors.append("Workflow must include the 'validate' node.")
    if "clean" not in node_set:
        errors.append("Workflow must include the 'clean' node.")

    pos = {n: idx for idx, n in enumerate(topo_order)}
    for n in topo_order:
        for dep in NODE_DEPENDENCIES.get(n, []):
            if dep not in node_set:
                errors.append(f"Node '{n}' requires prerequisite node '{dep}'.")
            elif pos[dep] > pos[n]:
                errors.append(f"Node '{dep}' must execute before '{n}'.")

    return ValidationReport(
        valid=len(errors) == 0,
        errors=errors,
        execution_order=topo_order if len(errors) == 0 else [],
    )


def assert_valid_spec(spec: Dict[str, Any]) -> List[str]:
    """Validate workflow spec and raise ValueError on failure; return execution order on success."""
    report = validate_spec(spec)
    if not report.valid:
        raise ValueError("; ".join(report.errors))
    return report.execution_order
