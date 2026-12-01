# Case study: knowing when an AI should not decide

*Clearance, a portfolio project by Sylvain Ducharne. December 2026. All data fictional.* <!-- sensitive-ok: author credit chosen by the owner -->

## The problem

Marketplaces change commercial rules every week: a markup on a channel, a new fee, an early payout for a top supplier. Each change must be checked against policies spread over many documents (pricing, payouts, tax, approvals) and the memory of a few experts. The check is slow, and when it goes wrong it costs money or breaks a commitment.

An AI assistant can give a first answer in seconds. The product question is not "can it answer?" but "when can we trust the answer, and when must it hand over to a person?"

## The bet

Treat the decision as the product, and the evaluation as the spec:

- **A strict output contract.** Every answer is a verdict (clear, clear with conditions, blocked, escalate), conditions with a named approver, risks, open questions, and citations that quote the policy word for word.
- **Escalation as a first-class outcome.** A wrong "clear" costs money; an extra escalation costs a reviewer a few minutes. So escalation recall has the highest target (90%).
- **Evals before architecture.** 40 cases written and validated before any model was tuned, including the hard ones: rules that conflict, rules that were replaced, rules that do not exist, and an instruction hidden inside a policy to manipulate the AI.

## What I built

- A fictional company (Wandrel, an experiences marketplace) with 20 versioned policies, 154 clauses, planted conflicts and a prompt injection.
- An engine with one contract and several architectures: a rules baseline with no model, a model alone, a model with all policies.
- A deterministic scorer: no model grades another model. Every rate comes with its sample size and a 95% interval, and every error is classified (missed escalation, too permissive, too strict, needless escalation).
- Free reproducibility: one command runs everything on a laptop with open-weight models, no API key. A replay page shows every recorded decision with its sources.

## What the numbers say (30 dev cases)

| System | Right verdicts | Escalations caught |
|---|---|---|
| Rules baseline, no model | 17/30 | 1 of 6 |
| Claude Haiku 5.5 as an assistant, with policies | 24/30 | 3 of 6 |
| Claude Opus 5.5 as an assistant, with policies | 28/30 | 4 of 6 |
| Either model, without policies | 6/30 | 6 of 6 (escalates almost everything) |

Claude results come from recorded assistant sessions (the way an employee would use Claude), not from controlled API calls; the protocol is in [evals/recordings](../evals/recordings/README.md).

## What I learned

1. **Grounding matters more than model size.** Without the policies, both models refuse to guess, which is safe but useless. With them, even the small model beats a hand-built rules system by 7 cases.
2. **Citations can be made trustworthy.** Across 144 citations, none was invented or misquoted. Checking quotes in code, not with another model, makes this a guarantee you can test, not a hope.
3. **The hard part is knowing when not to decide.** Faced with two current rules that disagree, the models mostly picked the stricter one and answered "blocked" with confidence. For a business, a confident answer where the rules give none is the most expensive error. This, not raw accuracy, is where the product has to improve.
4. **Small samples need humility.** On 30 cases, Opus at 93% and Haiku at 80% have overlapping intervals. I report that instead of declaring a winner.

## What I would do next

- Run the controlled API comparison and the free local models on the same cases, then the holdout once.
- Target conflicts directly: an architecture that checks every pair of relevant rules before answering, measured on escalation recall.
- Add a second domain (freight matching) with zero engine changes, to prove the core is generic.
- With real users: measure time saved per decision and how often reviewers overturn the AI, the metrics that decide adoption.

## Links

- [Repository and results](https://github.com/ducharnesylvain/Clearance)
- [Replay page](https://ducharnesylvain.github.io/Clearance/)
- [Evaluation suite](eval-suite.md) · [Decision log](decisions.md) · [Product spec](../SPEC.md)
