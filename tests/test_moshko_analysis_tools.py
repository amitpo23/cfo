"""Moshko analysis tools: balance sheet, period comparison, financial ratios.

The tools are thin wrappers over the functions the screens already read
(`build_balance_sheet`, `period_payload`), so Moshko and the screens give the
same number. Unknown stays null with a reason. No provider calls.
"""
import asyncio
from datetime import date
from decimal import Decimal

import pytest

from cfo.database import SessionLocal
from cfo.models import (
    BankTransaction, Bill, BillStatus, Contact, ContactType, Invoice, InvoiceStatus,
)
from cfo.services import ledger_service
from cfo.services.ai_chat_tools import TOOLS
from cfo.services.dashboards.balance_sheet import build_balance_sheet
from cfo.services.dashboards.period_compare import period_payload

TODAY = date(2026, 11, 29)
NEW_TOOLS = ("get_balance_sheet", "compare_periods", "get_financial_ratios")


@pytest.fixture(autouse=True)
def _fixed_clock(monkeypatch):
    from cfo.services import moshko_analysis_tools as mod
    monkeypatch.setattr(mod, "_today", lambda: TODAY)


def _run(name, org_id, **kwargs):
    with SessionLocal() as db:
        return asyncio.run(TOOLS[name].fn(db, org_id, **kwargs))


def _seed_books(org_id):
    with SessionLocal() as db:
        customer = Contact(organization_id=org_id, contact_type=ContactType.CUSTOMER,
                           name="לקוח בדיקה", tax_id="555555550")
        vendor = Contact(organization_id=org_id, contact_type=ContactType.VENDOR,
                         name="ספק בדיקה", tax_id="123456782")
        db.add_all([customer, vendor])
        db.flush()
        db.add(Invoice(
            organization_id=org_id, contact_id=customer.id, invoice_number="AN-1",
            issue_date=date(2026, 1, 15), due_date=date(2026, 2, 15),
            subtotal=Decimal("1000"), tax=Decimal("180"), total=Decimal("1180"),
            paid_amount=0, balance=Decimal("1180"), status=InvoiceStatus.SENT,
        ))
        db.add(Bill(
            organization_id=org_id, vendor_id=vendor.id, bill_number="AN-B1",
            issue_date=date(2026, 1, 10), due_date=date(2026, 2, 10),
            subtotal=Decimal("400"), tax=Decimal("72"), total=Decimal("472"),
            paid_amount=0, balance=Decimal("472"), status=BillStatus.APPROVED,
        ))
        db.commit()
        ledger_service.set_opening_balances(db, org_id, date(2026, 1, 1), [
            {"account": "1200", "debit": 50000, "credit": 0},
            {"account": "3000", "debit": 0, "credit": 50000},
        ])


# ---- registration ---------------------------------------------------------

@pytest.mark.parametrize("name", NEW_TOOLS)
def test_registered_as_read_tools_without_org_input(name):
    tool = TOOLS[name]
    assert tool.category == "read"
    assert tool.office is False
    assert "organization_id" not in tool.input_schema.get("properties", {})
    assert tool.description.strip()


def test_compare_periods_schema_restricts_grain_and_steers_questions():
    tool = TOOLS["compare_periods"]
    assert tool.input_schema["properties"]["grain"]["enum"] == ["month", "quarter", "year"]
    for phrase in ("תקציב", "בנק", "ספרים"):
        assert phrase in tool.description


def test_wrappers_never_touch_a_provider():
    import inspect
    for name in NEW_TOOLS:
        src = inspect.getsource(TOOLS[name].fn)
        for forbidden in ("SumitIntegration", "getdetails", "getpdf", "_make_request", "kpi_service",
                          "generate_profit_loss"):
            assert forbidden not in src


# ---- balance sheet parity -------------------------------------------------

