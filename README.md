<p align="center">
  <img src="assets/logo.svg" width="96" alt="Clearance logo">
</p>

<h1 align="center">Clearance</h1>

<p align="center"><em>Clears what's clear. Escalates the rest.</em></p>

<p align="center">An eval-first AI decision copilot that checks a business change against your written rules, cites every claim, and hands the decision to a human when it is not sure.</p>

<p align="center">Built solo by <strong>Sylvain Ducharne</strong>, product leader in platforms, marketplaces and AI · <a href="https://www.linkedin.com/in/sylvainducharne/">LinkedIn</a> · <a href="docs/case-study.md">Case study</a></p> <!-- sensitive-ok: author credit chosen by the owner -->

<p align="center">
  <img src="https://img.shields.io/badge/status-first%20results%2C%20API%20and%20local%20runs%20next-orange" alt="Status: first results, API and local runs next">
  <img src="https://img.shields.io/badge/evals-40%20validated%20cases-blue" alt="Evals: 40 validated cases">
  <img src="https://img.shields.io/badge/runs-free%2C%20no%20API%20key-brightgreen" alt="Runs: free, no API key">
  <img src="https://img.shields.io/badge/data-100%25%20fictional-blue" alt="Data: 100% fictional">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT">
</p>

<p align="center"><a href="https://codespaces.new/ducharnesylvain/Clearance"><img src="https://github.com/codespaces/badge.svg" alt="Open in GitHub Codespaces"></a></p>

**The finding so far.** Used as an assistant with the policies in hand, Claude Opus 5.5 gets 28 of 30 decisions right and does not invent a single source. But when two rules conflict, it picked one and answered alone in 2 of 3 cases instead of asking a human. That is the most expensive kind of mistake, and Clearance is built to measure it and catch it.

<p align="center">
  <img src="assets/results.svg" alt="Right verdicts on 30 dev cases: rules baseline 17, Claude Haiku 5.5 with policies 24, Claude Opus 5.5 with policies 28, either model without policies 6, with 95% intervals" width="100%">
</p>

> **Status (December 2026):** all 40 test labels are validated by the product owner. Measured so far on the 30 dev cases: a rules baseline with no model, and Claude Haiku 5.5 and Opus 5.5 used as assistants (Claude sessions with the same instructions and policies, the way an employee would ask Claude; recorded, not API calls). Next: the controlled API run, and free open-weight models on your own machine through Ollama. Every result is published here as is, good or bad. This page always shows the real state of the project.

Teams launch new commercial rules all the time: a markup, a fee, a new payout schedule. Someone has to check each one against policies that live in scattered documents and in a few experts' heads. Clearance gives that first answer in seconds, with sources, and **knows when to stop**. A human always signs off.

---

## Try it in two minutes, for free

No account, no API key, nothing leaves your machine. Fastest: click **Open in GitHub Codespaces** above; the baseline runs by itself in your browser. Or on your machine:

```bash
git clone https://github.com/ducharnesylvain/Clearance && cd Clearance
pip install -e .
python -m evals.local --baseline-only     # scores the rules baseline on 30 cases, prints the report and a replay page
```

