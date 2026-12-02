"""A range total with an empty bucket stays null, and also says what is known.

Owner decision: when one bucket of the range has no documents, the total keeps
``amount=None`` (honest-null, "חסר בחלק מהטווח") and adds ``partial_amount`` —
the sum of the buckets that are known — with the labels of the known and the
missing buckets. Nothing is filled with 0. Synthetic data only.
"""
import asyncio
from datetime import date
from decimal import Decimal

from cfo.database import SessionLocal
from cfo.models import Bill, BillStatus, Invoice, InvoiceStatus
from cfo.services import moshko_analysis_tools
from cfo.services.dashboards.money_screens import withhold_profit
from cfo.services.dashboards.period_compare import compare_period

_YEAR = dict(grain="quarter", start=date(2026, 1, 1), end=date(2026, 12, 31), as_of=date(2026, 12, 31))


def _books(db, org_id, day, revenue, cost):
    db.add(Invoice(
        organization_id=org_id, invoice_number=f"IN-{day.isoformat()}", status=InvoiceStatus.SENT,
        issue_date=day, subtotal=Decimal(revenue), tax=Decimal("0"), total=Decimal(revenue), balance=Decimal(revenue),
    ))
    db.add(Bill(
        organization_id=org_id, bill_number=f"B-{day.isoformat()}", status=BillStatus.RECEIVED,
        issue_date=day, subtotal=Decimal(cost), tax=Decimal("0"), total=Decimal(cost), balance=Decimal(cost),
    ))
    db.commit()


def test_empty_quarter_mid_range_keeps_null_and_reports_the_partial(fresh_org):
    org_id = fresh_org()["org_id"]
    with SessionLocal() as db:
        _books(db, org_id, date(2026, 2, 10), "1000", "400")
        _books(db, org_id, date(2026, 8, 10), "2000", "500")
        _books(db, org_id, date(2026, 11, 10), "3000", "600")
        result = compare_period(db, org_id, None, **_YEAR)

    revenue = result["totals"]["books"]["revenue"]
    assert revenue["amount"] is None
    assert revenue["missing_label"] == "חסר בחלק מהטווח. לא הוזן 0."
    assert revenue["partial_amount"] == 6000
    assert revenue["known_periods"] == ["2026-Q1", "2026-Q3", "2026-Q4"]
    assert revenue["missing_periods"] == ["2026-Q2"]
    assert revenue["partial_label_he"] == "ידוע חלקית: 6,000.00 ₪; חסר: 2026-Q2"
    net = result["totals"]["books"]["net"]
    assert net["amount"] is None
    assert net["partial_amount"] == 6000 - 1500
    assert net["missing_periods"] == ["2026-Q2"]


def test_all_known_range_is_unchanged(fresh_org):
    org_id = fresh_org()["org_id"]
    with SessionLocal() as db:
        for month in (2, 5, 8, 11):
            _books(db, org_id, date(2026, month, 10), "1000", "250")
        result = compare_period(db, org_id, None, **_YEAR)

    revenue = result["totals"]["books"]["revenue"]
    assert revenue["amount"] == 4000
    assert revenue["missing_label"] is None
    assert revenue["partial_amount"] == revenue["amount"]
    assert revenue["missing_periods"] == []
    assert revenue["known_periods"] == ["2026-Q1", "2026-Q2", "2026-Q3", "2026-Q4"]
    assert revenue["partial_label_he"] is None
    assert result["totals"]["books"]["net"]["amount"] == 3000


def test_all_missing_range_has_no_partial(fresh_org):
    org_id = fresh_org()["org_id"]
    with SessionLocal() as db:
        result = compare_period(db, org_id, None, **_YEAR)

    revenue = result["totals"]["books"]["revenue"]
    assert revenue["amount"] is None
    assert revenue["partial_amount"] is None
    assert revenue["known_periods"] == []
    assert revenue["missing_periods"] == ["2026-Q1", "2026-Q2", "2026-Q3", "2026-Q4"]
    assert revenue["partial_label_he"] is None