def test_balance_sheet_totals_equal_build_balance_sheet(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed_books(org_id)
    as_of = date(2026, 3, 31)
    with SessionLocal() as db:
        raw = build_balance_sheet(db, org_id, as_of)
    result = _run("get_balance_sheet", org_id, as_of="2026-03-31")
    assert result["provider_calls"] == 0
    assert result["source"]
    assert raw["status"] != "unknown"
    assert result["status"] == raw["status"]
    assert result["balanced"] == raw["balanced"]
    for section in ("assets", "liabilities", "equity"):
        assert result[section]["total"] == raw[section]["total"]
        assert result[section]["status"] == raw[section]["status"]
    assert result["assets"]["total"] is not None
    assert result["liabilities"]["total"] is not None
    assert result["equity"]["total"] is not None
    assert result["as_of"] == raw["as_of"] == "2026-03-31"
    assert result["equity"]["retained_earnings"] == raw["equity"]["retained_earnings"]


def test_balance_sheet_with_no_postings_is_unknown_not_zero(fresh_org):
    org_id = fresh_org()["org_id"]
    result = _run("get_balance_sheet", org_id, as_of="2026-03-31")
    assert result["status"] == "unknown"
    for section in ("assets", "liabilities", "equity"):
        assert result[section]["total"] is None
    assert result["provider_calls"] == 0
    assert result["message"]


def test_balance_sheet_bad_date_is_an_explicit_error(fresh_org):
    org_id = fresh_org()["org_id"]
    result = _run("get_balance_sheet", org_id, as_of="31/03/2026")
    assert "error" in result
    assert "YYYY-MM-DD" in result["error"]


def test_balance_sheet_truncates_lines_and_says_so(fresh_org, monkeypatch):
    from cfo.services import moshko_analysis_tools as mod
    org_id = fresh_org()["org_id"]
    lines = [{"code": str(i), "name": f"כרטיס {i}", "amount": float(i), "mapped": True,
              "reason": None, "source": "x", "source_label": "x", "synced_at": None}
             for i in range(1, 38)]
    fake = {
        "status": "ready", "presentation": "single", "basis": "rezef_books", "basis_label": "ספרים",
        "as_of": "2026-03-31", "synced_at": None, "provider_calls": 0, "balanced": True,
        "message": "m", "disclaimer": "d",
        "assets": {"status": "ready", "total": 703.0, "source": "s", "source_label": "s",
                   "synced_at": None, "lines": lines},
        "liabilities": {"status": "unknown", "total": None, "source": None, "source_label": None,
                        "synced_at": None, "lines": []},
        "equity": {"status": "unknown", "total": None, "source": None, "source_label": None,
                   "synced_at": None, "lines": [], "opening_equity": None, "retained_earnings": None},
        "unclassified": {"label": "ללא סיווג", "amount": None, "row_count": None, "lines": []},
        "unmapped": [], "difference": None, "portal": None, "books": None, "imports": {"x": 1},
    }
    monkeypatch.setattr(mod, "build_balance_sheet", lambda db, org, as_of: fake)
    result = _run("get_balance_sheet", org_id, as_of="2026-03-31")
    assets = result["assets"]
    assert assets["total"] == 703.0
    assert assets["truncated"] is True
    assert assets["omitted_lines"] == 27
    assert len(assets["lines"]) == 10
    assert assets["lines"][0]["amount"] == 37.0  # largest first
    assert "imports" not in result
    assert result["liabilities"]["truncated"] is False


def test_balance_sheet_compared_state_passes_through(fresh_org, monkeypatch):
    from cfo.services import moshko_analysis_tools as mod
    org_id = fresh_org()["org_id"]
    section = {"status": "ready", "total": 10.0, "source": "s", "source_label": "s",
               "synced_at": None, "lines": []}
    side = {"status": "ready", "presentation": "single", "basis": "b", "basis_label": "b",
            "as_of": "2026-03-31", "synced_at": None, "provider_calls": 0, "balanced": True,
            "message": "", "disclaimer": "d", "assets": section, "liabilities": section,
            "equity": {**section, "opening_equity": 1.0, "retained_earnings": 2.0},
            "unclassified": {"amount": None, "row_count": None, "lines": []}, "unmapped": []}
    fake = {"status": "compared", "presentation": "compared", "as_of": None, "synced_at": None,
            "provider_calls": 0, "balanced": None, "message": "שני מקורות",
            "assets": section, "liabilities": section, "equity": section,
            "portal": side, "books": side,
            "difference": {"assets": {"portal": 10.0, "books": 12.0, "gap": -2.0, "flagged": True}},
            "imports": {}}
    monkeypatch.setattr(mod, "build_balance_sheet", lambda db, org, as_of: fake)
    result = _run("get_balance_sheet", org_id, as_of="2026-03-31")
    assert result["status"] == "compared"
    assert result["difference"] == fake["difference"]
    assert result["portal"]["assets"]["total"] == 10.0
    assert result["books"]["assets"]["total"] == 10.0
    assert result["provider_calls"] == 0


# ---- compare_periods ------------------------------------------------------

def _seed_bank(org_id):
    with SessionLocal() as db:
        db.add(BankTransaction(
            organization_id=org_id, source="open_finance", external_id="an-in",
            transaction_date=date(2026, 1, 6), amount=Decimal("1180"),
            description="הפקדה", raw_data={"status": "BOOKED"}))
        db.commit()


def test_compare_periods_figures_equal_period_payload(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed_books(org_id)
    _seed_bank(org_id)
    result = _run("compare_periods", org_id, start="2026-01-01", end="2026-01-31", grain="month")
    with SessionLocal() as db:
        raw = period_payload(db, org_id, grain="month", start=date(2026, 1, 1),
                             end=date(2026, 1, 31), as_of=TODAY)
    assert result["provider_calls"] == 0
    assert result["source"]
    assert result["grain"] == "month"
    assert [p["label"] for p in result["periods"]] == [p["label"] for p in raw["periods"]]
    for side in ("budget", "books"):
        for key in ("revenue", "costs", "net"):
            assert result["totals"][side][key]["amount"] == raw["totals"][side][key]["amount"]
    for key in ("in", "out", "net"):
        assert result["totals"]["bank"][key]["amount"] == raw["totals"]["bank"][key]["amount"]
    for got, want in zip(result["periods"], raw["periods"]):
        assert got["books"]["revenue"]["amount"] == want["books"]["revenue"]["amount"]
        assert got["bank"]["net"]["amount"] == want["bank"]["net"]["amount"]
        assert got["budget"]["net"]["amount"] == want["budget"]["net"]["amount"]
        assert "lines" not in got["bank"]
    assert result["totals"]["books"]["revenue"]["amount"] == 1000.0
    assert result["partial_banner"] == raw["partial_banner"]
    assert result["profit_claim"] == raw["profit_claim"]


def test_compare_periods_passes_a_gap_month_total_as_null(fresh_org):
    """A month with no book documents makes the books total unknown upstream. Passed as-is."""
    org_id = fresh_org()["org_id"]
    _seed_books(org_id)
    result = _run("compare_periods", org_id, start="2026-01-01", end="2026-03-31", grain="month")
    with SessionLocal() as db:
        raw = period_payload(db, org_id, grain="month", start=date(2026, 1, 1),
                             end=date(2026, 3, 31), as_of=TODAY)
    assert result["totals"]["books"]["net"]["amount"] == raw["totals"]["books"]["net"]["amount"]
    assert result["periods"][1]["books"]["revenue"]["missing_label"]


def test_compare_periods_passes_withheld_profit_through(fresh_org, monkeypatch):
    from cfo.services.dashboards import period_compare
    monkeypatch.setattr(period_compare, "_unclassified_outflows", lambda *a: {
        "count": 1, "amount": 200.0, "blocks_profit": True, "label_he": "חסר/לסיווג"})
    org_id = fresh_org()["org_id"]
    _seed_books(org_id)
    _seed_bank(org_id)
    result = _run("compare_periods", org_id, start="2026-01-01", end="2026-01-31", grain="month")
    assert result["profit_claim"]["allowed"] is False
    net = result["totals"]["books"]["net"]
    assert net["amount"] is None
    assert net["missing_label"]
    assert result["periods"][0]["books"]["net"]["amount"] is None
    assert result["totals"]["cash"]["in"]["amount"] == 1180.0  # cash facts stay


@pytest.mark.parametrize("grain", ["day", "week", "decade", None])
def test_compare_periods_rejects_unsupported_grain(fresh_org, grain):
    org_id = fresh_org()["org_id"]
    result = _run("compare_periods", org_id, start="2026-01-01", end="2026-01-31", grain=grain)
    assert "error" in result


def test_compare_periods_caps_the_number_of_buckets(fresh_org):
    org_id = fresh_org()["org_id"]
    result = _run("compare_periods", org_id, start="2020-01-01", end="2026-12-31", grain="month")
    assert "error" in result
    assert "24" in result["error"]
    ok = _run("compare_periods", org_id, start="2025-01-01", end="2026-12-31", grain="month")
    assert "error" not in ok
    assert len(ok["periods"]) == 24


@pytest.mark.parametrize("start,end", [("bad", "2026-01-31"), ("2026-01-01", "31.01.2026"),
                                       ("2026-02-01", "2026-01-01"), (None, "2026-01-31")])
def test_compare_periods_bad_dates_are_explicit_errors(fresh_org, start, end):
    org_id = fresh_org()["org_id"]
    result = _run("compare_periods", org_id, start=start, end=end, grain="month")
    assert "error" in result


# ---- ratios ---------------------------------------------------------------

def test_ratios_derive_only_from_the_two_wrapped_functions(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed_books(org_id)
    result = _run("get_financial_ratios", org_id, as_of="2026-03-31",
                  start="2026-01-01", end="2026-01-31")
    with SessionLocal() as db:
        bs = build_balance_sheet(db, org_id, date(2026, 3, 31))
        pp = period_payload(db, org_id, grain="month", start=date(2026, 1, 1),
                            end=date(2026, 1, 31), as_of=TODAY)
    assert result["provider_calls"] == 0
    assert result["as_of"] == "2026-03-31"
    assert bs["liabilities"]["total"] is not None and bs["equity"]["total"] not in (None, 0)
    assert bs["status"] == "ready" and bs["balanced"] is not False
    assert pp["totals"]["books"]["revenue"]["amount"] and pp["totals"]["books"]["net"]["amount"] is not None
    de = result["ratios"]["debt_to_equity"]
    assert de["numerator"]["amount"] == bs["liabilities"]["total"]
    assert de["denominator"]["amount"] == bs["equity"]["total"]
    assert de["value"] == round(bs["liabilities"]["total"] / bs["equity"]["total"], 4)
    assert de["source"] and de["as_of"] == "2026-03-31"
    nm = result["ratios"]["net_margin"]
    rev = pp["totals"]["books"]["revenue"]["amount"]
    net = pp["totals"]["books"]["net"]["amount"]
    assert nm["numerator"]["amount"] == net and nm["denominator"]["amount"] == rev
    assert nm["value"] == round(net / rev, 4)


def test_current_ratio_and_gross_margin_are_null_with_reason(fresh_org):
    """The balance sheet has no current split and the P&L has no COGS split."""
    org_id = fresh_org()["org_id"]
    _seed_books(org_id)
    result = _run("get_financial_ratios", org_id, as_of="2026-03-31",
                  start="2026-01-01", end="2026-03-31")
    for key in ("current_ratio", "gross_margin"):
        ratio = result["ratios"][key]
        assert ratio["value"] is None
        assert ratio["reason_he"]


def test_ratios_on_an_empty_org_are_null_with_reasons(fresh_org):
    org_id = fresh_org()["org_id"]
    result = _run("get_financial_ratios", org_id, as_of="2026-03-31",
                  start="2026-01-01", end="2026-03-31")
    assert result["ratios"]
    for ratio in result["ratios"].values():
        assert ratio["value"] is None
        assert ratio["reason_he"]
    assert result["balance_sheet_status"] == "unknown"


def test_ratio_is_null_on_a_zero_denominator(fresh_org, monkeypatch):
    from cfo.services import moshko_analysis_tools as mod
    org_id = fresh_org()["org_id"]
    section = lambda total: {"status": "ready", "total": total, "source": "s", "source_label": "s",
                             "synced_at": None, "lines": []}
    fake_bs = {"status": "ready", "as_of": "2026-03-31", "provider_calls": 0, "balanced": True,
               "assets": section(100.0), "liabilities": section(100.0),
               "equity": {**section(0.0), "opening_equity": 0.0, "retained_earnings": 0.0},
               "unclassified": {"amount": None, "row_count": None, "lines": []}, "unmapped": [],
               "message": "", "disclaimer": None, "difference": None}
    monkeypatch.setattr(mod, "build_balance_sheet", lambda db, org, as_of: fake_bs)
    fig = lambda amount: {"amount": amount, "source": "books.local_documents", "as_of": "2026-03-31",
                          "missing_label": None}
    fake_pp = {"grain": "month", "start": "2026-01-01", "end": "2026-03-31", "as_of": "2026-11-29",
               "provider_calls": 0, "periods": [],
               "totals": {"budget": {"revenue": fig(None), "costs": fig(None), "net": fig(None)},
                          "books": {"revenue": fig(0.0), "costs": fig(0.0), "net": fig(0.0)},
                          "bank": {"in": fig(None), "out": fig(None), "net": fig(None)},
                          "cash": {"in": fig(None), "out": fig(None), "net": fig(None)}},
               "partial_banner": {}, "unclassified_outflows": {"count": 0, "amount": None},
               "profit_claim": {"allowed": True, "reason_he": None}}
    monkeypatch.setattr(mod, "period_payload", lambda db, org, **kw: fake_pp)
    result = _run("get_financial_ratios", org_id, as_of="2026-03-31",
                  start="2026-01-01", end="2026-03-31")
    for key in ("debt_to_equity", "net_margin"):
        assert result["ratios"][key]["value"] is None
        assert result["ratios"][key]["value"] != 0
        assert result["ratios"][key]["reason_he"]


def test_net_margin_is_null_when_profit_is_withheld(fresh_org, monkeypatch):
    from cfo.services.dashboards import period_compare
    monkeypatch.setattr(period_compare, "_unclassified_outflows", lambda *a: {
        "count": 2, "amount": 50.0, "blocks_profit": True, "label_he": "חסר/לסיווג"})
    org_id = fresh_org()["org_id"]
    _seed_books(org_id)
    result = _run("get_financial_ratios", org_id, as_of="2026-03-31",
                  start="2026-01-01", end="2026-03-31")
    nm = result["ratios"]["net_margin"]
    assert nm["value"] is None
    assert nm["reason_he"]
    assert result["profit_claim"]["allowed"] is False


def test_ratios_bad_inputs_are_explicit_errors(fresh_org):
    org_id = fresh_org()["org_id"]
    assert "error" in _run("get_financial_ratios", org_id, as_of="x", start="2026-01-01", end="2026-03-31")
    assert "error" in _run("get_financial_ratios", org_id, as_of="2026-03-31", start="2020-01-01",
                           end="2026-12-31", grain="month")


# ---- review fixes ---------------------------------------------------------

def _fake_sheet(status="ready", as_of="2026-03-31", balanced=True, liabilities=100.0, equity=50.0,
                basis="b", message="הודעה"):
    section = lambda total: {"status": "ready", "total": total, "source": "s", "source_label": "s",
                             "synced_at": None, "lines": []}
    return {"status": status, "presentation": "single", "basis": basis, "basis_label": basis,
            "as_of": as_of, "synced_at": None, "provider_calls": 0, "balanced": balanced,
            "message": message, "disclaimer": None, "assets": section(150.0),
            "liabilities": section(liabilities),
            "equity": {**section(equity), "opening_equity": equity, "retained_earnings": 0.0},
            "unclassified": {"amount": None, "row_count": None, "lines": []}, "unmapped": [],
            "difference": None}


def _patch_sheet(monkeypatch, sheet):
    from cfo.services import moshko_analysis_tools as mod
    monkeypatch.setattr(mod, "build_balance_sheet", lambda db, org, as_of: sheet)


def test_portal_only_sheet_keeps_its_own_date_and_says_so(fresh_org, monkeypatch):
    org_id = fresh_org()["org_id"]
    _patch_sheet(monkeypatch, _fake_sheet(as_of="2026-02-28", basis="sumit_portal_export"))
    result = _run("get_balance_sheet", org_id, as_of="2026-03-31")
    assert result["as_of"] == "2026-02-28"
    assert result["requested_as_of"] == "2026-03-31"
    assert "2026-02-28" in result["as_of_note_he"]
    ratios = _run("get_financial_ratios", org_id, as_of="2026-03-31",
                  start="2026-01-01", end="2026-01-31")
    assert ratios["requested_as_of"] == "2026-03-31"
    assert ratios["balance_sheet_as_of"] == "2026-02-28"
    assert ratios["ratios"]["debt_to_equity"]["as_of"] == "2026-02-28"
    assert "2026-02-28" in ratios["as_of_note_he"]


def test_unknown_sheet_backfills_the_requested_date_only(fresh_org):
    org_id = fresh_org()["org_id"]
    result = _run("get_balance_sheet", org_id, as_of="2026-03-31")
    assert result["status"] == "unknown"
    assert result["as_of"] == "2026-03-31"
    assert "as_of_note_he" not in result


def test_debt_to_equity_is_null_on_a_partial_sheet(fresh_org, monkeypatch):
    org_id = fresh_org()["org_id"]
    _patch_sheet(monkeypatch, _fake_sheet(status="partial", message="חלק מהמאזן לא ידוע."))
    de = _run("get_financial_ratios", org_id, as_of="2026-03-31",
              start="2026-01-01", end="2026-01-31")["ratios"]["debt_to_equity"]
    assert de["value"] is None
    assert "חלק מהמאזן לא ידוע" in de["reason_he"]


def test_debt_to_equity_is_null_on_an_unbalanced_sheet(fresh_org, monkeypatch):
    org_id = fresh_org()["org_id"]
    _patch_sheet(monkeypatch, _fake_sheet(balanced=False))
    de = _run("get_financial_ratios", org_id, as_of="2026-03-31",
              start="2026-01-01", end="2026-01-31")["ratios"]["debt_to_equity"]
    assert de["value"] is None and de["reason_he"]


def test_negative_equity_gives_null_with_inputs_kept(fresh_org, monkeypatch):
    org_id = fresh_org()["org_id"]
    _patch_sheet(monkeypatch, _fake_sheet(equity=-40.0))
    de = _run("get_financial_ratios", org_id, as_of="2026-03-31",
              start="2026-01-01", end="2026-01-31")["ratios"]["debt_to_equity"]
    assert de["value"] is None
    assert de["reason_he"] == "ההון העצמי שלילי — יחס חוב להון אינו בר-פירוש"
    assert de["numerator"]["amount"] == 100.0
    assert de["denominator"]["amount"] == -40.0


def test_negative_liabilities_give_null_with_inputs_kept(fresh_org, monkeypatch):
    org_id = fresh_org()["org_id"]
    _patch_sheet(monkeypatch, _fake_sheet(liabilities=-1000.0, equity=1500.0))
    de = _run("get_financial_ratios", org_id, as_of="2026-03-31",
              start="2026-01-01", end="2026-01-31")["ratios"]["debt_to_equity"]
    assert de["value"] is None
    assert de["reason_he"] == "סך ההתחייבויות שלילי (יתרת חובה) — יחס חוב להון אינו בר-פירוש"
    assert de["numerator"]["amount"] == -1000.0
    assert de["denominator"]["amount"] == 1500.0


def test_unbalanced_sheet_reason_names_the_imbalance(fresh_org, monkeypatch):
    org_id = fresh_org()["org_id"]
    _patch_sheet(monkeypatch, _fake_sheet(balanced=False, message="ייצוא שהועלה מפורטל SUMIT."))
    de = _run("get_financial_ratios", org_id, as_of="2026-03-31",
              start="2026-01-01", end="2026-01-31")["ratios"]["debt_to_equity"]
    assert de["value"] is None
    assert de["reason_he"] == "המאזן אינו מאוזן ולכן אי אפשר להסתמך על היחס."


def test_books_with_a_debit_balance_liability_give_null_not_a_negative_ratio(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed_books(org_id)
    with SessionLocal() as db:
        ledger_service.set_opening_balances(db, org_id, date(2026, 1, 1), [
            {"account": "1200", "debit": 50000, "credit": 0},
            {"account": "2100", "debit": 3000, "credit": 0},
            {"account": "3000", "debit": 0, "credit": 53000},
        ])
        bs = build_balance_sheet(db, org_id, date(2026, 3, 31))
    assert bs["status"] == "ready" and bs["balanced"] is True
    assert bs["liabilities"]["total"] < 0 < bs["equity"]["total"]
    de = _run("get_financial_ratios", org_id, as_of="2026-03-31",
              start="2026-01-01", end="2026-01-31")["ratios"]["debt_to_equity"]
    assert de["value"] is None
    assert "שלילי" in de["reason_he"]


def test_credit_nature_sections_are_positive_and_give_a_positive_ratio(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed_books(org_id)
    with SessionLocal() as db:
        bs = build_balance_sheet(db, org_id, date(2026, 3, 31))
    assert bs["liabilities"]["total"] > 0 and bs["equity"]["total"] > 0
    de = _run("get_financial_ratios", org_id, as_of="2026-03-31",
              start="2026-01-01", end="2026-01-31")["ratios"]["debt_to_equity"]
    assert de["value"] > 0


def test_a_model_supplied_today_is_ignored(fresh_org):
    org_id = fresh_org()["org_id"]
    result = _run("compare_periods", org_id, start="2026-01-01", end="2026-01-31",
                  grain="month", _today=date(2020, 1, 1))
    assert result["as_of"] == TODAY.isoformat()


@pytest.mark.parametrize("value", ["20260331", "2026-3-31", "2026-03-31T00:00", " 2026-03-31"])
def test_compact_and_loose_date_forms_are_rejected(fresh_org, value):
    org_id = fresh_org()["org_id"]
    assert "error" in _run("get_balance_sheet", org_id, as_of=value)
    assert "error" in _run("compare_periods", org_id, start=value, end="2026-03-31", grain="month")


@pytest.mark.parametrize("grain", ["month", "quarter", "year"])
def test_overflow_dates_return_a_clean_error(fresh_org, grain):
    org_id = fresh_org()["org_id"]
    result = _run("compare_periods", org_id, start="9999-01-01", end="9999-12-31", grain=grain)
    assert "error" in result or len(result["periods"]) <= 24
    far = _run("compare_periods", org_id, start="0001-01-01", end="9999-12-31", grain=grain)
    assert "error" in far


def test_ratios_start_after_defaulted_end_has_a_specific_error(fresh_org):
    org_id = fresh_org()["org_id"]
    result = _run("get_financial_ratios", org_id, as_of="2026-03-31", start="2026-06-01")
    assert "error" in result
    assert "as_of" in result["error"]


def test_omitted_sections_name_the_dropped_detail(fresh_org):
    org_id = fresh_org()["org_id"]
    result = _run("compare_periods", org_id, start="2026-01-01", end="2026-01-31", grain="month")
    omitted = " ".join(result["omitted_sections"])
    for part in ("budget.ahead", "source", "as_of"):
        assert part in omitted


# ---- default grain --------------------------------------------------------

def _seed_march_docs(org_id):
    with SessionLocal() as db:
        db.add(Invoice(
            organization_id=org_id, invoice_number="AN-3",
            issue_date=date(2026, 3, 10), due_date=date(2026, 4, 10),
            subtotal=Decimal("500"), tax=Decimal("90"), total=Decimal("590"),
            paid_amount=0, balance=Decimal("590"), status=InvoiceStatus.SENT))
        db.add(Bill(
            organization_id=org_id, bill_number="AN-B3",
            issue_date=date(2026, 3, 12), due_date=date(2026, 4, 12),
            subtotal=Decimal("100"), tax=Decimal("18"), total=Decimal("118"),
            paid_amount=0, balance=Decimal("118"), status=BillStatus.APPROVED))
        db.commit()


def test_default_grain_is_year_within_one_calendar_year(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed_books(org_id)       # January
    _seed_march_docs(org_id)  # March, nothing in February
    result = _run("get_financial_ratios", org_id, as_of="2026-03-31",
                  start="2026-01-01", end="2026-03-31")
    with SessionLocal() as db:
        pp = period_payload(db, org_id, grain="year", start=date(2026, 1, 1),
                            end=date(2026, 3, 31), as_of=TODAY)
    books = pp["totals"]["books"]
    assert result["period"]["grain"] == "year"
    nm = result["ratios"]["net_margin"]
    assert books["net"]["amount"] is not None
    assert nm["value"] == round(books["net"]["amount"] / books["revenue"]["amount"], 4)


def test_default_grain_is_quarter_across_calendar_years(fresh_org):
    org_id = fresh_org()["org_id"]
    result = _run("get_financial_ratios", org_id, as_of="2026-03-31",
                  start="2025-10-01", end="2026-03-31")
    assert result["period"]["grain"] == "quarter"


def test_explicit_month_grain_stays_null_with_the_upstream_reason(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed_books(org_id)
    _seed_march_docs(org_id)
    result = _run("get_financial_ratios", org_id, as_of="2026-03-31",
                  start="2026-01-01", end="2026-03-31", grain="month")
    assert result["period"]["grain"] == "month"
    nm = result["ratios"]["net_margin"]
    assert nm["value"] is None
    assert nm["reason_he"]


def test_ratios_description_says_which_ratios_can_have_numbers():
    description = TOOLS["get_financial_ratios"].description
    assert "current_ratio" in description and "gross_margin" in description
    assert "חוב להון" in description and "שולי רווח נקי" in description
