"""Test riêng cho decide_and_record (CP4)."""

import json

import pytest

from lab.release import AUDIT_FIELDS, decide_and_record

OVERRIDE = {"name": "emergency-promotion-v1", "reason": "sales", "ticket": "INC-1"}


class FakeRegistry:
    def __init__(self):
        self.labels = {"production": 1}
        self.versions = {1: {"version": 1, "digest": "sha256:aaaa"}}

    def register(self, bundle):
        for e in self.versions.values():
            if e["digest"] == bundle.digest:
                return e
        v = max(self.versions) + 1
        self.versions[v] = {"version": v, "digest": bundle.digest}
        return self.versions[v]

    def set_label(self, version, label="production", reason=""):
        self.labels[label] = version
        return self.versions[version]

    def by_label(self, label="production"):
        return self.versions[self.labels[label]]


class FakeBundle:
    digest = "sha256:bbbb"
    data = {}
    path = None


def _run(tmp_path, policy, decision, override=None):
    reg = FakeRegistry()
    rec = decide_and_record(release_id="rel-test", gate_result={"decision": decision}, candidate=FakeBundle(),
                            baseline_entry=reg.by_label(), registry=reg, audit_path=tmp_path / "audit.jsonl",
                            policy=policy, dataset_version="ds-x", evidence={}, actor="tester", override=override)
    return reg, rec


def test_inconclusive_pauses(tmp_path, policy):
    reg, rec = _run(tmp_path, policy, "INCONCLUSIVE")
    assert rec["action"] == "paused" and reg.labels["production"] == 1
    assert (tmp_path / "audit.jsonl").read_text(encoding="utf-8").count("\n") == 1


def test_valid_override_promotes(tmp_path, policy):
    reg, rec = _run(tmp_path, policy, "FAIL", override=dict(OVERRIDE))
    assert rec["action"] == "override-promoted" and reg.labels["production"] == 2
    assert rec["override"] == OVERRIDE


@pytest.mark.parametrize("bad", [
    {**OVERRIDE, "name": "yolo"},
    {**OVERRIDE, "reason": "   "},
    {**OVERRIDE, "ticket": None},
    {"name": "emergency-promotion-v1", "reason": "x"},
    "emergency-promotion-v1",
    ["emergency-promotion-v1", "x", "INC-1"],
])
def test_invalid_override_raises_without_side_effects(tmp_path, policy, bad):
    reg = FakeRegistry()
    with pytest.raises(ValueError):
        decide_and_record(release_id="rel-test", gate_result={"decision": "FAIL"}, candidate=FakeBundle(),
                          baseline_entry=reg.by_label(), registry=reg, audit_path=tmp_path / "audit.jsonl",
                          policy=policy, dataset_version="ds-x", evidence={}, actor="tester", override=bad)
    # Luật 1: luôn register candidate (kể cả khi override sai) — nhưng không audit, không dời nhãn.
    assert 2 in reg.versions and reg.versions[2]["digest"] == FakeBundle.digest
    assert not (tmp_path / "audit.jsonl").exists()
    assert reg.labels["production"] == 1


def test_pass_with_override_is_promoted(tmp_path, policy):
    reg, rec = _run(tmp_path, policy, "PASS", override=dict(OVERRIDE))
    assert rec["action"] == "promoted" and reg.labels["production"] == 2


def test_record_has_all_fields(tmp_path, policy):
    reg, rec = _run(tmp_path, policy, "FAIL")
    assert set(rec) == set(AUDIT_FIELDS)
    assert rec["stage"] == "production" and rec["release_id"] == "rel-test"
    assert rec["decision"] == "FAIL" and rec["override"] is None
    assert rec["candidate_version"] == 2 and rec["baseline_version"] == 1
    assert rec["production_version_after"] == reg.labels["production"] == 1
    last = (tmp_path / "audit.jsonl").read_text(encoding="utf-8").splitlines()[-1]
    assert json.loads(last) == rec
