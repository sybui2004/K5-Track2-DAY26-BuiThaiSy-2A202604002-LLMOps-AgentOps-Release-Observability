"""Test riêng cho PSI (B2)."""

import math

import pytest

from lab.drift import CATEGORIES, psi

UNIFORM = {k: 1 / len(CATEGORIES) for k in CATEGORIES}


def test_psi_identical_is_zero():
    assert psi(UNIFORM, UNIFORM) == 0


def test_psi_known_value():
    expected = 0.1 * math.log(1.2) + (-0.1) * math.log(0.8)
    assert psi({"a": 0.5, "b": 0.5}, {"a": 0.6, "b": 0.4}) == pytest.approx(expected)


def test_psi_nonnegative_and_symmetric():
    e, a = {"a": 0.7, "b": 0.3}, {"a": 0.4, "b": 0.6}
    assert psi(e, a) > 0
    assert psi(e, a) == pytest.approx(psi(a, e))


def test_psi_handles_missing_keys():
    v = psi({"a": 1.0}, {"a": 0.5, "b": 0.5})
    assert v > 0.2 and math.isfinite(v)
