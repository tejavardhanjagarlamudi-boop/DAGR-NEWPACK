"""Tests for strict workflow specification validation."""

from backend.app.workflows.validator import MAX_NODES, validate_spec


def test_validator_rejects_unapproved_node():
    report = validate_spec({
        "nodes": ["validate", "clean", "exec_shell"],
        "edges": [["validate", "clean"], ["clean", "exec_shell"]],
    })
    assert not report.valid
    assert any("Unapproved nodes rejected" in e for e in report.errors)


def test_validator_rejects_bad_edge_and_self_loop():
    rep_missing = validate_spec({
        "nodes": ["validate", "clean"],
        "edges": [["validate", "missing_node"]],
    })
    assert not rep_missing.valid
    assert any("missing node" in e for e in rep_missing.errors)

    rep_self = validate_spec({
        "nodes": ["validate", "clean"],
        "edges": [["validate", "validate"]],
    })
    assert not rep_self.valid
    assert any("Self-loop" in e for e in rep_self.errors)


def test_validator_rejects_cycles():
    report = validate_spec({
        "nodes": ["validate", "clean", "monthly_revenue", "forecast"],
        "edges": [
            ["validate", "clean"],
            ["clean", "monthly_revenue"],
            ["monthly_revenue", "forecast"],
            ["forecast", "clean"],
        ],
    })
    assert not report.valid
    assert any("cycle" in e.lower() for e in report.errors)


def test_validator_enforces_dependencies_and_max_nodes():
    rep_dep = validate_spec({
        "nodes": ["validate", "clean", "forecast", "report"],
        "edges": [["validate", "clean"], ["clean", "forecast"], ["forecast", "report"]],
    })
    assert not rep_dep.valid
    assert any("monthly_revenue" in e for e in rep_dep.errors)

    too_many = ["validate", "clean"] + [f"extra_{i}" for i in range(MAX_NODES)]
    rep_max = validate_spec({"nodes": too_many, "edges": []})
    assert not rep_max.valid
    assert any("maximum limit" in e for e in rep_max.errors)
