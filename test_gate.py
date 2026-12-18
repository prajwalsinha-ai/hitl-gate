"""Tests for hitl-gate."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest

from gate import Action, Gate
from hitl import run_actions, DEMO_ACTIONS


def test_low_risk_confident_auto_runs():
    gate = Gate()
    decision = gate.propose(Action("read", "read inbox",
                                   risk="low", confidence=0.95))
    assert decision.route == "auto"
    assert not gate.pending


def test_low_confidence_pauses():
    gate = Gate()
    decision = gate.propose(Action("label", "label ticket",
                                   risk="low", confidence=0.4))
    assert decision.route == "human"
    assert len(gate.pending) == 1


def test_confidence_never_overrides_risk():
    gate = Gate()
    for risk in ("high", "destructive"):
        decision = gate.propose(Action("x", "x", risk=risk,
                                       confidence=1.0))
        assert decision.route == "human"


def test_medium_threshold():
    gate = Gate()
    assert gate.propose(Action("a", "a", risk="medium",
                               confidence=0.89)).route == "human"
    assert gate.propose(Action("b", "b", risk="medium",
                               confidence=0.90)).route == "auto"


def test_approve_and_reject():
    gate = Gate()
    a = Action("refund", "refund", risk="high", confidence=0.99)
    gate.propose(a)
    assert gate.approve(a.id, decided_by="prajwal").name == "refund"
    assert not gate.pending
    b = Action("delete", "delete", risk="destructive", confidence=1.0)
    gate.propose(b)
    gate.reject(b.id)
    stats = gate.stats()
    assert stats["approved"] == 1 and stats["rejected"] == 1
    assert stats["approval_rate"] == 0.5


def test_resolving_unknown_action_fails():
    gate = Gate()
    with pytest.raises(KeyError):
        gate.approve("nope")


def test_custom_thresholds():
    gate = Gate(thresholds={"low": 0.5, "high": 0.99})
    assert gate.propose(Action("a", "a", risk="low",
                               confidence=0.6)).route == "auto"
    assert gate.propose(Action("b", "b", risk="high",
                               confidence=0.995)).route == "auto"
    with pytest.raises(ValueError):
        Gate(thresholds={"extreme": 0.5})


def test_invalid_action_rejected():
    with pytest.raises(ValueError):
        Action("x", "x", risk="extreme")
    with pytest.raises(ValueError):
        Action("x", "x", confidence=1.5)


def test_demo_routing():
    gate = run_actions(DEMO_ACTIONS)
    stats = gate.stats()
    assert stats["total"] == 6
    assert stats["auto"] == 3 and stats["human"] == 3
    export = gate.export()
    assert len(export["decisions"]) == 6
    assert len(export["pending"]) == 3
