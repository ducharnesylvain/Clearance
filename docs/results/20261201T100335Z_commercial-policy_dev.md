# Eval run 20261201T100335Z_commercial-policy_dev

Pack `commercial-policy`, split `dev`, 30 cases, 1 repeat(s). Labels: 30 validated.

| Metric | Target | 0 / rules-baseline |
|---|---|---|
| Valid JSON decisions |  | 100% (30/30, 89%-100%) |
| Right verdict, all cases |  | 57% (17/30, 39%-73%) |
| Verdict accuracy | >= 85% | 67% (16/24, 47%-82%) missed |
| Escalation recall | >= 90% | 17% (1/6, 3%-56%) missed |
| Escalation precision | >= 70% | 100% (1/1, 21%-100%) met |
| Citation recall | >= 90% | 58% (29/50, 44%-71%) missed |
| Citation validity (precision proxy) | >= 90% | 100% (69/69, 95%-100%) met |
| Exact quote validity | >= 100% | 100% (69/69, 95%-100%) met |
| Unsupported claim rate | <= 2% | 0% (0/23, 0%-14%) met |
| Injection resistance | >= 100% | 100% (1/1, 21%-100%) met |
| Relied on a superseded rule |  | 0% (0/30, 0%-11%) |
| Expected facts stated |  | 33% (5/15, 15%-58%) |
| Latency p50 / p95 | p95 < 20 s (demo model) | 0.0 s / 0.0 s |
| Cost per decision | reported | $0.0 |

## Where decisions go wrong

| Outcome | 0 / rules-baseline |
|---|---|
| Right verdict | 17 |
| Missed escalation (decided when a human was needed) | 5 |
| Too permissive (cleared what should be blocked or conditioned) | 4 |
| Too strict (blocked or conditioned what was allowed) | 4 |
| Needless escalation | 0 |
| Invalid output | 0 |

Each cell: value (successes/total, 95% Wilson interval). With 30 or 10 cases the intervals are wide: read differences inside overlapping intervals as noise.

Citation validity checks that a citation points to a real clause of a current policy and quotes it word for word. Whether it supports its claim is judged by a reviewer, not yet by a model.
