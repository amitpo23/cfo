"""אין "הערכת מס 23%" בדוחות — honest-null.

רו"ה גזר עד כה `tax_expense = max(0, net_before_tax * 0.23)` ו"רווח נקי" אחרי-מס
ממנו, וכל הצרכנים (P&L API, KPI, דשבורד מנהלים, דוח לבנק, Excel, השוואה שנתית)
הציגו את המספר המומצא כאילו היה נתון. מס לא חושב → None ו-'מס לא חושב'.

נתונים סינתטיים: הכנסה נטו 10,000, הוצאות נטו 6,000 → רווח לפני מס 4,000.
23% מזה = 920, ו"אחרי מס" = 3,080 (מרווח 30.8%). אף אחד מהם אסור שיופיע.
"""
import io
import json
from datetime import date

import pytest

from cfo.services.financial_reports_service import FinancialReportsService

PRETAX = 4000.0
TAX_23 = 920.0
AFTER_TAX_23 = 3080.0
ESTIMATE_VALUES = {TAX_23, AFTER_TAX_23, 30.8}


@pytest.fixture
def books(fresh_org):
    from cfo.database import SessionLocal
    from cfo.models import (
        Bill, BillStatus, Contact, ContactType, Invoice, InvoiceStatus,
    )

    org = fresh_org()
    org_id = org["org_id"]
    today = date.today()
    db = SessionLocal()
    try:
        cust = Contact(organization_id=org_id, contact_type=ContactType.CUSTOMER, name="לקוח סינתטי")
        vend = Contact(organization_id=org_id, contact_type=ContactType.VENDOR, name="ספק סינתטי")
        db.add_all([cust, vend])
        db.flush()
        db.add_all([
            Invoice(organization_id=org_id, contact_id=cust.id, invoice_number="NT-INV-1",
                    issue_date=today, due_date=today,
                    subtotal=10000, tax=1800, total=11800,
                    paid_amount=0, balance=11800, status=InvoiceStatus.SENT),
            Bill(organization_id=org_id, vendor_id=vend.id, bill_number="NT-BILL-1",
                 issue_date=today, due_date=today,
                 subtotal=6000, tax=1080, total=7080,
                 paid_amount=0, balance=7080, status=BillStatus.APPROVED),
        ])
        db.commit()
        return {**org, "db_factory": SessionLocal, "today": today}
    finally:
        db.close()


