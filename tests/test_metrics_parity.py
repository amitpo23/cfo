"""U4 parity: the metrics module and the screens/channels give the same number.

Converged (must stay equal):
* /api/cashflow/period (the payload behind /pnl, /budget, /cashflow, /d)
* Moshko get_pnl, compare_periods, get_financial_ratios
* /api/cashflow/burn-rate runway (LiveCashFlowService.burn_rate)
* executive dashboard P&L panel revenue/expenses (documents-only data)

Still divergent (strict xfail, so converging one flips the test and forces the
marker off): /api/dashboard/pnl, the executive dashboard net income, the
dashboard overview runway, and kpi_service ratios.
"""
import asyncio
from datetime import date
from decimal import Decimal

import pytest

from cfo.database import SessionLocal
from cfo.models import BankTransaction, Bill, BillStatus, Invoice, InvoiceStatus
from cfo.services import ledger_service, metrics
from cfo.services.ai_chat_tools import TOOLS
from cfo.services.dashboards.balance_sheet import build_balance_sheet
from cfo.services.dashboards.period_compare import period_payload

TODAY = date(2026, 3, 31)
START, END = date(2026, 1, 1), date(2026, 3, 31)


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
            organization_id=org_id, invoice_number="MP-1", status=InvoiceStatus.SENT,
            issue_date=date(2026, 1, 5), subtotal=Decimal("1000"), tax=Decimal("180"),
            total=Decimal("1180"), balance=Decimal("1180")))
        db.add(Bill(
            organization_id=org_id, bill_number="MP-B1", status=BillStatus.RECEIVED,
            issue_date=date(2026, 1, 7), subtotal=Decimal("400"), tax=Decimal("72"),
            total=Decimal("472"), balance=Decimal("472")))
        db.commit()
        ledger_service.set_opening_balances(db, org_id, date(2026, 1, 1), [
            {"account": "1200", "debit": 50000, "credit": 0},
            {"account": "3000", "debit": 0, "credit": 50000},
        ])


def _payload(org_id):
    with SessionLocal() as db:
        return period_payload(db, org_id, grain="year", start=START, end=END, as_of=TODAY)


def _canonical_amounts(payload):
    return {
        "revenue": metrics.revenue(payload)["amount"],
        "costs": metrics.costs(payload)["amount"],
        "net": metrics.net_before_tax(payload)["amount"],
    }


# ---- converged --------------------------------------------------------------

def test_pnl_screen_route_moshko_and_metrics_give_the_same_amounts(client, fresh_org):
    owner = fresh_org()
    org_id = owner["org_id"]
    _seed(org_id)
    want = _canonical_amounts(_payload(org_id))
    assert want == {"revenue": 1000.0, "costs": 400.0, "net": 600.0}

    screen = client.get("/api/cashflow/period", headers=owner["headers"], params={
        "grain": "year", "start": START.isoformat(), "end": END.isoformat()})
    assert screen.status_code == 200, screen.text
    assert _canonical_amounts(screen.json()) == want

    pnl = _run("get_pnl", org_id, start=START.isoformat(), end=END.isoformat())
    assert {k: v["amount"] for k, v in pnl["books"].items()} == want
    cmp_ = _run("compare_periods", org_id, start=START.isoformat(), end=END.isoformat(), grain="year")
    assert {k: v["amount"] for k, v in cmp_["totals"]["books"].items()} == want


