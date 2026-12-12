"""Test riêng cho eval gate (CP3): các trường hợp biên."""

import pytest

from lab.gate import QUALITY_CHECKS, decide


def _by_name(g):
    return {c["name"]: c for c in g["checks"]}


def test_inconclusive_missing_key(policy, metrics):
    cand = metrics()
    del cand["cost_per_item_usd"]
    g = decide(metrics(), cand, policy)
    assert g["decision"] == "INCONCLUSIVE"
    assert any("cost_per_item_usd" in r for r in g["reasons"])
    assert g["checks"] == []


def test_inconclusive_none_value(policy, metrics):
    g = decide(metrics(), metrics(score=None), policy)
    assert g["decision"] == "INCONCLUSIVE"
    assert any("score" in r for r in g["reasons"])


def test_inconclusive_baseline_low_coverage(policy, metrics):
    g = decide(metrics(judge_coverage=0.5), metrics(), policy)
    assert g["decision"] == "INCONCLUSIVE"
    assert any("baseline" in r and "judge_coverage" in r for r in g["reasons"])


@pytest.mark.parametrize("field", ["p95_latency_ms", "cost_per_item_usd"])
def test_inconclusive_baseline_zero_denominator(policy, metrics, field):
    g = decide(metrics(**{field: 0}), metrics(), policy)
    assert g["decision"] == "INCONCLUSIVE"


def test_inconclusive_beats_fail(policy, metrics):
    g = decide(metrics(), metrics(n=5, tool_error_rate=0.5), policy)
    assert g["decision"] == "INCONCLUSIVE"


def test_boundaries_pass(policy, metrics):
    cand = metrics(n=15, judge_coverage=0.9, json_valid_rate=0.95, tool_error_rate=0.05, score=0.78,
                   p95_latency_ms=1300.0, cost_per_item_usd=0.0002)
    g = decide(metrics(), cand, policy)
    assert g["decision"] == "PASS", g["reasons"]
    assert g["reasons"] == []


def test_small_drop_above_threshold_fails(policy, metrics):
    g = decide(metrics(score=0.95), metrics(score=0.92), policy)
    assert g["decision"] == "FAIL"
    c = _by_name(g)["score_drop"]
    assert c["ok"] is False and c["value"] == pytest.approx(0.03)


def test_all_five_checks_computed_on_multi_fail(policy, metrics):
    g = decide(metrics(), metrics(json_valid_rate=0.5, p95_latency_ms=5000.0, cost_per_item_usd=1.0), policy)
    assert g["decision"] == "FAIL"
    assert [c["name"] for c in g["checks"]] == list(QUALITY_CHECKS)
    assert len(g["reasons"]) == 3


def test_policy_version_present(policy, metrics):
    for cand in (metrics(), metrics(tool_error_rate=1.0), metrics(n=1)):
        assert decide(metrics(), cand, policy)["policy_version"] == "gate-v1"
