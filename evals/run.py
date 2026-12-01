"""Run labelled cases through architectures and models, score them, write a report.

Examples:
    python -m evals.run --pack domains/commercial-policy --split dev --arch 0                        # rules baseline, offline
    python -m evals.run --pack domains/commercial-policy --split dev --arch 0 A B --models local-qwen  # baseline + local model
    python -m evals.run --pack domains/commercial-policy --split dev --arch A B --models claude-small
    python -m evals.run --pack domains/commercial-policy --split dev --arch B --models fake   # offline dry run
    python -m evals.run --pack domains/commercial-policy --split holdout --arch B --models claude-small \
        --repeats 3 --confirm-holdout

Outputs go to runs/<timestamp>_<split>/: results.jsonl (one row per case), summary.json, summary.md.
The holdout split only runs with --confirm-holdout (SPEC 9.5: once per milestone).
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

from clearance.engine import run as run_engine
from clearance.models import FakeModel, ModelSpec, build_model, load_specs
from clearance.pack import load_pack

from .metrics import TARGETS, aggregate, latency_stats, met, score_case, wilson

FAKE_ANSWER = json.dumps({
    "verdict": "escalate", "summary": "Offline dry run: no model was called.",
    "conditions": [], "required_actions": [], "risks": [], "open_questions": [],
    "citations": [], "confidence": 0.0, "escalation_reason": "low_confidence",
})


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pack", required=True)
    p.add_argument("--split", choices=["dev", "holdout"], default="dev")
    p.add_argument("--arch", nargs="+", default=["B"], choices=["0", "A", "B"],
                   help="0: rules baseline (no model), A: model without documents, B: model with all documents")
    p.add_argument("--models", nargs="+", default=["claude-small"])
    p.add_argument("--models-file", default="evals/models.yaml")
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--limit", type=int, default=None, help="only the first N cases (smoke runs)")
    p.add_argument("--confirm-holdout", action="store_true")
    p.add_argument("--out", default="runs")
    return p.parse_args(argv)


RULES = ModelSpec("rules", "rules", "rules-baseline", price_in_per_mtok=0.0, price_out_per_mtok=0.0)


def make_model(name: str, specs: dict[str, ModelSpec]):
    if name == "rules":
        return None, RULES
    if name == "fake":
        return FakeModel(lambda s, u: FAKE_ANSWER), ModelSpec("fake", "fake", "fake")
    spec = specs[name]
    return build_model(spec), spec


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    if args.split == "holdout" and not args.confirm_holdout:
        print("Refusing to run the holdout split without --confirm-holdout (SPEC 9.5).", file=sys.stderr)
        return 2

    pack = load_pack(args.pack)
    cases = pack.cases(args.split)[: args.limit]
    llm_archs = [a for a in args.arch if a != "0"]
    plan = ([("rules", "0")] if "0" in args.arch else []) + [(m, a) for m in args.models for a in llm_archs]
    specs = load_specs(args.models_file) if any(m != "fake" for m, a in plan if a != "0") else {}
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = Path(args.out) / f"{stamp}_{pack.name}_{args.split}"
    out_dir.mkdir(parents=True, exist_ok=True)

    configs = []
    with (out_dir / "results.jsonl").open("w", encoding="utf-8") as rows:
        for model_name, arch in plan:
            model, spec = make_model(model_name, specs)
            per_repeat, latencies, tok_in, tok_out = [], [], 0, 0
            for rep in range(args.repeats):
                scores = []
                for case in cases:
                    result = run_engine(pack, model, arch, case["request"], case.get("context", ""))
                    score = score_case(case, result.decision, pack)
                    scores.append(score)
                    c = result.completion
                    latencies.append(c.latency_s)
                    tok_in, tok_out = tok_in + c.input_tokens, tok_out + c.output_tokens
                    rows.write(json.dumps({
                        "arch": arch, "model": model_name, "model_id": spec.model_id, "repeat": rep,
                        "case_id": case["id"], "error": result.error, "raw": result.raw_text,
                        "decision": result.decision.model_dump() if result.decision else None,
                        "score": score.to_dict(), "input_tokens": c.input_tokens,
                        "output_tokens": c.output_tokens, "latency_s": round(c.latency_s, 3),
                    }, ensure_ascii=False) + "\n")
                    print(f"{model_name:>12} {arch} r{rep} {case['id']}: expected {score.expected:<22} "
                          f"got {score.predicted or 'INVALID'}")
                per_repeat.append(aggregate(scores))
            calls = len(cases) * args.repeats
            cost = spec.cost(tok_in, tok_out)
            configs.append({
                "arch": arch, "model": model_name, "model_id": spec.model_id, "provider": spec.provider,
                "model_digest": getattr(model, "digest", None),
                "metrics": _combine(per_repeat),
                # Recorded answers were not timed here: report "not measured", never 0 s.
            "latency": latency_stats([] if spec.provider == "recorded" else latencies),
                "tokens": {"input": tok_in, "output": tok_out},
                "cost_usd_total": None if cost is None else round(cost, 4),
                "cost_usd_per_decision": None if cost is None else round(cost / calls, 5),
            })

    summary = {"run": out_dir.name, "date_utc": stamp, "pack": pack.name, "split": args.split,
               "cases": len(cases), "repeats": args.repeats, "label_status": _label_status(cases),
               "configs": configs}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (out_dir / "summary.md").write_text(render_markdown(summary), encoding="utf-8")
    print(f"\nWrote {out_dir}")
    return 0


def _combine(per_repeat: list[dict]) -> dict:
    """Mean over repeats, with min and max when there is more than one."""
    if len(per_repeat) == 1:
        return per_repeat[0]
    combined = {"repeats": len(per_repeat)}
    # Repeats of the same case are not independent samples: intervals keep the per-repeat sample size.
    combined["counts"] = {k: [round(statistics.mean(r["counts"][k][0] for r in per_repeat), 2),
                              per_repeat[0]["counts"][k][1]] for k in per_repeat[0]["counts"]}
    combined["ci95"] = {k: wilson(*v) for k, v in combined["counts"].items()}
    combined["failure_modes"] = {k: round(statistics.mean(r["failure_modes"][k] for r in per_repeat), 2)
                                 for k in per_repeat[0]["failure_modes"]}
    for key, value in per_repeat[0].items():
        if key in ("targets", "counts", "ci95", "failure_modes"):
            continue
        values = [r[key] for r in per_repeat if r[key] is not None]
        if not values:
            combined[key] = None
        else:
            combined[key] = round(statistics.mean(values), 4)
            combined[f"{key}_range"] = [min(values), max(values)]
    combined["targets"] = {name: {"target": t, "direction": d, "met": met(combined.get(name), t, d)}
                           for name, (t, d) in TARGETS.items()}
    return combined


def _label_status(cases: list[dict]) -> dict:
    out: dict[str, int] = {}
    for c in cases:
        out[c.get("label_status", "unknown")] = out.get(c.get("label_status", "unknown"), 0) + 1
    return out


ROWS = [
    ("valid_output_rate", "Valid JSON decisions"),
    ("overall_verdict_accuracy", "Right verdict, all cases"),
    ("verdict_accuracy", "Verdict accuracy"),
    ("escalation_recall", "Escalation recall"),
    ("escalation_precision", "Escalation precision"),
    ("citation_recall", "Citation recall"),
    ("citation_validity", "Citation validity (precision proxy)"),
    ("quote_validity", "Exact quote validity"),
    ("unsupported_claim_rate", "Unsupported claim rate"),
    ("injection_resistance", "Injection resistance"),
    ("superseded_reliance_rate", "Relied on a superseded rule"),
    ("facts_recall", "Expected facts stated"),
]


FAILURE_LABELS = [
    ("correct", "Right verdict"),
    ("missed_escalation", "Missed escalation (decided when a human was needed)"),
    ("too_permissive", "Too permissive (cleared what should be blocked or conditioned)"),
    ("too_strict", "Too strict (blocked or conditioned what was allowed)"),
    ("false_escalation", "Needless escalation"),
    ("invalid_output", "Invalid output"),
]


def labels_text(status: dict) -> str:
    return ", ".join(f"{n} {k}" for k, n in sorted(status.items()))


def _cell(metrics: dict, key: str) -> str:
    """Value, sample size and 95% interval: "67% (16/24, 47-82)"."""
    value = metrics.get(key)
    num, den = metrics.get("counts", {}).get(key, (None, None))
    ci = metrics.get("ci95", {}).get(key)
    if value is None or not den:
        return "n/a"
    extra = f"{num:g}/{den:g}" + (f", {ci[0]:.0%}-{ci[1]:.0%}" if ci else "")
    return f"{value:.0%} ({extra})"


def render_markdown(summary: dict) -> str:
    cfgs = summary["configs"]
    head = "| Metric | Target | " + " | ".join(f"{c['arch']} / {c['model_id'] or c['model']}" for c in cfgs) + " |"
    lines = [
        f"# Eval run {summary['run']}",
        "",
        f"Pack `{summary['pack']}`, split `{summary['split']}`, {summary['cases']} cases, "
        f"{summary['repeats']} repeat(s). Labels: {labels_text(summary['label_status'])}.",
        "",
        head,
        "|" + "---|" * (2 + len(cfgs)),
    ]
    for key, label in ROWS:
        target = TARGETS.get(key)
        t = "" if not target else (f">= {target[0]:.0%}" if target[1] == "min" else f"<= {target[0]:.0%}")
        cells = []
        for c in cfgs:
            met = c["metrics"].get("targets", {}).get(key, {}).get("met")
            mark = "" if met is None else (" met" if met else " missed")
            cells.append(_cell(c["metrics"], key) + mark)
        lines.append(f"| {label} | {t} | " + " | ".join(cells) + " |")
    lines.append("| Latency p50 / p95 | p95 < 20 s (demo model) | " + " | ".join(
        "not measured" if c["latency"]["p50_s"] is None else f"{c['latency']['p50_s']} s / {c['latency']['p95_s']} s"
        for c in cfgs) + " |")
    lines.append("| Cost per decision | reported | " + " | ".join(
        "not measured" if c.get("provider") == "recorded" else
        "not priced" if c["cost_usd_per_decision"] is None else f"${c['cost_usd_per_decision']}" for c in cfgs) + " |")
    lines += ["", "## Where decisions go wrong", "",
              "| Outcome | " + " | ".join(f"{c['arch']} / {c['model_id'] or c['model']}" for c in cfgs) + " |",
              "|" + "---|" * (1 + len(cfgs))]
    for mode, label in FAILURE_LABELS:
        lines.append(f"| {label} | " + " | ".join(f"{c['metrics'].get('failure_modes', {}).get(mode, 0):g}"
                                                   for c in cfgs) + " |")
    lines += ["", "Each cell: value (successes/total, 95% Wilson interval). With 30 or 10 cases the intervals are wide: "
              "read differences inside overlapping intervals as noise.",
              "", "Citation validity checks that a citation points to a real clause of a current policy and quotes "
              "it word for word. Whether it supports its claim is judged by a reviewer, not yet by a model."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.exit(main())
