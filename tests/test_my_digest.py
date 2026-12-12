"""Test riêng cho compute_digest (CP2)."""

import copy
import re

import yaml

from lab.bundle import compute_digest, load_bundle
from lab.config import BUNDLES_DIR

BASE = {"name": "x", "model": "logix-mini", "params": {"temperature": 0.2, "max_tokens": 256},
        "prompt": "Trả về JSON", "tools": [{"name": "lookup_order", "parameters": {"order_id": "string"}}]}


def test_nested_key_order_irrelevant():
    a = copy.deepcopy(BASE)
    b = {"tools": BASE["tools"], "prompt": BASE["prompt"],
         "params": {"max_tokens": 256, "temperature": 0.2}, "model": "logix-mini", "name": "x"}
    assert compute_digest(a) == compute_digest(b)


def test_ignores_non_pinned():
    other = {**BASE, "name": "khác", "commit_message": "m", "description": "d", "foo": [1, 2]}
    assert compute_digest(other) == compute_digest(BASE)


def test_each_pinned_field_changes_digest():
    base = compute_digest(BASE)
    variants = []
    for mutate in (
        lambda d: d.__setitem__("model", "logix-pro"),
        lambda d: d.__setitem__("prompt", d["prompt"] + "!"),
        lambda d: d["tools"][0].__setitem__("parameters", {"orderId": "string"}),
        lambda d: d["params"].__setitem__("max_tokens", 40),
    ):
        d = copy.deepcopy(BASE)
        mutate(d)
        variants.append(compute_digest(d))
    assert base not in variants
    assert len(set(variants)) == len(variants)


def test_missing_pinned_fields_ok():
    assert re.fullmatch(r"sha256:[0-9a-f]{16}", compute_digest({"model": "m", "prompt": "p"}))


def test_digest_of_v1_matches_load_bundle():
    path = BUNDLES_DIR / "v1.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert load_bundle(path).digest == compute_digest(data)