def test_buckets_not_yet_started_are_neither_known_nor_missing(fresh_org):
    org_id = fresh_org()["org_id"]
    with SessionLocal() as db:
        _books(db, org_id, date(2026, 2, 10), "1000", "400")
        result = compare_period(db, org_id, None, **{**_YEAR, "as_of": date(2026, 5, 1)})

    revenue = result["totals"]["books"]["revenue"]
    assert revenue["missing_periods"] == ["2026-Q2"]
    assert revenue["known_periods"] == ["2026-Q1"]


def test_withheld_profit_also_withholds_the_partial():
    figure = {"amount": None, "missing_label": "חסר בחלק מהטווח. לא הוזן 0.", "partial_amount": 4500.0,
              "known_periods": ["2026-Q1"], "missing_periods": ["2026-Q2"], "partial_label_he": "ידוע חלקית: ..."}
    withheld = withhold_profit(figure, "אי אפשר לטעון רווח.")
    assert withheld["amount"] is None
    assert withheld["partial_amount"] is None
    assert withheld["partial_label_he"] is None
    assert withheld["missing_label"] == "אי אפשר לטעון רווח."


def test_withhold_profit_does_not_add_partial_keys_to_other_figures():
    assert withhold_profit({"amount": 5.0, "missing_label": None}, "r") == {"amount": None, "missing_label": "r"}


def test_moshko_tools_carry_the_partial(fresh_org, monkeypatch):
    org_id = fresh_org()["org_id"]
    monkeypatch.setattr(moshko_analysis_tools, "_today", lambda: date(2026, 12, 31))
    with SessionLocal() as db:
        _books(db, org_id, date(2026, 2, 10), "1000", "400")
        _books(db, org_id, date(2026, 8, 10), "2000", "500")
        compared = asyncio.run(moshko_analysis_tools.compare_periods(
            db, org_id, start="2026-01-01", end="2026-12-31", grain="quarter"))
        pnl = asyncio.run(moshko_analysis_tools.get_pnl(db, org_id, start="2025-10-01", end="2026-09-30"))

    revenue = compared["totals"]["books"]["revenue"]
    assert revenue["amount"] is None
    assert revenue["partial_amount"] == 3000
    assert revenue["missing_periods"] == ["2026-Q2", "2026-Q4"]
    assert revenue["partial_label_he"] == "ידוע חלקית: 3,000.00 ₪; חסר: 2026-Q2, 2026-Q4"
    assert pnl["period"]["grain"] == "quarter"
    assert pnl["books"]["revenue"]["amount"] is None
    assert pnl["books"]["revenue"]["partial_amount"] == 3000
    assert pnl["books"]["revenue"]["missing_periods"] == ["2025-Q4", "2026-Q2"]
    # A bucket figure stays as it was: the partial keys are for range totals only.
    assert "partial_amount" not in compared["periods"][0]["books"]["revenue"]


def test_moshko_totals_without_a_gap_add_no_partial_keys(fresh_org, monkeypatch):
    org_id = fresh_org()["org_id"]
    monkeypatch.setattr(moshko_analysis_tools, "_today", lambda: date(2026, 12, 31))
    with SessionLocal() as db:
        _books(db, org_id, date(2026, 2, 10), "1000", "400")
        compared = asyncio.run(moshko_analysis_tools.compare_periods(
            db, org_id, start="2026-01-01", end="2026-03-31", grain="quarter"))

    assert compared["totals"]["books"]["revenue"] == {"amount": 1000}


def test_the_api_payload_carries_the_partial(client, fresh_org):
    org = fresh_org()
    with SessionLocal() as db:
        _books(db, org["org_id"], date(2025, 2, 10), "1000", "400")
    response = client.get(
        "/api/cashflow/period",
        params={"grain": "quarter", "start": "2025-01-01", "end": "2025-06-30"},
        headers=org["headers"],
    )
    assert response.status_code == 200, response.text
    revenue = response.json()["totals"]["books"]["revenue"]
    assert revenue["amount"] is None
    assert revenue["partial_amount"] == 1000
    assert revenue["missing_periods"] == ["2025-Q2"]
