# Recorded runs: Claude used as an assistant

These files hold answers from Claude used the way an employee would use it: a Claude session, the Clearance system prompt and the policies, no API, no harness. They answer a product question: what does a team get today if it simply asks Claude, before building anything?

## How they were produced (2026-12-01)

- One Claude session per model and architecture: Claude Haiku 5.5 and Claude Opus 5.5, each with A (no documents) and B (all policies). Sessions ran as Claude Code sub-agents.
- Each session received [INSTRUCTIONS.md](INSTRUCTIONS.md), the exact system prompt the engine uses, the 30 dev requests without their labels, and for B the exact document block the engine sends.
- The 30 requests went through one session in sequence, not 30 separate calls. Answers may influence each other; the API run will not have that.
- Answers were stored as given and scored by the same code as every other run (`python -m evals.run ... --models claude-small-assistant claude-large-assistant`).

## What these runs are not

- Not API calls: no temperature control, no seed, tokens, latency and cost were not measured.
- Not the reference for model choice. The controlled API run (with `ANTHROPIC_API_KEY`) and the local open-weight runs are.
- Holdout cases were not used.

File format: one JSON object per line, `{"arch", "case_id", "request", "text"}`, where `text` is the answer as returned.
