"""The gate: decide, per action, whether a human must approve.

An agent proposes actions. Each action carries a risk level and
the agent's own confidence. The gate routes:

- low risk and confident enough: run automatically
- anything else: pause for a human, with full context
- destructive actions: always a human, whatever the confidence

Confidence is the agent's claim, not a fact, so it never
overrides risk. A confident agent deleting production data is
still a human decision. Thresholds are configurable per risk
level, and every decision is recorded so the approval rate and
the override rate are measurable, not vibes.
"""

import time
import uuid
from dataclasses import dataclass, field, asdict

RISK_LEVELS = ("low", "medium", "high", "destructive")

DEFAULT_THRESHOLDS = {
    "low": 0.70,        # auto-run at 70% confidence or above
    "medium": 0.90,     # auto-run only when very confident
    "high": None,       # never auto-run
    "destructive": None,
}


@dataclass
class Action:
    name: str
    description: str
    risk: str = "low"
    confidence: float = 0.5
    payload: dict = field(default_factory=dict)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    proposed_at: float = field(default_factory=time.time)

    def __post_init__(self):
        if self.risk not in RISK_LEVELS:
            raise ValueError("risk must be one of %s" % (RISK_LEVELS,))
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")


@dataclass
class Decision:
    action_id: str
    route: str            # "auto" or "human"
    reason: str
    decided_at: float = field(default_factory=time.time)
    human_verdict: str = ""   # "approved", "rejected", or ""
    decided_by: str = ""


class Gate:
    def __init__(self, thresholds=None):
        self.thresholds = dict(DEFAULT_THRESHOLDS)
        if thresholds:
            for risk, value in thresholds.items():
                if risk not in RISK_LEVELS:
                    raise ValueError("unknown risk level %r" % risk)
                self.thresholds[risk] = value
        self.pending = {}      # action_id -> Action
        self.decisions = []    # every Decision, in order

    def propose(self, action):
        """Route an action. Returns the Decision.

        Auto decisions are final. Human decisions park the action
        in pending until approve() or reject() is called.
        """
        threshold = self.thresholds[action.risk]
        if threshold is None:
            decision = Decision(
                action.id, "human",
                "%s risk always needs a human" % action.risk)
        elif action.confidence >= threshold:
            decision = Decision(
                action.id, "auto",
                "%s risk, confidence %.2f >= %.2f"
                % (action.risk, action.confidence, threshold))
        else:
            decision = Decision(
                action.id, "human",
                "%s risk, confidence %.2f < %.2f"
                % (action.risk, action.confidence, threshold))
        self.decisions.append(decision)
        if decision.route == "human":
            self.pending[action.id] = action
        return decision

    def _resolve(self, action_id, verdict, decided_by):
        if action_id not in self.pending:
            raise KeyError("no pending action %r" % action_id)
        action = self.pending.pop(action_id)
        for decision in reversed(self.decisions):
            if decision.action_id == action_id:
                decision.human_verdict = verdict
                decision.decided_by = decided_by
                break
        return action

    def approve(self, action_id, decided_by="human"):
        return self._resolve(action_id, "approved", decided_by)

    def reject(self, action_id, decided_by="human"):
        return self._resolve(action_id, "rejected", decided_by)

    def stats(self):
        total = len(self.decisions)
        auto = sum(1 for d in self.decisions if d.route == "auto")
        human = total - auto
        approved = sum(1 for d in self.decisions
                       if d.human_verdict == "approved")
        rejected = sum(1 for d in self.decisions
                       if d.human_verdict == "rejected")
        return {
            "total": total,
            "auto": auto,
            "human": human,
            "pending": len(self.pending),
            "approved": approved,
            "rejected": rejected,
            "auto_rate": round(auto / total, 3) if total else 0.0,
            # Of the actions a human reviewed, how often they
            # agreed. A very high approval rate means thresholds
            # can loosen; a low one means the agent is overconfident.
            "approval_rate": (round(approved / (approved + rejected), 3)
                              if approved + rejected else None),
        }

    def export(self):
        return {
            "thresholds": self.thresholds,
            "decisions": [asdict(d) for d in self.decisions],
            "pending": [asdict(a) for a in self.pending.values()],
            "stats": self.stats(),
        }
