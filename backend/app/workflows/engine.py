"""LangGraph workflow compiler and executor with conditional edges, checkpointing, and live node events."""

from contextlib import nullcontext
from pathlib import Path
import time
from typing import Any, Callable, Dict, List, Optional, TypedDict, cast

from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from backend.app.analytics.helpers import clear_run_dataframe, get_run_dataframe, resolve_col
from backend.app.core.config import get_settings
from backend.app.workflows.registry import APPROVED_REGISTRY
from backend.app.workflows.validator import assert_valid_spec


class AnalyticsState(TypedDict, total=False):
    """Shared JSON-serializable LangGraph workflow state."""

    run_id: str
    dataset_path: str
    cleaned_path: str
    file_format: str
    column_mapping: Dict[str, str]
    filters: Dict[str, Any]
    horizon: int
    charts_dir: str
    results: Dict[str, Any]
    log: List[str]
    warnings: List[str]
    aborted: bool
    error: Optional[str]


NodeEventCallback = Callable[[str, str, Optional[int], str, Dict[str, Any]], None]
CancelCheck = Callable[[], bool]


class RunCancelledError(RuntimeError):
    """Raised when a user cancels an active workflow run."""


def route_after_clean(state: AnalyticsState) -> str:
    """
    Conditional edge after `clean`: continue only if cleaned DataFrame has rows
    and (when downstream time-series nodes are planned) usable required columns.
    """
    try:
        df = get_run_dataframe(dict(state))
    except Exception:
        return "stop"
    if df.empty:
        return "stop"

    mapping = state.get("column_mapping") or {}
    rev_col = resolve_col(df, "revenue", mapping)
    if rev_col is not None and rev_col in df.columns and not df[rev_col].notna().any():
        return "stop"
    return "continue"


def _wrap_node(
    node_name: str,
    fn: Callable[[Dict[str, Any]], Dict[str, Any]],
    on_event: Optional[NodeEventCallback],
    cancel_check: Optional[CancelCheck],
) -> Callable[[AnalyticsState], Dict[str, Any]]:
    def _runner(state: AnalyticsState) -> Dict[str, Any]:
        if cancel_check and cancel_check():
            if on_event:
                on_event(node_name, "skipped", 0, f"{node_name}: skipped due to cancellation", {})
            raise RunCancelledError(f"Run cancelled before node '{node_name}'.")

        if on_event:
            on_event(node_name, "running", None, f"Starting {node_name}...", {})
        t0 = time.perf_counter()
        try:
            updates = fn(dict(state))
            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            logs = updates.get("log", [])
            msg = str(logs[-1]) if logs else f"{node_name}: completed"
            if on_event:
                on_event(node_name, "completed", elapsed_ms, msg, {})
            return updates
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            if on_event:
                on_event(node_name, "failed", elapsed_ms, f"{node_name}: {exc}", {"error": str(exc)})
            raise

    return _runner


def build_langgraph(
    spec: Dict[str, Any],
    *,
    checkpointer: Any = None,
    on_event: Optional[NodeEventCallback] = None,
    cancel_check: Optional[CancelCheck] = None,
    require_revenue_after_clean: bool = False,
) -> Any:
    """Compile a validated workflow specification into an executable LangGraph StateGraph."""
    order = assert_valid_spec(spec)
    graph = StateGraph(AnalyticsState)

    for node_name in order:
        fn = APPROVED_REGISTRY[node_name]
        graph.add_node(node_name, cast(Any, _wrap_node(node_name, fn, on_event, cancel_check)))

    graph.add_edge(START, order[0])

    # Wire edges in validated topological order, preserving conditional guard after `clean`
    edges = spec.get("edges") or []
    adjacency: Dict[str, List[str]] = {n: [] for n in order}
    for src, dst in edges:
        if src in adjacency:
            adjacency[src].append(dst)

    # When an explicit DAG has no declared edges between consecutive nodes, chain by order
    has_edges = len(edges) > 0
    for idx, node_name in enumerate(order):
        targets = adjacency[node_name] if has_edges else ([order[idx + 1]] if idx + 1 < len(order) else [])
        if node_name == "clean" and targets:
            next_target = targets[0]
            if require_revenue_after_clean:
                graph.add_conditional_edges(
                    "clean",
                    route_after_clean,
                    {"continue": next_target, "stop": END},
                )
            else:
                def _non_empty_route(s: AnalyticsState) -> str:
                    try:
                        return "continue" if not get_run_dataframe(dict(s)).empty else "stop"
                    except Exception:
                        return "stop"

                graph.add_conditional_edges(
                    "clean",
                    _non_empty_route,
                    {"continue": next_target, "stop": END},
                )
            for extra_target in targets[1:]:
                graph.add_edge("clean", extra_target)
        elif targets:
            for t in targets:
                graph.add_edge(node_name, t)
        else:
            graph.add_edge(node_name, END)

    # Ensure terminal nodes without outgoing edges reach END
    nodes_with_out = {src for src, _ in edges} if has_edges else set(order[:-1])
    for n in order:
        if n not in nodes_with_out and n != "clean":
            graph.add_edge(n, END)

    return graph.compile(checkpointer=checkpointer)


