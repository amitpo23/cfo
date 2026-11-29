"""One number: Moshko's get_pnl answers from period_payload, the payload behind /pnl.

Same books net as compare_periods, period_payload and the /api/cashflow/period
route. No tax estimate anywhere. Unknown is null with a reason, never 0.
"""
import asyncio
import json
from datetime import date
from decimal import Decimal

import pytest

from cfo.database import SessionLocal
from cfo.models import BankTransaction, Bill, BillStatus, Invoice, InvoiceStatus
from cfo.services.ai_chat_tools import TOOLS
from cfo.services.dashboards.period_compare import period_payload

TODAY = date(2026, 3, 31)


@pytest.fixture(autouse=True)
def _fixed_clock(monkeypatch):
    from cfo.services import moshko_analysis_tools as mod
    monkeypatch.setattr(mod, "_today", lambda: TODAY)


def _run(name, org_id, **kwargs):
    with SessionLocal() as db:
        return asyncio.run(TOOLS[name].fn(db, org_id, **kwargs))


def _seed(org_id):
    with SessionLocal() as db:
        db.add(Invoice(
            organization_id=org_id, invoice_number="OP-1", status=InvoiceStatus.SENT,
            issue_date=date(2026, 1, 5), subtotal=Decimal("1000"), tax=Decimal("180"),
            total=Decimal("1180"), balance=Decimal("1180")))
        db.add(Bill(
            organization_id=org_id, bill_number="OP-B1", status=BillStatus.RECEIVED,
            issue_date=date(2026, 1, 7), subtotal=Decimal("400"), tax=Decimal("0"),
            total=Decimal("400"), balance=Decimal("400")))
        db.add(BankTransaction(
            organization_id=org_id, source="open_finance", external_id="op-in",
            transaction_date=date(2026, 1, 6), amount=Decimal("1180"),
            description="הפקדה", raw_data={"status": "BOOKED"}))
        db.commit()


def _raw(org_id, grain="year", start=date(2026, 1, 1), end=date(2026, 3, 31)):
    with SessionLocal() as db:
        return period_payload(db, org_id, grain=grain, start=start, end=end, as_of=TODAY)


def _amounts(group):
    return {k: v["amount"] for k, v in group.items()}


