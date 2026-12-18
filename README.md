# hitl-gate

Confidence-based human approval routing for AI agents. Safe actions run automatically, risky ones pause for a human, and every decision is logged.

Approving everything an agent does makes the agent pointless. Approving nothing makes it dangerous. The useful middle is a gate: each proposed action carries a risk level and the agent's own confidence, and the gate decides who gets the final say.

```bash
python hitl.py demo
```

```
read_inbox       risk=low         conf=0.98 -> AUTO (low risk, confidence 0.98 >= 0.70)
draft_reply      risk=low         conf=0.85 -> AUTO (low risk, confidence 0.85 >= 0.70)
send_reply       risk=medium      conf=0.92 -> AUTO (medium risk, confidence 0.92 >= 0.90)
send_refund      risk=high        conf=0.99 -> HUMAN (high risk always needs a human)
delete_account   risk=destructive conf=1.00 -> HUMAN (destructive risk always needs a human)
classify_ticket  risk=low         conf=0.55 -> HUMAN (low risk, confidence 0.55 < 0.70)

6 actions: 3 auto, 3 human, 3 pending
```

## The one rule that matters

Confidence is the agent's claim, not a fact, so it never overrides risk. A perfectly confident agent deleting an account still waits for a human. Confidence only decides within a risk level: a low-risk action the agent is unsure about pauses, a medium-risk action needs to clear a higher bar.

Defaults: low auto-runs at 0.70 confidence, medium at 0.90, high and destructive always pause. All configurable per deployment. Start stricter than feels necessary and loosen with evidence.

## Using it

```python
from gate import Action, Gate

gate = Gate()
decision = gate.propose(Action(
    name="send_refund",
    description="Refund 4,999 to customer",
    risk="high",
    confidence=0.99,
    payload={"amount": 4999},
))
if decision.route == "auto":
    run_it()
else:
    ask_a_human(gate.pending[decision.action_id])
    # later: gate.approve(action_id) or gate.reject(action_id)
```

Or from the command line with a JSON list of proposed actions:

```bash
python hitl.py run examples/actions.json --interactive
```

Interactive mode shows each paused action with its full payload and asks for approval in the terminal. An approval prompt without context is a rubber stamp, so the context is always shown.

## Why log everything

The decision log turns approval tuning into measurement. The approval rate tells you which way to move thresholds: if humans approve nearly everything they review, the gate is stricter than it needs to be and the agent is wasting human attention. If they reject often, the agent is overconfident and thresholds should rise. gate.stats() reports auto rate, pending count and approval rate; gate.export() gives the full log as JSON.

## Honest limits

The gate is only as good as the risk labels and confidence values fed into it. An agent that labels a refund "low risk" defeats it, so risk classification should come from your tool definitions, not the model's mood. Confidence from language models is poorly calibrated; treat it as a relative signal, not a probability. This is a routing layer, not a sandbox: pair it with real permission boundaries on the tools themselves.

## Files

- gate.py: Action, Gate, routing, approve/reject, stats, export
- hitl.py: demo and JSON runner with interactive approval
- examples/actions.json: sample proposed actions
- skills/hitl-gate: the agent skill

## Tests

```bash
python -m pytest test_gate.py -v
```

Nine tests, including the core guarantee that confidence never overrides high or destructive risk.
