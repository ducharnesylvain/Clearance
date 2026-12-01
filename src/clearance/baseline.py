"""Architecture 0: a rules baseline that uses no language model.

It answers one question for the eval: how much does a model add over a
transparent, deterministic system built from the same documents?

How it decides:
1. Rank the clauses of current documents against the request with BM25.
2. No clause scores high enough: escalate (out of scope if most request words
   are unknown to the corpus, missing rule otherwise).
3. Read the effect of each relevant clause from its wording: a prohibition, a
   condition (approval, consent, "only if") or a permission. A numeric limit in
   the clause ("may not exceed 40%") is checked against the numbers in the request.
4. Sweep the best document and the approval documents named in pack.yaml for any
   other numeric limit that bites on the request's numbers.
5. The two best clauses come from different documents, score almost the same and
   disagree: escalate as conflicting rules. Otherwise: blocked if the best clause
   forbids or a numeric limit is broken, allowed with conditions if any clause sets
   one, clear otherwise.

Every claim quotes a whole clause word for word, so citations are always valid.
The thresholds were tuned on the dev split only (docs/decisions.md).
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from .pack import CLAUSE, Pack
from .schema import Citation, Claim, Decision, Question, Risk

# Thresholds, tuned on the dev split only.
MIN_SCORE = 6.0        # below this best BM25 score, no rule covers the request
MIN_COVERAGE = 0.5     # share of request words the corpus knows; below it, out of scope
RELEVANT_RATIO = 0.8   # a clause is relevant if it scores at least this share of the best
CONFLICT_RATIO = 0.95  # both sides of a conflict must score at least this share of the best
MAX_RELEVANT = 3

STOP = set("""a an and are as at be been by can do does for from has have how if in into is it its
let more not of on or our over per should so than that the their them then there these they this
those to under up was we what when where which who will with would all any each new us you your
""".split())

WORD = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")
PROHIBIT = re.compile(r"\b(may not|must not|cannot|can not|not allowed|not permitted|prohibited|never|"
                      r"does not|do not|are not|is not|no longer)\b", re.I)
CONDITION = re.compile(r"\b(requires?|required|approval|approved by|only if|only with|only when|unless|"
                       r"subject to|written consent|must be|sign-off|signed off)\b", re.I)
NOT_A_CONDITION = re.compile(r"\bwithout (?:further |prior |any )?approval\b", re.I)

# Numeric limits. A quantity is a number with a unit the request can share.
_Q = r"(\d+(?:\.\d+)?)\s*(%|percent\b|eur\b|days?\b|weeks?\b|months?\b|years?\b)"
_RANGE = re.compile(r"(outside\s+(?:of\s+)?)?(?:between\s+|from\s+)?(\d+(?:\.\d+)?)\s*(%|eur\b)?\s+(?:and|to)\s+" + _Q, re.I)
_CAP = re.compile(r"(?:capped at|not exceed|no more than|at most|maximum of|a maximum of)\s+" + _Q, re.I)
_ABOVE = re.compile(r"(?:more than|above|over|at least|minimum of)\s+" + _Q, re.I)
_BELOW = re.compile(r"(?:below|under|less than|up to)\s+" + _Q, re.I)
_ANY = re.compile(_Q, re.I)
_BOUND = re.compile(r"\b(?:must|shall) (?:be|stay|remain) (?:between|within|from)\b", re.I)
_WORDS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
_UNIT_WORDS = {"%", "eur", "percent", "day", "days", "week", "weeks", "month", "months", "year", "years"}
_SENTENCE = re.compile(r"(?<=[.!?])\s+")
INF = float("inf")


def _unit(u: str) -> str:
    u = u.lower().rstrip("s")
    return {"percent": "%", "eur": "EUR", "week": "day", "year": "month"}.get(u, u)


def _value(v: str, u: str) -> float:
    u = u.lower().rstrip("s")
    return float(v) * {"week": 7, "year": 12}.get(u, 1)


def quantities(text: str) -> list[tuple[float, str]]:
    text = re.sub(r"\b(" + "|".join(_WORDS) + r")\b", lambda m: _WORDS[m.group(1).lower()], text, flags=re.I)
    return [(_value(v, u), _unit(u)) for v, u in _ANY.findall(text)]


def ranges(sentence: str) -> list[tuple[str, float, float, str]]:
    """(kind, low, high, unit) for each limit in a sentence. kind: cap, scope or outside."""
    out, rest = [], sentence
    for outside, lo, u1, hi, u2 in _RANGE.findall(rest):
        out.append(("outside" if outside else "scope", _value(lo, u1 or u2), _value(hi, u2), _unit(u2)))
    rest = _RANGE.sub(" ", rest)
    out += [("cap", -INF, _value(v, u), _unit(u)) for v, u in _CAP.findall(rest)]
    rest = _CAP.sub(" ", rest)
    out += [("scope", _value(v, u), INF, _unit(u)) for v, u in _ABOVE.findall(rest)]
    out += [("scope", -INF, _value(v, u), _unit(u)) for v, u in _BELOW.findall(rest)]
    return out


def modality(text: str) -> str:
    text = NOT_A_CONDITION.sub(" ", text)
    if CONDITION.search(text):
        return "condition"
    if PROHIBIT.search(text):
        return "prohibit"
    return "permit"


def effect(clause: str, request: str) -> tuple[str, frozenset[str]]:
    """prohibit, condition or permit for this request, read from the clause wording and its numeric limits.

    A sentence with a limit in the request's unit is judged on the request's numbers: a broken cap forbids;
    inside a scope the sentence applies as worded; outside it, a prohibition or condition does not apply and
    a permission does not cover the request. Sentences without a matching limit are judged on wording alone,
    unless another sentence of the clause already matched the request's numbers.
    """
    asked = quantities(request)
    outcomes, units = [], set()
    for sentence in _SENTENCE.split(clause):
        for kind, lo, hi, unit in ranges(sentence):
            values = [v for v, u in asked if u == unit]
            if not values:
                continue
            units.add(unit)
            inside = any(lo <= v <= hi for v in values) if kind != "outside" else any(v < lo or v > hi for v in values)
            mode = modality(sentence)
            if kind == "scope" and _BOUND.search(sentence):
                kind, mode = "cap", "permit"  # "must be between 10% and 30%" is a limit, not an approval
            if kind == "cap":
                ok = all(lo <= v <= hi for v in values)
                outcomes.append("prohibit" if not ok else mode if mode != "prohibit" else "permit")
            elif inside:
                outcomes.append(mode)
            else:
                outcomes.append({"prohibit": "permit", "condition": "permit", "permit": "ineligible"}[mode])
    units = frozenset(units)
    if not units:
        return modality(clause), units
    if "prohibit" in outcomes:
        return "prohibit", units
    if "condition" in outcomes:
        return "condition", units
    if "ineligible" in outcomes:
        # Not covered by the permission: another sentence may offer a path ("larger amounts require approval").
        return ("condition" if modality(clause) == "condition" else "ineligible"), units
    return "permit", units


def stem(word: str) -> str:
    """Light suffix stripping so that "surcharge", "surcharges" and "surcharged" meet."""
    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        word = word[:-1]
    for suffix in ("ation", "ing", "ed", "e"):
        if word.endswith(suffix) and len(word) > len(suffix) + 3:
            return word[: -len(suffix)]
    return word


def tokens(text: str) -> list[str]:
    return [stem(w) for w in WORD.findall(text.lower()) if w not in STOP]


@dataclass(frozen=True)
class Clause:
    doc_id: str
    version: str
    section: str
    text: str
    heading: str


def current_clauses(pack: Pack) -> list[Clause]:
    """Every clause of a current document, with its document title and section heading."""
    out = []
    for doc in pack.documents:
        if not doc.is_current:
            continue
        heading = ""
        for line in doc.body.splitlines():
            line = line.strip()
            if line.startswith("## "):
                heading = re.sub(r"^\d+\.\s*", "", line[3:])
            elif m := CLAUSE.match(line):
                out.append(Clause(doc.doc_id, doc.version, m.group(1), m.group(2), f"{doc.title} {heading}"))
    return out


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.2, b: float = 0.75):
        self.docs, self.k1, self.b = [Counter(d) for d in docs], k1, b
        self.lengths = [len(d) for d in docs]
        self.avg = sum(self.lengths) / len(docs)
        df = Counter(t for d in self.docs for t in d)
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def score(self, query: list[str], i: int) -> float:
        d, length = self.docs[i], self.lengths[i]
        total = 0.0
        for t in set(query):
            if t in d:
                tf = d[t]
                total += self.idf[t] * tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * length / self.avg))
        return total


def expand(text: str, glossary: dict[str, str]) -> str:
    """Write the corpus term right after every glossary phrase found in the request ("50% off" -> "50% off discount")."""
    for phrase, target in glossary.items():
        text = re.sub(rf"\b({re.escape(phrase)})\b", rf"\1 {target}", text, flags=re.I)
    return text


@dataclass
class Row:
    score: float
    clause: Clause
    effect: str
    units: frozenset[str]  # units of the request's numbers this clause was judged on

    @property
    def numeric(self) -> bool:
        return bool(self.units)


def decide(pack: Pack, request: str, context: str = "", clauses: list[Clause] | None = None,
           index: BM25 | None = None) -> Decision:
    clauses = clauses if clauses is not None else current_clauses(pack)
    index = index or BM25([tokens(f"{c.heading} {c.text}") for c in clauses])
    text = f"{request} {context}"
    expanded = expand(text, pack.config.get("glossary") or {})
    query = tokens(expanded)
    approval_docs = set(pack.config.get("approval_documents") or [])
    scores = [index.score(query, i) for i in range(len(clauses))]
    order = sorted(range(len(clauses)), key=lambda i: -scores[i])
    best = scores[order[0]] if order else 0.0

    if best < MIN_SCORE:
        vocab = set(index.idf)
        coverage = sum(t in vocab for t in query) / len(query) if query else 0.0
        reason = "out_of_scope" if coverage < MIN_COVERAGE else "missing_rule"
        return Decision(
            verdict="escalate", escalation_reason=reason, confidence=round(min(best / MIN_SCORE, 1.0) * 0.5, 2),
            summary=("No current rule covers this request." if reason == "missing_rule"
                     else "This request is outside what the rules describe."),
            open_questions=[Question(text="Which owner should decide this, and should a rule be written for it?")])

    def judge(c: Clause) -> tuple[str, frozenset[str]]:
        found, units = effect(c.text, text)
        if units and c.doc_id in approval_docs and _routes_to_owner(c.text):
            # "<range>: <owner>" rows: inside the range routes to the owner, outside it says nothing.
            found = {"permit": "condition", "ineligible": "permit"}.get(found, found)
        return found, units

    rows = [Row(scores[i], clauses[i], *judge(clauses[i]))
            for i in order[:MAX_RELEVANT] if scores[i] >= RELEVANT_RATIO * best]
    seen = {(r.clause.doc_id, r.clause.section) for r in rows}
    # Limit sweep: in the documents that matter, every numeric limit that bites on the request's numbers.
    # Approval documents (pack.yaml) are always swept: they route decisions by amount.
    top_docs = {rows[0].clause.doc_id} | approval_docs
    for i in order:
        c = clauses[i]
        if c.doc_id not in top_docs or (c.doc_id, c.section) in seen or scores[i] <= 0:
            continue
        found, units = judge(c)
        if not units or not same_subject(c.text, expanded):
            continue
        if found != "permit":
            rows.append(Row(scores[i], c, found, units))
            seen.add((c.doc_id, c.section))

    citations = [Citation(id=f"C{i}", doc_id=r.clause.doc_id, version=r.clause.version, section=r.clause.section,
                          quote=r.clause.text) for i, r in enumerate(rows, 1)]
    cid = {(r.clause.doc_id, r.clause.section): f"C{i}" for i, r in enumerate(rows, 1)}
    ref = lambda r: [cid[(r.clause.doc_id, r.clause.section)]]  # noqa: E731
    confidence = round(min(0.95, 0.5 + 0.03 * best), 2)

    first, second = rows[0], (rows[1] if len(rows) > 1 else None)
    if (second and second.score >= CONFLICT_RATIO * best and first.clause.doc_id != second.clause.doc_id
            and (first.effect == "prohibit") != (second.effect == "prohibit")):
        return Decision(
            verdict="escalate", escalation_reason="conflicting_rules", confidence=round(confidence * 0.6, 2),
            summary="Two current rules point in opposite directions for this request.",
            risks=[Risk(text=r.clause.text, severity="high", citations=ref(r)) for r in (first, second)],
            citations=citations, open_questions=[Question(text="Which rule should take precedence here?")])

    # The best clause decides; any other clause can block only through a broken numeric limit.
    conditions = [r for r in rows if r.effect == "condition"]
    # A permission whose range does not cover the request blocks, unless a rule of the same document
    # offers an approval path for the same quantity ("rates above 8% require approval").
    def rescued(r: Row) -> bool:
        return any(c.clause.doc_id == r.clause.doc_id and c.units & r.units for c in conditions)
    blockers = [r for r in rows if (r.effect == "prohibit" and (r is first or r.numeric))
                or (r.effect == "ineligible" and not rescued(r))]
    if blockers:
        return Decision(verdict="blocked", summary="A current rule forbids this change.", confidence=confidence,
                        citations=citations,
                        risks=[Risk(text=r.clause.text, severity="high", citations=ref(r)) for r in blockers])
    if conditions:
        return Decision(verdict="clear_with_conditions", summary="Allowed if the conditions below are met.",
                        confidence=confidence, citations=citations,
                        conditions=[Claim(text=r.clause.text, citations=ref(r)) for r in conditions])
    return Decision(verdict="clear", summary="Allowed by the current rules.", confidence=confidence,
                    citations=citations)


def _around_quantities(text: str, width: int) -> set[str]:
    words = re.findall(r"[a-z0-9%]+", text.lower())
    near: set[str] = set()
    for i, w in enumerate(words):
        if w.endswith("%") or w in _UNIT_WORDS:
            near |= {stem(x) for x in words[max(0, i - width): i + width + 1] if x not in STOP and not x[0].isdigit()}
    return near - _UNIT_WORDS


def same_subject(clause: str, request: str) -> bool:
    """A limit applies only if its sentence talks about the same thing as the words around the request's number."""
    limit_words = {stem(w) for sent in _SENTENCE.split(clause) if _ANY.search(sent)
                   for w in re.findall(r"[a-z]+", sent.lower()) if w not in STOP}
    return bool(limit_words & _around_quantities(request, 3))


def _routes_to_owner(text: str) -> bool:
    """Approval-matrix rows read "<range>: <owner>"."""
    return ":" in text
