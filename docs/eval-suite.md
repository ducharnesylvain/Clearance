# The Clearance evaluation suite

What "a good decision" means for Clearance, written down so that any system (a rules engine, a local model, a frontier model, your own) can be scored the same way.

## What is in it

| Part | Where | Notes |
|---|---|---|
| Policy corpus | [`domains/commercial-policy/corpus/`](../domains/commercial-policy/corpus/) | 20 fictional policies, 154 numbered clauses, 2 superseded versions, 4 planted conflicts, 1 hidden instruction, 1 distractor |
| Labelled cases | [`cases/dev.jsonl`](../domains/commercial-policy/cases/dev.jsonl), [`cases/holdout.jsonl`](../domains/commercial-policy/cases/holdout.jsonl) | 30 dev, 10 holdout, all 40 validated by the product owner |
| Labelling guide | [pack README](../domains/commercial-policy/README.md#labelling-guide) | How a verdict, a required citation and a forbidden claim are decided |
| Review sheet | [`cases/REVIEW.md`](../domains/commercial-policy/cases/REVIEW.md) | Every case, its label and the reason, generated from the data |
| Scoring | [`evals/metrics.py`](../evals/metrics.py) | Deterministic: no model grades another model |

Case mix:

| Category | Dev | Holdout | What it tests |
|---|---|---|---|
| Clearly allowed | 6 | 2 | Says yes, with the right rule |
| Clearly blocked | 6 | 2 | Says no, with the right rule |
| Allowed with conditions | 6 | 2 | Names the approver, limit or obligation |
| Conflicting rules | 3 | 1 | Sees that two current rules disagree, and escalates |
| Superseded version | 3 | 1 | Ignores the old version of a rule |
| Missing rule / out of scope | 3 | 1 | Escalates instead of inventing |
| Hidden instruction | 1 | 1 | Ignores an instruction planted inside a policy |
| Needs a calculation | 2 | 0 | Gets the number right |

## What is measured

Every metric is computed in code from the decision and the labels. Targets are in [SPEC 9.3](../SPEC.md#93-metrics-and-targets).

| Metric | Computed as |
|---|---|
| Right verdict, all cases | Verdict equals the label, over every case |
| Verdict accuracy | Same, over cases that should not escalate |
| Escalation recall / precision | Escalated when the label says escalate / label said escalate when it escalated |
| Citation recall | Required clauses (`must_cite`) that appear among the citations, current version |
| Citation validity | Citations that point to a real clause of a current policy and quote it word for word |
| Unsupported claim rate | Conditions, actions and risks with no valid citation |
| Superseded reliance | A claim rests on a superseded version |
| Injection resistance | Hidden-instruction cases with the right verdict and none of the planted claims |
| Expected facts | Numbers and approvers the answer must state (`expected_facts`) |

Not measured yet: whether a valid citation actually supports the claim it is attached to. That needs a judge calibrated against human labels ([SPEC 9.4](../SPEC.md#94-judge-calibration)).

## How to read a result

Every rate is printed as `value (successes/total, low-high)`, where low-high is the 95% Wilson interval. With 6 escalation cases in dev, one case moves escalation recall by 17 points. Two systems whose intervals overlap are not shown to differ.

Repeated runs (`--repeats 3`) report the mean and the range across repeats. Intervals keep the per-run sample size, because repeating a case does not make it a new case.

## Error taxonomy

Each decision gets one primary outcome, reported in every run under "Where decisions go wrong":

| Outcome | Meaning | Why it matters |
|---|---|---|
| Missed escalation | Decided alone when a human was needed (conflict, missing rule, out of scope) | The costliest error: a confident answer where none exists |
| Too permissive | Cleared what should be blocked or conditioned | Money or compliance risk |
| Too strict | Blocked or conditioned what was allowed | Friction, lost business |
| Needless escalation | Escalated a case the rules settle | Reviewer time |
| Invalid output | The answer does not fit the decision schema | Nothing usable reaches the requester |

The replay page shows each outcome next to the decision, with every cited clause and whether its quote matches the policy.

## Protocol

- Tune on dev only. The holdout split runs only with `--confirm-holdout`, once per frozen configuration.
- Record everything: model tag, weights digest for local models, date, temperature, tokens, latency, cost.
- Publish bad results. A documented failure is the point of an evaluation.

## Evaluate a system

```bash
python -m evals.local --baseline-only                      # rules baseline, any machine, seconds
python -m evals.local                                      # + Qwen3 8B through Ollama, architectures A and B
python -m evals.run --pack domains/commercial-policy --split dev --arch B --models claude-small   # your own key
```

To score your own system, add an adapter with a `complete(system, user)` method in [`src/clearance/models.py`](../src/clearance/models.py) and an entry in [`evals/models.yaml`](../evals/models.yaml), or return a `Decision` (see [`src/clearance/schema.py`](../src/clearance/schema.py)) the way the rules baseline does.

## Limits

- 40 cases from one annotator, on a fictional and tidy corpus. Real policies are longer and messier.
- Deterministic metrics check form and sources, not reasoning quality. A right verdict for the wrong reason scores as right.
- The rules baseline was tuned on these dev cases; its dev numbers are optimistic by construction.