def test_moshko_ratios_are_the_metrics_module_ratios(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed(org_id)
    got = _run("get_financial_ratios", org_id, as_of=END.isoformat(),
               start=START.isoformat(), end=END.isoformat(), grain="year")["ratios"]
    with SessionLocal() as db:
        sheet = build_balance_sheet(db, org_id, END)
    payload = _payload(org_id)
    as_of = sheet.get("as_of") or END.isoformat()
    assert got["net_margin"] == metrics.net_margin(payload)
    assert got["gross_margin"] == metrics.gross_margin(payload)
    assert got["debt_to_equity"] == metrics.debt_to_equity(sheet, as_of)
    assert got["current_ratio"] == metrics.current_ratio(sheet, as_of)
    assert got["net_margin"]["value"] == 0.6


def _burn_service(monkeypatch, rows, balance):
    from cfo.services.live_cash_flow_service import LiveCashFlowService
    svc = LiveCashFlowService.__new__(LiveCashFlowService)
    svc.db, svc.organization_id = None, 0
    monkeypatch.setattr(svc, "_bank_rows", lambda lo, hi: rows, raising=False)
    monkeypatch.setattr(svc, "_live_cash_balance",
                        lambda: (None if balance is None else Decimal(str(balance)), "אין יתרה."),
                        raising=False)
    monkeypatch.setattr(svc, "_expected_open_amount", lambda *a, **k: (0.0, 0), raising=False)
    return svc


@pytest.mark.parametrize("rows,balance", [
    ([(date(2026, 3, 1), Decimal("3000")), (date(2026, 3, 2), Decimal("-12000"))], 10000),
    ([(date(2026, 3, 1), Decimal("9000")), (date(2026, 3, 2), Decimal("-1000"))], 10000),
    ([(date(2026, 3, 1), Decimal("100")), (date(2026, 3, 2), Decimal("-900"))], 0),
    ([(date(2026, 3, 1), Decimal("100")), (date(2026, 3, 2), Decimal("-900"))], None),
])
def test_burn_rate_endpoint_runway_is_the_metrics_runway(monkeypatch, rows, balance):
    svc = _burn_service(monkeypatch, rows, balance)
    screen = svc.burn_rate(months=3, as_of_date=TODAY)
    inflow = sum(float(a) for _, a in rows if a > 0)
    outflow = sum(-float(a) for _, a in rows if a < 0)
    burn = metrics.net_monthly_burn(inflow=inflow, outflow=outflow, months=3)
    assert screen["net_monthly_burn"] == burn
    want = metrics.runway(balance, burn)
    assert screen["runway_status"] == want["status"]
    assert screen["runway_months"] == want["months"]


# ---- still divergent (inventory; not refactored in this PR) ----------------

@pytest.mark.xfail(strict=True, reason=(
    "/api/dashboard/pnl (DashboardService.get_pnl) is cash-basis: paid_amount incl. VAT "
    "and the frozen Transaction table, not period_payload's net-of-VAT books."))
def test_dashboard_pnl_route_matches_metrics(fresh_org):
    from cfo.services.dashboard_service import DashboardService
    org_id = fresh_org()["org_id"]
    _seed(org_id)
    payload = _payload(org_id)
    with SessionLocal() as db:
        svc = DashboardService(db, org_id)
        revenue = float(svc._get_month_revenue(START, END))
        expenses = float(svc._get_month_expenses(START, END))
    assert revenue == metrics.revenue(payload)["amount"]
    assert expenses == metrics.costs(payload)["amount"]


def _executive_panel(org_id):
    from cfo.services.executive_dashboard_service import ExecutiveDashboardService
    with SessionLocal() as db:
        return ExecutiveDashboardService(db, org_id)._profit_loss(START, END)


def test_executive_dashboard_revenue_and_expenses_match_metrics(fresh_org):
    """Documents-only data: generate_profit_loss reads the same Invoice/Bill/Expense nets."""
    org_id = fresh_org()["org_id"]
    _seed(org_id)
    payload = _payload(org_id)
    panel = _executive_panel(org_id)
    assert panel["total_revenue"] == metrics.revenue(payload)["amount"]
    assert panel["total_expenses"] == metrics.costs(payload)["amount"]


@pytest.mark.xfail(strict=True, reason=(
    "Executive dashboard P&L panel net_income is after a fixed 23% tax estimate "
    "(generate_profit_loss) and zero-fills; #119 removes the estimate."))
def test_executive_dashboard_net_matches_metrics(fresh_org):
    org_id = fresh_org()["org_id"]
    _seed(org_id)
    payload = _payload(org_id)
    assert _executive_panel(org_id)["net_income"] == metrics.net_before_tax(payload)["amount"]


@pytest.mark.xfail(strict=True, reason=(
    "Dashboard overview runway (DashboardService._get_runway_months_v2) uses three closed "
    "calendar months and rounds to 1 decimal; /cashflow/burn-rate uses a 90-day window "
    "rounded to 2."))
def test_dashboard_overview_runway_matches_metrics(fresh_org):
    from cfo.services.dashboard_service import DashboardService
    org_id = fresh_org()["org_id"]
    with SessionLocal() as db:
        for i, month in enumerate((1, 2, 3)):
            db.add(BankTransaction(organization_id=org_id, source="open_finance",
                                   external_id=f"mp-in-{i}", transaction_date=date(2026, month, 3),
                                   amount=Decimal("1000"), description="הפקדה",
                                   raw_data={"status": "BOOKED"}))
            db.add(BankTransaction(organization_id=org_id, source="open_finance",
                                   external_id=f"mp-out-{i}", transaction_date=date(2026, month, 4),
                                   amount=Decimal("-4000"), description="תשלום",
                                   raw_data={"status": "BOOKED"}))
        db.commit()
        got = DashboardService(db, org_id)._get_runway_months_v2(10000.0, date(2026, 4, 15))
    burn = metrics.net_monthly_burn(inflow=3000.0, outflow=12000.0, months=3)
    assert got == metrics.runway(10000.0, burn)["months"]


@pytest.mark.xfail(strict=True, reason=(
    "kpi_service._calculate_kpi returns 0 on a zero/missing denominator; the metrics "
    "module returns None with a reason."))
def test_kpi_service_current_ratio_matches_metrics():
    from cfo.services.kpi_service import KPIService
    svc = KPIService.__new__(KPIService)
    got = svc._calculate_kpi("current_ratio", {"current_assets": 3000.0, "current_liabilities": 0})
    want = metrics.current_ratio({"status": "ready", "balanced": True}, "2026-03-31",
                                 current_assets=3000.0, current_liabilities=0.0)
    assert got == want["value"]


# ---- Moshko reads the metrics module, not a copy of it ---------------------

@pytest.mark.parametrize("metric_id", ["net_margin", "gross_margin", "debt_to_equity", "current_ratio"])
def test_get_financial_ratios_routes_through_metrics(fresh_org, monkeypatch, metric_id):
    org_id = fresh_org()["org_id"]
    sentinel = {"label_he": "בדיקה", "value": 0.1234, "reason_he": None}
    monkeypatch.setattr(metrics, metric_id, lambda *a, **k: sentinel)
    got = _run("get_financial_ratios", org_id, as_of=END.isoformat(),
               start=START.isoformat(), end=END.isoformat(), grain="year")["ratios"]
    assert got[metric_id] is sentinel


@pytest.mark.parametrize("metric_id,key", [("revenue", "revenue"), ("costs", "costs"),
                                           ("net_before_tax", "net")])
def test_get_pnl_routes_through_metrics(fresh_org, monkeypatch, metric_id, key):
    org_id = fresh_org()["org_id"]
    monkeypatch.setattr(metrics, metric_id, lambda payload: {"amount": 12.34, "missing_label": None})
    got = _run("get_pnl", org_id, start=START.isoformat(), end=END.isoformat())
    assert got["books"][key]["amount"] == 12.34