def test_get_pnl_totals_equal_compare_periods_and_period_payload(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed(org_id)
    pnl = _run("get_pnl", org_id, start="2026-01-01", end="2026-03-31")
    cmp_ = _run("compare_periods", org_id, start="2026-01-01", end="2026-03-31", grain="year")
    raw = _raw(org_id)
    want = {k: raw["totals"]["books"][k]["amount"] for k in ("revenue", "costs", "net")}
    assert want["net"] == 600.0
    assert _amounts(pnl["books"]) == want
    assert _amounts(cmp_["totals"]["books"]) == want
    assert _amounts(pnl["cash"]) == {k: raw["totals"]["cash"][k]["amount"] for k in ("in", "out", "net")}
    assert pnl["source"] == "dashboards.period_compare.period_payload"
    assert pnl["period"]["grain"] == "year"
    assert [p["label"] for p in pnl["books_by_period"]] == [p["label"] for p in raw["periods"]]


def test_get_pnl_equals_the_pnl_screen_route(client, fresh_org):
    owner = fresh_org()
    org_id = owner["org_id"]
    _seed(org_id)
    screen = client.get("/api/cashflow/period", headers=owner["headers"], params={
        "grain": "year", "start": "2026-01-01", "end": "2026-03-31"})
    assert screen.status_code == 200, screen.text
    books = screen.json()["totals"]["books"]
    pnl = _run("get_pnl", org_id, start="2026-01-01", end="2026-03-31")
    for key in ("revenue", "costs", "net"):
        assert pnl["books"][key]["amount"] == books[key]["amount"]


def test_get_pnl_has_no_tax_line_and_no_23_percent_factor(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed(org_id)
    pnl = _run("get_pnl", org_id, start="2026-01-01", end="2026-03-31")

    def keys(node):
        if isinstance(node, dict):
            for k, v in node.items():
                yield k
                yield from keys(v)
        elif isinstance(node, list):
            for item in node:
                yield from keys(item)

    for key in keys(pnl):
        assert "tax" not in key.lower(), key
    assert "0.23" not in json.dumps(pnl)
    # net is books revenue minus costs exactly, not reduced by a rate
    assert pnl["books"]["net"]["amount"] == pnl["books"]["revenue"]["amount"] - pnl["books"]["costs"]["amount"]
    assert "23%" not in TOOLS["get_pnl"].description


def test_get_pnl_withheld_profit_passes_through(fresh_org, monkeypatch):
    from cfo.services.dashboards import period_compare
    monkeypatch.setattr(period_compare, "_unclassified_outflows", lambda *a: {
        "count": 1, "amount": 200.0, "blocks_profit": True, "label_he": "חסר/לסיווג"})
    org_id = fresh_org()["org_id"]
    _seed(org_id)
    pnl = _run("get_pnl", org_id, start="2026-01-01", end="2026-03-31")
    assert pnl["profit_claim"]["allowed"] is False
    assert pnl["books"]["net"]["amount"] is None
    assert pnl["books"]["net"]["missing_label"]
    assert pnl["cash"]["in"]["amount"] == 1180.0  # cash facts stay


def test_get_pnl_empty_books_are_null_with_a_label(fresh_org):
    org_id = fresh_org()["org_id"]
    pnl = _run("get_pnl", org_id)
    for key in ("revenue", "costs", "net"):
        assert pnl["books"][key]["amount"] is None
        assert pnl["books"][key]["missing_label"]
    assert pnl["partial_banner"]


def test_months_is_the_default_and_start_end_override_it(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed(org_id)
    default = _run("get_pnl", org_id)
    assert default["period"] == {"start": "2025-07-01", "end": "2026-03-31", "grain": "quarter"}
    two = _run("get_pnl", org_id, months=2)
    assert two["period"] == {"start": "2026-01-01", "end": "2026-03-31", "grain": "year"}
    assert two["books"]["revenue"]["amount"] == 1000.0  # snapped to the quarter start, January docs included
    over = _run("get_pnl", org_id, months=2, start="2026-01-01", end="2026-01-31")
    assert over["period"]["start"] == "2026-01-01"
    assert over["period"]["end"] == "2026-01-31"
    assert over["books"]["net"]["amount"] == 600.0
    only_start = _run("get_pnl", org_id, start="2026-01-01")
    assert only_start["period"]["end"] == "2026-03-31"
    assert only_start["books"]["revenue"]["amount"] == 1000.0


@pytest.mark.parametrize("kwargs", [
    {"start": "2026-1-1", "end": "2026-03-31"},
    {"start": "2026-02-30", "end": "2026-03-31"},
    {"start": "2026-03-31", "end": "2026-01-01"},
    {"end": "2026-03-31"},
    {"months": 0},
    {"months": -3},
    {"months": "6"},
    {"months": 10_000},
    {"start": "2000-01-01", "end": "2026-03-31"},
])
def test_bad_inputs_are_explicit_errors(fresh_org, kwargs):
    out = _run("get_pnl", fresh_org()["org_id"], **kwargs)
    assert out["error"]
    assert out["provider_calls"] == 0


def test_get_pnl_makes_no_provider_calls(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed(org_id)
    assert _run("get_pnl", org_id, start="2026-01-01", end="2026-03-31")["provider_calls"] == 0


def test_get_pnl_description_points_to_compare_periods():
    desc = TOOLS["get_pnl"].description
    assert "compare_periods" in desc
    assert "/pnl" in desc
    assert "ledger" not in desc


def test_a_lopsided_org_still_carries_the_coverage_warning(fresh_org):
    """The old report told Moshko when income documents lag expenses, so it would not say 'loss'."""
    org_id = fresh_org()["org_id"]
    with SessionLocal() as db:
        db.add(Invoice(organization_id=org_id, invoice_number="L-1", status=InvoiceStatus.SENT,
                       issue_date=date(2026, 1, 5), subtotal=Decimal("20000"), tax=0, total=Decimal("20000"),
                       balance=Decimal("20000")))
        for i in range(40):
            db.add(Bill(organization_id=org_id, bill_number=f"L-B{i}", status=BillStatus.RECEIVED,
                        issue_date=date(2026, 1, 1 + i % 28) if i < 28 else date(2026, 3, i - 27),
                        subtotal=Decimal("500"), tax=0, total=Decimal("500"), balance=Decimal("500")))
        db.commit()
    pnl = _run("get_pnl", org_id, start="2026-01-01", end="2026-03-31")
    assert pnl["coverage"]["balanced"] is False
    assert pnl["coverage"]["warning_he"]


def _seed_months(org_id, months):
    with SessionLocal() as db:
        for i, (y, m) in enumerate(months):
            db.add(Invoice(organization_id=org_id, invoice_number=f"Q-I{i}", status=InvoiceStatus.SENT,
                           issue_date=date(y, m, 5), subtotal=Decimal("1000"), tax=Decimal("180"),
                           total=Decimal("1180"), balance=Decimal("1180")))
            db.add(Bill(organization_id=org_id, bill_number=f"Q-B{i}", status=BillStatus.RECEIVED,
                        issue_date=date(y, m, 7), subtotal=Decimal("400"), tax=0,
                        total=Decimal("400"), balance=Decimal("400")))
        db.commit()


def test_months_snaps_to_quarter_start_so_totals_are_not_null(fresh_org, monkeypatch):
    """Books in every month Jul 2025..Mar 2026 (Jul-Sep included, so no empty quarter):
    the default form must give a number equal to period_payload over the snapped range."""
    from cfo.services import moshko_analysis_tools as mod
    monkeypatch.setattr(mod, "_today", lambda: date(2026, 3, 15))
    org_id = fresh_org()["org_id"]
    _seed_months(org_id, [(2025, 7), (2025, 8), (2025, 9), (2025, 10), (2025, 11), (2025, 12),
                          (2026, 1), (2026, 2), (2026, 3)])
    pnl = _run("get_pnl", org_id, months=6)
    assert pnl["period"] == {"start": "2025-07-01", "end": "2026-03-15", "grain": "quarter"}
    assert pnl["period_note_he"]
    with SessionLocal() as db:
        raw = period_payload(db, org_id, grain="quarter", start=date(2025, 7, 1),
                             end=date(2026, 3, 15), as_of=date(2026, 3, 15))
    for key in ("revenue", "costs", "net"):
        assert pnl["books"][key]["amount"] is not None
        assert pnl["books"][key]["amount"] == raw["totals"]["books"][key]["amount"]
    assert pnl["books"]["net"]["amount"] == 5400.0


def test_months_in_the_same_year_is_one_year_bucket(fresh_org, monkeypatch):
    from cfo.services import moshko_analysis_tools as mod
    monkeypatch.setattr(mod, "_today", lambda: date(2026, 11, 29))
    pnl = _run("get_pnl", fresh_org()["org_id"], months=6)
    assert pnl["period"] == {"start": "2026-04-01", "end": "2026-11-29", "grain": "year"}
    assert len(pnl["books_by_period"]) == 1


def test_explicit_start_end_are_not_snapped(fresh_org):
    pnl = _run("get_pnl", fresh_org()["org_id"], start="2026-02-17", end="2026-03-20")
    assert pnl["period"]["start"] == "2026-02-17"
    assert "period_note_he" not in pnl


_H2_2026 = [(2026, m) for m in range(7, 13)]


def test_empty_current_partial_quarter_is_trimmed_off(fresh_org, monkeypatch):
    """Jan 1-3 stub has no documents: the range ends at the previous quarter's last day."""
    from cfo.services import moshko_analysis_tools as mod
    monkeypatch.setattr(mod, "_today", lambda: date(2027, 1, 3))
    org_id = fresh_org()["org_id"]
    _seed_months(org_id, _H2_2026)
    pnl = _run("get_pnl", org_id, months=6)
    assert pnl["period"] == {"start": "2026-07-01", "end": "2026-12-31", "grain": "quarter"}
    assert "2026-12-31" in pnl["period_note_he"]
    with SessionLocal() as db:
        raw = period_payload(db, org_id, grain="quarter", start=date(2026, 7, 1),
                             end=date(2026, 12, 31), as_of=date(2027, 1, 3))
    for key in ("revenue", "costs", "net"):
        assert pnl["books"][key]["amount"] is not None
        assert pnl["books"][key]["amount"] == raw["totals"]["books"][key]["amount"]
    assert pnl["books"]["net"]["amount"] == 3600.0


def test_partial_quarter_with_only_revenue_is_not_trimmed(fresh_org, monkeypatch):
    """One side present is a real gap, not 'no documents yet'."""
    from cfo.services import moshko_analysis_tools as mod
    monkeypatch.setattr(mod, "_today", lambda: date(2027, 1, 3))
    org_id = fresh_org()["org_id"]
    _seed_months(org_id, _H2_2026)
    with SessionLocal() as db:
        db.add(Invoice(organization_id=org_id, invoice_number="Q-X", status=InvoiceStatus.SENT,
                       issue_date=date(2027, 1, 2), subtotal=Decimal("100"), tax=0,
                       total=Decimal("100"), balance=Decimal("100")))
        db.commit()
    pnl = _run("get_pnl", org_id, months=6)
    assert pnl["period"]["end"] == "2027-01-03"
    assert pnl["books"]["net"]["amount"] is None
    assert pnl["books"]["net"]["missing_label"]


def test_explicit_end_in_an_empty_partial_quarter_is_not_trimmed(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed_months(org_id, _H2_2026)
    pnl = _run("get_pnl", org_id, start="2026-07-01", end="2027-01-03")
    assert pnl["period"]["end"] == "2027-01-03"
    assert "period_note_he" not in pnl


def test_description_states_the_quarter_window_and_no_literal_six_months():
    desc = TOOLS["get_pnl"].description
    assert "רבעון" in desc
    assert "6 החודשים האחרונים" not in desc


def test_basis_says_imported_journal_entries_are_excluded(fresh_org):
    pnl = _run("get_pnl", fresh_org()["org_id"])
    assert "פקודות יומן" in pnl["basis_he"]