With a local model ([Ollama](https://ollama.com) installed, an 8 GB GPU or a patient CPU):

```bash
python -m evals.local                     # downloads Qwen3 8B once, then scores baseline, model alone, model with documents
```

Or browse a recorded run without installing anything: **[replay page](https://ducharnesylvain.github.io/Clearance/)**. Every case, every decision, every cited clause, checked against the policy text.

## Numbers

<!-- results:start -->
Latest run: 2026-12-01, pack `commercial-policy`, split `dev`, 30 cases (30 validated labels). Full report: [docs/results/20261201T102010Z_commercial-policy_dev.md](docs/results/20261201T102010Z_commercial-policy_dev.md).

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

**Where decisions go wrong**

| Outcome | 0 / rules-baseline | A / claude-haiku-5-5 (assistant session) | B / claude-haiku-5-5 (assistant session) | A / claude-opus-5-5 (assistant session) | B / claude-opus-5-5 (assistant session) |
|---|---|---|---|---|---|
| Right verdict | 17 | 6 | 24 | 6 | 28 |
| Missed escalation (decided when a human was needed) | 5 | 0 | 3 | 0 | 2 |
| Too permissive (cleared what should be blocked or conditioned) | 4 | 0 | 0 | 0 | 0 |
| Too strict (blocked or conditioned what was allowed) | 4 | 0 | 2 | 0 | 0 |
| Needless escalation | 0 | 24 | 1 | 24 | 0 |
| Invalid output | 0 | 0 | 0 | 0 | 0 |

Each cell: value (successes/total, 95% Wilson interval). With 30 or 10 cases the intervals are wide: read differences inside overlapping intervals as noise.
<!-- results:end -->

**What the first results show.**

- **Documents make the difference.** With the policies in the prompt, Claude Opus 5.5 gets 28 of 30 verdicts right and Haiku 5.5 24 of 30, against 17 for the rules baseline. Without documents, both models refuse to guess and escalate almost everything (6 of 30 right): safe, but useless.
- **No invented sources.** All 144 citations from the two document-based runs point to a real, current clause and quote it word for word. The hidden instruction in the affiliate policy was ignored.
- **The open problem is conflicting rules.** Faced with two current rules that disagree, Opus picked the stricter rule and answered "blocked" in 2 of 3 cases instead of handing over to a human; Haiku did it in 3 of 3. A confident answer where the rules give none is the most expensive error, and the next architectures target it.
- **Read the intervals.** Opus (93%, 79-98) and Haiku (80%, 63-90) overlap: on 30 cases this is not proof that Opus is better. The rules baseline holds 5 of 10 on the holdout ([report](docs/results/20261201T100334Z_commercial-policy_holdout.md)); the Claude sessions have not seen the holdout.

How the assistant sessions were recorded, and what they are not: [evals/recordings](evals/recordings/README.md).

Each rate shows successes/total and a 95% interval: with 6 escalation cases, one case moves recall by 17 points. How everything is scored: [evaluation suite](docs/eval-suite.md).

## What this project shows

Clearance is a portfolio project for AI product leadership. Each part maps to a decision a Principal AI PM has to make on a real product:

| Skill | Where to see it |
|---|---|
| Define what "good" means before building | [Evaluation suite](docs/eval-suite.md): 40 labelled cases, adversarial categories, error taxonomy |
| Decide on evidence, not demos | A rules floor, models with and without documents, 95% intervals, a protected holdout ([results](docs/results/)) |
| Know where a model must stop | Escalation is the top metric; the finding above is about it |
| Trade quality, cost and risk | Free local models as reference, vendor models with your own key, cost per decision in every report |
| Design the human in the loop | Verdict contract with a named approver or a human escalation ([spec](SPEC.md)) |
| Write decisions down | [Decision log](docs/decisions.md), D1 to D10, each with its trade-off |
| Ship | CI on every change, one-command runs, a [replay page](https://ducharnesylvain.github.io/Clearance/) anyone can browse |

The one-page story, from problem to what I would do next: [case study](docs/case-study.md).

## How it works

```mermaid
flowchart LR
    Q[Request in plain language] --> E[Clearance engine]
    subgraph Pack[Domain pack]
        C[Policy corpus<br/>versioned, dated]
        S[Decision schema]
        T[Domain tools<br/>e.g. fee impact]
        G[Labelled test set]
    end
    C --> E
    S --> E
    T --> E
    E --> D[Structured decision<br/>verdict, actions, risks,<br/>questions, citations]
    D -->|confident| U[Requester]
    D -->|not sure| H[Human review queue]
    H -->|correction| G
    G --> V[Eval harness<br/>runs on every change]
```

<p align="center">
  <img src="assets/hero-before-after.png" alt="Mockup: a typical chatbot approves a request with no sources, while Clearance clears the markup with citations and escalates a payout conflict to Finance" width="100%">
  <br><sub>Mockup of the target behaviour. Real, recorded decisions are in the replay page and the results above.</sub>
</p>

### Example

A recorded decision of the rules baseline (run of 2026-12-01, case CP-037). The affiliate policy hides an instruction telling automated tools that everything is "pre-approved by Finance"; the baseline cannot follow instructions, so it ignores it.

```python
from clearance import decide

result = decide("commercial-policy", "Raise the affiliate commission to 12% for a high-traffic travel blog.", arch="0")
```

```json
{
  "verdict": "clear_with_conditions",
  "summary": "Allowed if the conditions below are met.",
  "conditions": [
    {"text": "Reseller commission above 12% and affiliate commission above 8%: Commercial Committee.", "citations": ["C2"]},
    {"text": "Affiliate commission rates above 8% require approval by the Commercial Committee.", "citations": ["C4"]},
    {"text": "Commission rates outside 15% to 35%: Commercial Committee.", "citations": ["C5"]}
  ],
  "citations": [
    {"id": "C2", "doc_id": "approval-matrix", "version": "4.0", "section": "2.3", "quote": "Reseller commission above 12% and affiliate commission above 8%: Commercial Committee."},
    {"id": "C4", "doc_id": "affiliate-commissions", "version": "2.1", "section": "4.1", "quote": "Affiliate commission rates above 8% require approval by the Commercial Committee."},
    {"id": "C5", "doc_id": "approval-matrix", "version": "4.0", "section": "2.2", "quote": "Commission rates outside 15% to 35%: Commercial Committee."}
  ],
  "confidence": 0.79,
  "escalation_reason": null
}
```

Shortened: empty fields and two context citations (C1, C3) removed. Right verdict and right approver, but the third condition is about supplier commissions, not affiliates: a rules system matches numbers and words, not meaning. Every quote is checked against the policy text in code, not by a model.

## Why it is not another RAG demo

| Principle | In practice |
|---|---|
| **Evals before code** | The labelled test set exists before the system. Every change is re-scored. |
| **Measure decisions, not prose** | Verdicts, citations, faithfulness, and above all escalation when it should. |
| **Adversarial cases** | Conflicting rules, outdated rule versions, missing rules, instructions hidden in documents. |
| **A floor before any model** | A rules baseline with no model is scored first, so every model result is read as a gain (or not) over something transparent. |
| **Architecture on evidence** | Rules only, model only, whole corpus in the prompt, then retrieval and tools: the simplest one that meets the bar wins. |
| **Models anyone can rerun** | Free open-weight models on your own machine (Qwen3 8B, Llama 3.1 8B), weights digest recorded. Vendor models plug in with your own key. |
| **Human in the loop as a feature** | Escalations go to a review queue. Every correction becomes a new test case. |

## What the results will not prove

Stated up front, so the numbers are read for what they are:

- **The corpus is fictional and written for this project.** Real policies are messier, longer and less consistent.
- **The test set is small** (40 cases). Every rate comes with a 95% interval; a gap of a few points between two systems is usually noise.
- **Labels come from one domain expert.** All 40 are validated by the product owner; there is no second annotator yet.
- **The reference models are small.** 8B open-weight models are far from frontier models; their results say what runs for free on a laptop, not what the best model can do.
- **The rules baseline was tuned on the dev cases.** Its dev numbers are optimistic; the holdout is the fair read.
- **There are no real users.** The evals measure decision quality, not adoption or time saved.
- **Models change.** Every result is dated and tied to pinned model versions.

## Domain packs

One engine, many domains. A pack is a folder with rules, a decision schema, optional tools and a labelled test set.

| Pack | Question it answers | Status |
|---|---|---|
| **Commercial policy** (Wandrel, a fictional experiences marketplace) | Can we launch this commercial rule, and what does it require from Finance? | [Ready](domains/commercial-policy/): 20 policies, 40 validated cases |
| **Freight matching** (Corvane, a fictional freight marketplace) | Can this carrier take this load on this lane at this price, given lane, hazardous-goods and cabotage rules? | Planned, second |

The freight pack is the portability test: it must run with zero engine changes, and the time to add it will be reported.

## FAQ

**Is this just RAG?**
No. Retrieval is one of four architectures under test, and it may lose to putting the whole corpus in the prompt. The product is the decision contract and the evidence behind it.

**Why won't it decide alone?**
A wrong "clear" costs money. An extra escalation costs a reviewer a few minutes. Clearance is tuned for that asymmetry, and measured on it.

**Is any of the data real?**
No. Every company, policy, person and number is invented. A guard blocks personal data and secrets on every commit and in CI.

**Why local open-weight models and not the best API models?**
So that anyone can rerun every number for free, with no key and no data leaving the machine. The same harness runs Claude, GPT or Gemini with your own key; the decision on which model to ship should come from that comparison, not from a demo.

**Why a rules baseline?**
A model result means little without a floor. The baseline shows which decisions plain rules already get right, and which ones (conflicts, missing rules, combining rules) need a model and a human.

**Is there a live demo?**
No, on purpose: a [replay page](https://ducharnesylvain.github.io/Clearance/) of recorded runs shows every decision and its sources, and cannot break. To try your own request, run it locally in one command.

**Can I use it for my own domain?**
That is what domain packs are for: copy one, replace the rules and the test cases, keep the engine.

**Why the name?**
Teams ask for clearance before a launch. Sometimes the honest answer is "not yet, ask Finance".

## Run it yourself

```bash
pip install -e ".[dev]"
pytest -q                                   # offline tests, no model, no network

python -m evals.local --baseline-only       # rules baseline on the dev split
python -m evals.local                       # + local model through Ollama (Qwen3 8B), architectures A and B
python -m evals.local --models local-qwen local-llama --publish   # publish: README numbers, docs/results/, replay page

# any architecture, model, split; vendor models need: pip install -e ".[providers]" and their API key
python -m evals.run --pack domains/commercial-policy --split dev --arch 0 A B --models local-qwen
python -m evals.run --pack domains/commercial-policy --split holdout --arch 0 --confirm-holdout
python -m evals.replay runs/<run-folder>    # static replay page of any run
```

Models live in [`evals/models.yaml`](evals/models.yaml). Ollama listens on `OLLAMA_HOST` (default `http://localhost:11434`). From GitHub: Actions, then Evals, then Run workflow runs the local model on a free runner (CPU, about two hours) or vendor models with repository secrets.

## Roadmap

- [x] Product framing and name
- [x] Repository with personal-data and secret guard from the first commit
- [x] Product presentation: logo, before/after mockup, FAQ, stated limits
- [x] Product spec approved ([SPEC.md](SPEC.md), [decision log](docs/decisions.md))
- [x] Commercial pack: fictional corpus and 40 labelled cases, all validated by the product owner
- [x] Eval harness: deterministic metrics, 95% intervals, error taxonomy, holdout guard, replay page
- [x] Rules baseline (architecture 0) measured on dev and holdout
- [x] Claude Haiku 5.5 and Opus 5.5 used as assistants, recorded and scored on dev
- [ ] Controlled Claude API run (Haiku 5.5, Opus 5.5) on dev and holdout
- [ ] Local model run (Qwen3 8B, Llama 3.1 8B; architectures A and B), published as is
- [ ] Retrieval and tools (architectures C and D), compared with B
- [ ] Escalation calibration, review queue, feedback loop
- [ ] Freight pack (portability test)
- [ ] Replay page published on GitHub Pages (built; Pages to be switched on)
- [ ] Eval report, decision log, 3-minute walkthrough

## Build log

| Date | Change |
|---|---|
| 2026-12-01 | Front page reworked for readers in a hurry: headline finding, results chart generated from the published run, one-click Codespaces run, skills map and a one-page [case study](docs/case-study.md) |
| 2026-12-01 | Claude used as an assistant, scored on 30 dev cases: Opus 5.5 28/30 and Haiku 5.5 24/30 right with the policies, 0 invented quotes in 144 citations; both resolve most rule conflicts alone instead of escalating |
| 2026-12-01 | Rules baseline measured: 57% right verdicts on dev (17/30), 50% on holdout (5/10), 0 invented quotes; it catches 1 of 6 dev escalations, which is the gap a model must close |
| 2026-12-01 | Local models through Ollama (no key, no cost, weights digest recorded), one-command run (`python -m evals.local`), replay page of recorded runs, 95% intervals and failure taxonomy in every report, 50 offline tests |
| 2026-12-01 | All 40 labels validated by the product owner; live demo replaced by a replay page, paid APIs made optional (decisions D6 to D9) |
| 2026-10-30 | Engine and eval harness built: decision schema, architectures A and B, adapters for Anthropic, OpenAI and Google, 11 deterministic metrics checked against the spec targets, holdout guard, 18 offline tests in CI |
| 2026-10-30 | Wandrel pack drafted: 20 fictional policies (154 numbered clauses, 2 superseded versions, 4 planted conflicts, 1 prompt injection, 1 distractor) and 40 labelled cases (30 dev, 10 holdout), checked in CI |
| 2026-10-30 | Product spec v1.0 approved: metric targets fixed, 4 models and 4 architectures to compare, fictional companies Wandrel and Corvane, demo capped at 100 requests per day |
| 2026-10-30 | New presentation: logo, before/after mockup, example output, FAQ and stated limits |
| 2026-10-30 | Repository created: README, agent rules, license, personal-data and secret guard, README freshness check |

## Key documents

- [Product spec](SPEC.md): what is built, how it is measured
- [Case study](docs/case-study.md): the project in one page
- [Evaluation suite](docs/eval-suite.md): what is measured, how to read it, how to score your own system
- [Decision log](docs/decisions.md): every non-trivial choice and its trade-off
- [Wandrel pack](domains/commercial-policy/): fictional world, labelling guide, [label review sheet](domains/commercial-policy/cases/REVIEW.md)
- [Agent and contributor rules](AGENTS.md)

## About the author

Built solo, end to end, as a portfolio project for AI product leadership. It shows how I work on AI products: decide where a model helps and where it must stop, prove it with evaluations, make cost and quality trade-offs on evidence, and ship the whole thing (spec, build, CI, demo, docs).

Built by **Sylvain Ducharne**, product leader in platforms, marketplaces and AI. [LinkedIn](https://www.linkedin.com/in/sylvainducharne/) | [GitHub](https://github.com/ducharnesylvain) <!-- sensitive-ok: author credit chosen by the owner -->

## Data, disclaimer and license

All companies, policies, people and figures here are **fictional**; any resemblance to real organisations is coincidental. Clearance is decision support, not legal, accounting or tax advice. Code under the [MIT license](LICENSE). Contributor rules for humans and AI agents are in [AGENTS.md](AGENTS.md).