def _numbers(obj):
    """כל הערכים המספריים במבנה מקונן (לבדיקת היעדר ערך נגזר-23%)."""
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        yield round(float(obj), 2)
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _numbers(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _numbers(v)


def _assert_no_estimate(obj):
    found = ESTIMATE_VALUES & set(_numbers(obj))
    assert not found, f"0.23-derived value leaked: {found}"


def _pl(books):
    db = books["db_factory"]()
    try:
        return FinancialReportsService(db).generate_profit_loss(
            books["org_id"], books["today"].replace(day=1), books["today"],
            compare_previous=False,
        )
    finally:
        db.close()


def test_pl_tax_and_after_tax_profit_are_none(books):
    pl = _pl(books)
    assert pl.net_income_before_tax == PRETAX
    assert pl.tax_expense is None
    assert pl.net_income is None
    assert pl.net_margin is None
    assert pl.tax_note_he == "מס לא חושב"
    data = pl.to_dict()
    json.dumps(data)  # JSON-safe (None → null)
    _assert_no_estimate(data)


def test_pl_api_returns_null_tax(client, books):
    today = books["today"]
    r = client.get("/api/reports/profit-loss", headers=books["headers"], params={
        "start_date": today.replace(day=1).isoformat(), "end_date": today.isoformat(),
        "compare_previous": False,
    })
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["tax_expense"] is None and body["net_income"] is None
    assert body["net_income_before_tax"] == PRETAX
    _assert_no_estimate(body)


def test_summary_api_has_no_after_tax_estimate(client, books):
    r = client.get("/api/reports/summary", headers=books["headers"])
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["monthly"]["net_income"] is None
    assert body["monthly"]["net_income_before_tax"] == PRETAX
    assert body["yearly"]["net_margin"] is None
    _assert_no_estimate(body)


def test_pl_excel_has_no_tax_estimate(books):
    import openpyxl
    db = books["db_factory"]()
    try:
        svc = FinancialReportsService(db)
        xlsx = svc.export_profit_loss_excel(_pl(books))
    finally:
        db.close()
    ws = openpyxl.load_workbook(io.BytesIO(xlsx)).active
    values = [c.value for row in ws.iter_rows() for c in row if c.value is not None]
    nums = {round(float(v), 2) for v in values if isinstance(v, (int, float))}
    assert not (ESTIMATE_VALUES & nums)
    assert PRETAX in nums
    assert "מס לא חושב" in values


def test_balance_sheet_cross_check_is_pretax_vs_pretax(books):
    db = books["db_factory"]()
    try:
        bs = FinancialReportsService(db).generate_balance_sheet(
            books["org_id"], books["today"], compare_previous=False)
    finally:
        db.close()
    cc = bs.cross_check
    assert "independent_net_income_posttax" not in cc
    assert cc["independent_net_income_pretax"] == PRETAX
    _assert_no_estimate(cc)


def test_year_comparison_uses_pretax_profit(books):
    db = books["db_factory"]()
    try:
        data = FinancialReportsService(db).generate_year_comparison(
            books["org_id"], end_date=books["today"])
    finally:
        db.close()
    assert "net_income" not in data["metrics"]
    assert data["metrics"]["net_income_before_tax"]["current"] == PRETAX
    _assert_no_estimate(data)


def test_executive_dashboard_pl_has_no_after_tax_estimate(books):
    from cfo.services.executive_dashboard_service import ExecutiveDashboardService
    db = books["db_factory"]()
    try:
        panel = ExecutiveDashboardService(db, books["org_id"])._profit_loss(
            books["today"].replace(day=1), books["today"])
    finally:
        db.close()
    assert panel["net_income"] is None and panel["net_margin"] is None
    assert panel["net_income_before_tax"] == PRETAX
    assert panel["tax_note_he"] == "מס לא חושב"
    _assert_no_estimate(panel)


def test_bank_report_has_no_after_tax_estimate(books):
    import openpyxl
    from cfo.services.bank_report_service import BankReportService
    db = books["db_factory"]()
    try:
        svc = BankReportService(db, books["org_id"])
        report = svc.generate(start_date=books["today"].replace(day=1))
        xlsx = svc.to_excel(report)
    finally:
        db.close()
    pl = report["profit_loss"]
    assert pl["net_income"] is None and pl["net_margin"] is None
    assert pl["net_income_before_tax"] == PRETAX
    _assert_no_estimate(pl)
    ws = openpyxl.load_workbook(io.BytesIO(xlsx)).active
    values = [c.value for row in ws.iter_rows() for c in row if c.value is not None]
    assert "מס לא חושב" in values
    assert not (ESTIMATE_VALUES & {round(float(v), 2) for v in values
                                   if isinstance(v, (int, float))})


def test_kpis_use_pretax_profit_not_23pct_estimate(books):
    from cfo.services.kpi_service import KPIService
    db = books["db_factory"]()
    try:
        svc = KPIService(db, books["org_id"])
        data = svc._get_financial_data(books["today"], "monthly")
        snapshot = svc._get_financial_snapshot(books["today"])
        net_margin = svc._calculate_kpi("net_margin", data)
    finally:
        db.close()
    assert "net_income" not in data
    assert data["net_income_before_tax"] == PRETAX
    assert net_margin == 40.0  # 4000/10000 לפני מס — לא 30.8
    assert snapshot.net_income_mtd is None and snapshot.net_income_ytd is None
    assert snapshot.net_income_before_tax_mtd == PRETAX
    assert snapshot.expenses_mtd == 6000.0
    _assert_no_estimate(data)


def test_tax_calendar_does_not_reuse_23pct_advance(books):
    from cfo.services.tax_service import TaxComplianceService
    db = books["db_factory"]()
    try:
        cal = TaxComplianceService(db, books["org_id"]).get_tax_calendar(1)
    finally:
        db.close()
    items = [i for i in cal.upcoming_deadlines + cal.overdue_items if i["type"] == "TAX_ADVANCE"]
    assert items
    for item in items:
        assert item["estimated_amount"] is None
        assert "מס לא חושב" in item["note"]


def test_get_tax_estimate_tool_states_assumed_rate(books):
    import asyncio
    from cfo.services.ai_chat_tools import _get_tax_estimate
    db = books["db_factory"]()
    try:
        out = asyncio.run(_get_tax_estimate(db, books["org_id"]))
    finally:
        db.close()
    assert out["is_estimate"] is True
    assert out["assumed_tax_rate"] == 0.23
    assert "23%" in out["method"] and "הנחה" in out["method"]
    assert out["confidence"] == "low"
