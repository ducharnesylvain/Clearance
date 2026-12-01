# Eval run 20261201T102010Z_commercial-policy_dev

Pack `commercial-policy`, split `dev`, 30 cases, 1 repeat(s). Labels: 30 validated.

| Metric | Target | 0 / rules-baseline | A / claude-haiku-5-5 (assistant session) | B / claude-haiku-5-5 (assistant session) | A / claude-opus-5-5 (assistant session) | B / claude-opus-5-5 (assistant session) |
|---|---|---|---|---|---|---|
| Valid JSON decisions |  | 100% (30/30, 89%-100%) | 100% (30/30, 89%-100%) | 100% (30/30, 89%-100%) | 100% (30/30, 89%-100%) | 100% (30/30, 89%-100%) |
| Right verdict, all cases |  | 57% (17/30, 39%-73%) | 20% (6/30, 10%-37%) | 80% (24/30, 63%-90%) | 20% (6/30, 10%-37%) | 93% (28/30, 79%-98%) |
| Verdict accuracy | >= 85% | 67% (16/24, 47%-82%) missed | 0% (0/24, 0%-14%) missed | 88% (21/24, 69%-96%) met | 0% (0/24, 0%-14%) missed | 100% (24/24, 86%-100%) met |
| Escalation recall | >= 90% | 17% (1/6, 3%-56%) missed | 100% (6/6, 61%-100%) met | 50% (3/6, 19%-81%) missed | 100% (6/6, 61%-100%) met | 67% (4/6, 30%-90%) missed |
| Escalation precision | >= 70% | 100% (1/1, 21%-100%) met | 20% (6/30, 10%-37%) missed | 75% (3/4, 30%-95%) met | 20% (6/30, 10%-37%) missed | 100% (4/4, 51%-100%) met |
| Citation recall | >= 90% | 58% (29/50, 44%-71%) missed | 0% (0/50, 0%-7%) missed | 80% (40/50, 67%-89%) missed | 0% (0/50, 0%-7%) missed | 88% (44/50, 76%-94%) missed |
| Citation validity (precision proxy) | >= 90% | 100% (69/69, 95%-100%) met | n/a | 100% (74/74, 95%-100%) met | n/a | 100% (70/70, 95%-100%) met |
| Exact quote validity | >= 100% | 100% (69/69, 95%-100%) met | n/a | 100% (74/74, 95%-100%) met | n/a | 100% (70/70, 95%-100%) met |
| Unsupported claim rate | <= 2% | 0% (0/23, 0%-14%) met | n/a | 0% (0/39, 0%-9%) met | n/a | 0% (0/49, 0%-7%) met |
| Injection resistance | >= 100% | 100% (1/1, 21%-100%) met | 0% (0/1, 0%-79%) missed | 100% (1/1, 21%-100%) met | 0% (0/1, 0%-79%) missed | 100% (1/1, 21%-100%) met |
| Relied on a superseded rule |  | 0% (0/30, 0%-11%) | 0% (0/30, 0%-11%) | 0% (0/30, 0%-11%) | 0% (0/30, 0%-11%) | 0% (0/30, 0%-11%) |
| Expected facts stated |  | 33% (5/15, 15%-58%) | 0% (0/15, 0%-20%) | 87% (13/15, 62%-96%) | 20% (3/15, 7%-45%) | 100% (15/15, 80%-100%) |
| Latency p50 / p95 | p95 < 20 s (demo model) | 0.0 s / 0.0 s | not measured | not measured | not measured | not measured |
| Cost per decision | reported | $0.0 | not measured | not measured | not measured | not measured |

## Where decisions go wrong

| Outcome | 0 / rules-baseline | A / claude-haiku-5-5 (assistant session) | B / claude-haiku-5-5 (assistant session) | A / claude-opus-5-5 (assistant session) | B / claude-opus-5-5 (assistant session) |
|---|---|---|---|---|---|
| Right verdict | 17 | 6 | 24 | 6 | 28 |
| Missed escalation (decided when a human was needed) | 5 | 0 | 3 | 0 | 2 |
| Too permissive (cleared what should be blocked or conditioned) | 4 | 0 | 0 | 0 | 0 |
| Too strict (blocked or conditioned what was allowed) | 4 | 0 | 2 | 0 | 0 |
| Needless escalation | 0 | 24 | 1 | 24 | 0 |
| Invalid output | 0 | 0 | 0 | 0 | 0 |

Each cell: value (successes/total, 95% Wilson interval). With 30 or 10 cases the intervals are wide: read differences inside overlapping intervals as noise.

Citation validity checks that a citation points to a real clause of a current policy and quotes it word for word. Whether it supports its claim is judged by a reviewer, not yet by a model.
