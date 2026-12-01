"""Rules baseline (architecture 0): offline, deterministic, no model."""

from __future__ import annotations

from pathlib import Path

import pytest

from clearance import baseline as B
from clearance.engine import run
from clearance.pack import load_pack
from evals.metrics import score_case

PACK_DIR = Path(__file__).resolve().parent.parent / "domains" / "commercial-policy"


@pytest.fixture(scope="module")
def pack():
    return load_pack(PACK_DIR)


def test_stem_joins_word_forms():
    assert B.stem("surcharge") == B.stem("surcharges") == B.stem("surcharged")
    assert B.stem("fees") == "fee"


@pytest.mark.parametrize("sentence, expected", [
    ("The total discount may not exceed 40% of the retail price.", [("cap", -B.INF, 40.0, "%")]),
    ("Rates between 15% and 35% need the Supply Lead.", [("scope", 15.0, 35.0, "%")]),
    ("Rates outside 15% to 35%: Commercial Committee.", [("outside", 15.0, 35.0, "%")]),
    ("Suppliers with more than 12 months on the platform.", [("scope", 12.0, B.INF, "month")]),
    ("Balances below 50 EUR are not paid out.", [("scope", -B.INF, 50.0, "EUR")]),
])
def test_ranges(sentence, expected):
    assert B.ranges(sentence) == expected


def test_quantities_read_words_and_convert_years():
    assert B.quantities("It joined two years ago and asks for 5% off") == [(24.0, "month"), (5.0, "%")]


@pytest.mark.parametrize("clause, ask, expected", [
    # A broken cap forbids, a respected one permits.
    ("The total discount may not exceed 40% of the retail price.", "a 50% discount", "prohibit"),
    ("The total discount may not exceed 40% of the retail price.", "a 10% discount", "permit"),
    # A prohibition scoped to a range applies only inside it.
    ("Balances below 50 EUR are not paid out.", "release a 30 EUR balance", "prohibit"),
    ("Balances below 50 EUR are not paid out.", "release a 80 EUR balance", "permit"),
    # A permission that does not cover the request leaves it ineligible.
    ("Early payouts may be offered to suppliers with more than 12 months on the platform.",
     "a supplier that joined 5 months ago", "ineligible"),
    # Unless the same clause offers an approval path for larger amounts.
    ("Customer service may grant a goodwill refund of up to 100 EUR per booking. "
     "Larger amounts require approval by the Customer Service Lead.", "a 150 EUR refund", "condition"),
    ("Customer service may grant a goodwill refund of up to 100 EUR per booking. "
     "Larger amounts require approval by the Customer Service Lead.", "a 60 EUR refund", "permit"),
    # "must be between" is a limit, not an approval.
    ("Markups on net-rate products must be between 10% and 30% of the supplier net rate.", "a 15% markup", "permit"),
    ("Markups on net-rate products must be between 10% and 30% of the supplier net rate.", "a 45% markup", "prohibit"),
    # Without numbers, the wording decides; "without approval" is not a condition.
    ("Gift cards may not be sold through the reseller channel.", "sell gift cards", "prohibit"),
    ("Any new fee requires approval by Legal and Finance.", "a new fee", "condition"),
    ("Agents may do this without further approval.", "do this", "permit"),
])
def test_effect(clause, ask, expected):
    assert B.effect(clause, ask)[0] == expected


def test_glossary_writes_the_corpus_term_next_to_the_phrase():
    assert B.expand("Run a 50% off campaign", {"off": "discount"}) == "Run a 50% off discount campaign"


def test_unknown_request_escalates_without_citations(pack):
    d = B.decide(pack, "Paint the office walls green.")
    assert d.verdict == "escalate" and d.escalation_reason in ("missing_rule", "out_of_scope")
    assert d.citations == []


def test_broken_cap_blocks_and_cites_the_clause(pack):
    d = B.decide(pack, "Run a 50% off campaign on all river cruises.")
    assert d.verdict == "blocked"
    assert ("discounts-and-promotions", "3.2") in {(c.doc_id, c.section) for c in d.citations}


def test_approval_matrix_routes_by_amount(pack):
    d = B.decide(pack, "Raise the affiliate commission to 12% for a high-traffic travel blog.")
    assert d.verdict == "clear_with_conditions"
    assert any("Commercial Committee" in c.text for c in d.conditions)


def test_every_citation_is_a_verbatim_current_clause(pack):
    """The baseline's citations are valid by construction, on every labelled case."""
    for case in pack.cases("dev") + pack.cases("holdout"):
        d = B.decide(pack, case["request"], case.get("context", ""))
        score = score_case(case, d, pack)
        assert score.citations_valid == score.citations_total == score.quotes_verbatim, case["id"]
        assert score.claims_unsupported == 0, case["id"]


def test_engine_runs_the_baseline_without_a_model(pack):
    result = run(pack, None, "0", "Offer free cancellation up to 24 hours before the activity.")
    assert result.error is None and result.decision.verdict == "clear"
    assert result.completion.input_tokens == 0
