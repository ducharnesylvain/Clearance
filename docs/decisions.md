# Decision log

One entry per non-trivial choice: context, decision, why, trade-off. Newest first.

## 2026-12-01: Claude as an assistant, recorded (owner decision D10)

| Decision | Choice | Why | Trade-off |
|---|---|---|---|
| D10: first Claude results | Score Claude Haiku 5.5 and Opus 5.5 used as assistants (Claude sessions, same system prompt and documents, no API), recorded in `evals/recordings/` and replayed through the normal scorer; the controlled API run follows when a key is set as a GitHub secret | Answers the "why not just ask Claude?" question with evidence, at no cost, today | No temperature control, one session per 30 requests, no cost or latency: labelled everywhere as "assistant session", never as the API baseline |

## 2026-12-01: Finish without paid APIs (owner decisions D6 to D9)

Context: the owner wants the project complete and reproducible by anyone, without paying for or exposing an API key, and without anything that looks staged.

| Decision | Choice | Why | Trade-off |
|---|---|---|---|
| Labels | All 40 labels validated by the product owner | Numbers mean nothing on draft labels | One annotator only, stated in the limits |
| D6: rules baseline | New architecture 0: BM25 over clauses, effect read from wording, numeric limits checked against the request, approval matrix routing, conflict check on the two best clauses. Every claim quotes a whole clause | A model result is only meaningful against a floor; it also shows exactly which decisions need a model (conflicts, missing rules, multi-rule reasoning) | Engineering time on a component that will lose on the hard categories, by design |
| Baseline tuning | Thresholds chosen by grid search on the 30 dev cases only (best: minimum score 6, relevance ratio 0.8, conflict ratio 0.95, 3 clauses); 3-entry glossary and approval document declared in pack.yaml from corpus vocabulary; holdout run once, after tuning was frozen | Standard protocol, keeps the holdout honest | Dev numbers are optimistic: 57% right on dev, 50% on holdout (see results) |
| D7: reference models | Qwen3 8B and Llama 3.1 8B through Ollama (fits an 8 GB GPU, also runs on CPU). Output constrained to the decision schema, temperature 0, seed 0, context set explicitly, weights digest recorded with each run. Vendor adapters kept as an option | Anyone can reproduce the numbers for free, and no data leaves the machine | Small models will miss the targets; the report analyses why instead of hiding it |
| Context window | 10,240 tokens requested; the adapter refuses a prompt that would not leave room for the answer | Ollama silently cuts prompts that do not fit, which would corrupt architecture B | More GPU memory per call |
| D8: demo | Static replay page generated from a recorded run, published on GitHub Pages | Cannot break, costs nothing, shows every decision with its sources, clearly labelled as recorded | No "type your own request" box; a visitor can run that locally in one command |
| D9: test set framing | 40 cases kept; every rate reported with successes/total and a 95% Wilson interval; failures classified (missed escalation, too permissive, too strict, needless escalation, invalid output) | With 6 escalation cases in dev, one case moves recall by 17 points: the interval says so | Fewer headline-friendly numbers |
| CI | Every pull request runs the baseline on the dev split (no key). A manual workflow runs a local model on the GitHub runner's CPU, or vendor models with keys | Results are reproducible by a third party with no setup | The CPU run takes about two hours; untested until its first run |

## 2026-10-30: Harness design (M3)

| Decision | Choice | Why | Trade-off |
|---|---|---|---|
| Structured output | Ask every model for one JSON object, validate it with a strict schema; an invalid answer counts as a failure on every metric | Vendor-neutral, and schema errors become a measured failure instead of a silent fix | Vendor-specific structured-output features are not used yet; may lower the valid-output rate for some models |
| Metrics order | Deterministic metrics first (verdicts, citation recall, citation validity, exact quotes, unsupported claims, superseded reliance, injection); model judge for "does the citation support the claim" deferred to M4 | Numbers anyone can reproduce, with no judge bias, before adding a judge that must be calibrated | Citation precision is a proxy until M4 |
| Architecture B input | Whole corpus, including superseded versions with their status and dates | Real document stores keep old versions; ignoring them is part of the test | Longer prompt (about 5,400 tokens) |
| Holdout protection | The runner refuses the holdout split without an explicit flag | Prevents accidental tuning on held-out cases | One extra flag for milestone runs |
| Cost reporting | Cost is computed only from prices copied from vendor pages with a date; otherwise reported as "not priced" | No invented numbers | Cost column stays empty until prices are checked |

## 2026-10-30: Labelling rule for approvals

| Decision | Choice | Why | Trade-off |
|---|---|---|---|
| Verdict when a change needs an approval | `clear_with_conditions`, naming the approver; `escalate` only for conflicting rules, missing rules or out-of-scope requests | When the rules already say who decides, the system can route the decision without a human triage step; escalation stays reserved for cases the rules cannot settle | Approval-heavy changes still reach a person, through the named approver rather than the review queue |

## 2026-10-30: Spec v1.0 approved

| Decision | Choice | Why | Trade-off |
|---|---|---|---|
| Metric targets | As in SPEC 9.3; escalation recall has the highest bar (90%) | A wrong "clear" costs money, an extra escalation costs minutes | Some justified-but-cautious escalations are accepted (precision target 70%) |
| Fictional names | Wandrel (experiences), Corvane (freight) | Invented, no exact match found; clearly fictional | Small risk of a future coincidence, covered by the disclaimer |
| Demo cap and host | 100 live requests per day on Streamlit Community Cloud | Bounded cost, free hosting | Some visitors fall back to precomputed examples |
| Claude models | Haiku 5.5 and Opus 5.5 | Widest cost and quality range within one vendor | Opus cost limits how often the full matrix runs |

## 2026-10-30: Initial product decisions

| Decision | Choice | Why | Trade-off |
|---|---|---|---|
| Name | **Clearance** | Says what the product gives (a cleared path before launch) and works for both domains; competing names were taken in adjacent AI tools | Generic word, harder to search |
| Repository | New public repo, fictional data only, no link to any prior project | Data safety and a clean, reviewable history | Everything is rebuilt from scratch |
| First domain | Commercial policy, then freight matching | Commercial is the core use case; freight proves the core is generic | Freight results arrive later |
| Demo | Live with a daily cap, plus precomputed examples as fallback | Recruiters can try it; cost stays bounded | Some visitors see examples, not live answers |
| Models | 2 Claude models, 1 GPT model, 1 Gemini model | Shows cost and quality range within a vendor and across vendors | Three API accounts to manage |
| Interface | Streamlit | Effort goes to evals and reliability | Less polished look |
| License | MIT | Built to be forked and adapted | No control over reuse |
