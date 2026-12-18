---
name: hitl-gate
description: Route agent actions through a confidence and risk gate so safe actions run automatically and risky ones pause for human approval. Use when an agent can send, spend, delete or publish, and a human should approve some of it without approving all of it.
---

# Human approval gate

Approving everything makes the agent pointless. Approving
nothing makes it dangerous. The gate splits by risk and the
agent's own confidence.

## Rules

- Classify every action's risk honestly: low (read, draft),
  medium (send, publish), high (spend, refund), destructive
  (delete, revoke). When unsure, classify one level up.
- Confidence is the agent's claim, not a fact. It never
  overrides high or destructive risk. A confident agent
  deleting production data is still a human decision.
- Show the human the full context: description, payload,
  amount, recipient. An approval prompt without context is a
  rubber stamp.
- Log every decision. Watch the approval rate: near 100%
  approved means thresholds can loosen; frequent rejections
  mean the agent is overconfident and thresholds should rise.
- A rejection is information. Feed the reason back to the
  agent instead of silently dropping the action.

## Defaults

Low risk auto-runs at 0.70 confidence, medium at 0.90, high
and destructive always pause. Tune per deployment, and start
stricter than feels necessary.
