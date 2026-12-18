"""hitl-gate: confidence-based human approval routing for agents.

  python hitl.py demo
  python hitl.py run actions.json --interactive
  python hitl.py run actions.json --auto-approve-low

actions.json is a list of proposed actions:
  [{"name": "send_email", "description": "Reply to customer",
    "risk": "medium", "confidence": 0.92, "payload": {...}}]

The gate routes each one: auto-run, or pause for a human. In
interactive mode you approve or reject each paused action in the
terminal, with its full context shown. The decision log and
stats print at the end either way.
"""

import argparse
import json
import sys

from gate import Action, Gate

DEMO_ACTIONS = [
    {"name": "read_inbox", "description": "Read unread emails",
     "risk": "low", "confidence": 0.98},
    {"name": "draft_reply", "description": "Draft a reply, do not send",
     "risk": "low", "confidence": 0.85},
    {"name": "send_reply", "description": "Send reply to customer",
     "risk": "medium", "confidence": 0.92},
    {"name": "send_refund", "description": "Refund 4,999 to customer",
     "risk": "high", "confidence": 0.99},
    {"name": "delete_account", "description": "Delete user account",
     "risk": "destructive", "confidence": 1.0},
    {"name": "classify_ticket", "description": "Label ticket category",
     "risk": "low", "confidence": 0.55},
]


def run_actions(actions, interactive=False, input_fn=input):
    gate = Gate()
    for raw in actions:
        action = Action(**raw)
        decision = gate.propose(action)
        print("%-16s risk=%-11s conf=%.2f -> %s (%s)"
              % (action.name, action.risk, action.confidence,
                 decision.route.upper(), decision.reason))
        if decision.route == "human" and interactive:
            print("  %s" % action.description)
            if action.payload:
                print("  payload: %s" % json.dumps(action.payload))
            answer = input_fn("  approve? [y/N] ").strip().lower()
            if answer == "y":
                gate.approve(action.id)
                print("  approved")
            else:
                gate.reject(action.id)
                print("  rejected")
    stats = gate.stats()
    print("\n%d actions: %d auto, %d human, %d pending"
          % (stats["total"], stats["auto"], stats["human"],
             stats["pending"]))
    if stats["approval_rate"] is not None:
        print("human approval rate: %.0f%%"
              % (stats["approval_rate"] * 100))
    return gate


def main():
    parser = argparse.ArgumentParser(prog="hitl-gate")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo")
    p = sub.add_parser("run")
    p.add_argument("actions_file")
    p.add_argument("--interactive", action="store_true",
                   help="approve or reject paused actions in terminal")
    p.add_argument("--json", action="store_true",
                   help="print the full decision log as JSON")
    args = parser.parse_args()
    if args.command == "demo":
        run_actions(DEMO_ACTIONS)
        return 0
    with open(args.actions_file, encoding="utf-8") as f:
        actions = json.load(f)
    gate = run_actions(actions, interactive=args.interactive)
    if args.json:
        print(json.dumps(gate.export(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