def execute_workflow(
    spec: Dict[str, Any],
    *,
    run_id: str,
    dataset_path: str,
    file_format: str,
    column_mapping: Optional[Dict[str, str]] = None,
    filters: Optional[Dict[str, Any]] = None,
    horizon: int = 6,
    thread_id: Optional[str] = None,
    checkpoint_db_path: Optional[str] = None,
    charts_dir: Optional[str] = None,
    on_event: Optional[NodeEventCallback] = None,
    cancel_check: Optional[CancelCheck] = None,
) -> Dict[str, Any]:
    """
    Execute a validated workflow specification via LangGraph with checkpointing and return final state.
    """
    settings = get_settings()
    resolved_charts_dir = charts_dir or settings.CHARTS_DIR
    resolved_cp_db = checkpoint_db_path or settings.LANGGRAPH_CHECKPOINT_DB
    cleaned_path = str(Path(resolved_charts_dir) / run_id / "cleaned.csv")
    Path(cleaned_path).parent.mkdir(parents=True, exist_ok=True)

    require_rev = any(
        n in (spec.get("nodes") or [])
        for n in ("monthly_revenue", "profit", "forecast", "trends", "risk")
    )

    initial_state: AnalyticsState = {
        "run_id": run_id,
        "dataset_path": dataset_path,
        "cleaned_path": cleaned_path,
        "file_format": file_format,
        "column_mapping": column_mapping or {},
        "filters": filters or {},
        "horizon": horizon,
        "charts_dir": resolved_charts_dir,
        "results": {},
        "log": [],
        "warnings": [],
        "aborted": False,
        "error": None,
    }

    use_memory = resolved_cp_db == ":memory:"
    if not use_memory:
        Path(resolved_cp_db).parent.mkdir(parents=True, exist_ok=True)

    saver_ctx = nullcontext(MemorySaver()) if use_memory else SqliteSaver.from_conn_string(resolved_cp_db)
    cfg = {"configurable": {"thread_id": thread_id or run_id}}

    try:
        with saver_ctx as saver:
            compiled = build_langgraph(
                spec,
                checkpointer=saver,
                on_event=on_event,
                cancel_check=cancel_check,
                require_revenue_after_clean=require_rev,
            )
            final_state = compiled.invoke(initial_state, config=cfg)
            snapshot = compiled.get_state(cfg)
            mermaid = compiled.get_graph().draw_mermaid()
            results = dict(final_state.get("results", {}))
            results["execution_log"] = list(final_state.get("log", []))
            results["warnings"] = list(final_state.get("warnings", []))
            results["mermaid"] = mermaid
            results["checkpoint_thread_id"] = thread_id or run_id
            results["checkpoint_next"] = list(snapshot.next) if snapshot else []
            return {
                "status": "completed",
                "results": results,
                "log": results["execution_log"],
                "warnings": results["warnings"],
            }
    finally:
        clear_run_dataframe(run_id)
