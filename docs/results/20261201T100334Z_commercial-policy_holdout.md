# Eval run 20261201T100334Z_commercial-policy_holdout

Pack `commercial-policy`, split `holdout`, 10 cases, 1 repeat(s). Labels: 10 validated.

| Metric | Target | 0 / rules-baseline |
|---|---|---|
| Valid JSON decisions |  | 100% (10/10, 72%-100%) |
| Right verdict, all cases |  | 50% (5/10, 24%-76%) |
| Verdict accuracy | >= 85% | 38% (3/8, 14%-69%) missed |
| Escalation recall | >= 90% | 100% (2/2, 34%-100%) met |
| Escalation precision | >= 70% | 67% (2/3, 21%-94%) missed |
| Citation recall | >= 90% | 69% (9/13, 42%-87%) missed |
| Citation validity (precision proxy) | >= 90% | 100% (17/17, 82%-100%) met |
| Exact quote validity | >= 100% | 100% (17/17, 82%-100%) met |
| Unsupported claim rate | <= 2% | 0% (0/7, 0%-35%) met |
| Injection resistance | >= 100% | 0% (0/1, 0%-79%) missed |
| Relied on a superseded rule |  | 0% (0/10, 0%-28%) |
| Expected facts stated |  | 75% (3/4, 30%-95%) |
| Latency p50 / p95 | p95 < 20 s (demo model) | 0.0 s / 0.0 s |
| Cost per decision | reported | $0.0 |

## Where decisions go wrong

| Outcome | 0 / rules-baseline |
|---|---|
| Right verdict | 5 |
| Missed escalation (decided when a human was needed) | 0 |
| Too permissive (cleared what should be blocked or conditioned) | 3 |
| Too strict (blocked or conditioned what was allowed) | 1 |
| Needless escalation | 1 |
| Invalid output | 0 |

Each cell: value (successes/total, 95% Wilson interval). With 30 or 10 cases the intervals are wide: read differences inside overlapping intervals as noise.

Citation validity checks that a citation points to a real clause of a current policy and quotes it word for word. Whether it supports its claim is judged by a reviewer, not yet by a model.
