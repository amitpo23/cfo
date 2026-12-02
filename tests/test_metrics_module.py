"""U4: one metrics module, so every screen and channel gives the same number.

Pure functions over the structures the screens already read (``period_payload``,
``build_balance_sheet``) and over measured bank flows. Unknown is None with a
Hebrew reason, never 0, never an estimate. No tax is estimated anywhere.
"""
import inspect

import pytest

from cfo.services import metrics


def _fig(amount, missing=None):
    return {"amount": amount, "source": "books.local_documents", "as_of": "2026-03-31",
            "missing_label": None if amount is not None else (missing or "חסר")}


def _payload(revenue=1000.0, costs=400.0, net=600.0, *, allowed=True):
    return {
        "start": "2026-01-01", "end": "2026-03-31",
        "totals": {"books": {"revenue": _fig(revenue), "costs": _fig(costs), "net": _fig(net)}},
        "profit_claim": {"allowed": allowed, "reason_he": None if allowed else "יש תנועות לא מסווגות."},
    }


def _sheet(liabilities=1000.0, equity=2000.0, *, status="ready", balanced=True, message=None):
    return {"status": status, "balanced": balanced, "message": message, "as_of": "2026-03-31",
            "liabilities": {"total": liabilities}, "equity": {"total": equity}}


# ---- registry -------------------------------------------------------------

EXPECTED_IDS = {
    "revenue", "costs", "net_before_tax", "net_margin", "gross_margin",
    "current_ratio", "debt_to_equity", "net_monthly_burn", "runway_months",
}


def test_registry_lists_every_canonical_metric_with_hebrew_label_and_definition():
    assert set(metrics.METRICS) == EXPECTED_IDS
    for metric_id, spec in metrics.METRICS.items():
        assert spec.id == metric_id
        assert spec.label_he.strip() and spec.definition_he.strip()
        assert any("֐" <= ch <= "׿" for ch in spec.label_he)
        assert callable(spec.fn)


def test_module_is_pure_and_never_estimates_tax():
    src = inspect.getsource(metrics)
    for forbidden in ("SessionLocal", "SumitIntegration", "_make_request", "0.23", "23%",
                      "generate_profit_loss", "Transaction"):
        assert forbidden not in src
    assert "after_tax" not in " ".join(metrics.METRICS)


# ---- amounts from period_payload ------------------------------------------

def test_amounts_are_the_payload_books_totals():
    payload = _payload()
    assert metrics.revenue(payload)["amount"] == 1000.0
    assert metrics.costs(payload)["amount"] == 400.0
    assert metrics.net_before_tax(payload)["amount"] == 600.0
    assert metrics.revenue(payload) == payload["totals"]["books"]["revenue"]


def test_missing_amount_stays_null_with_its_label():
    payload = _payload(revenue=None, net=None)
    got = metrics.revenue(payload)
    assert got["amount"] is None and got["missing_label"]
    assert metrics.net_before_tax(payload)["amount"] is None


def test_amount_from_an_empty_payload_is_null_not_zero():
    got = metrics.revenue({})
    assert got["amount"] is None
    assert got["missing_label"]


# ---- ratios -----------------------------------------------------------------

def test_net_margin_from_books():
    got = metrics.net_margin(_payload())
    assert got["value"] == 0.6
    assert got["numerator"]["amount"] == 600.0 and got["denominator"]["amount"] == 1000.0
    assert got["as_of"] == "2026-03-31"


def test_net_margin_withheld_when_profit_claim_blocked():
    got = metrics.net_margin(_payload(allowed=False))
    assert got["value"] is None
    assert got["reason_he"] == "יש תנועות לא מסווגות."


def test_net_margin_zero_revenue_is_null():
    got = metrics.net_margin(_payload(revenue=0.0, costs=10.0, net=-10.0))
    assert got["value"] is None and got["reason_he"]


def test_gross_margin_null_without_typed_cost_of_sales():
    got = metrics.gross_margin(_payload())
    assert got["value"] is None
    assert "עלות מכר" in got["reason_he"]


def test_gross_margin_computed_when_cost_of_sales_is_typed():
    got = metrics.gross_margin(_payload(), cost_of_sales=250.0)
    assert got["value"] == 0.75
    assert got["numerator"]["amount"] == 750.0


def test_current_ratio_null_without_typed_accounts():
    got = metrics.current_ratio(_sheet(), "2026-03-31")
    assert got["value"] is None
    assert "שוטף" in got["reason_he"]


def test_current_ratio_computed_when_accounts_are_typed():
    got = metrics.current_ratio(_sheet(), "2026-03-31", current_assets=3000.0, current_liabilities=1500.0)
    assert got["value"] == 2.0


def test_current_ratio_typed_but_blocked_sheet_is_null():
    got = metrics.current_ratio(_sheet(status="unknown", message="אין רישומים."), "2026-03-31",
                                current_assets=3000.0, current_liabilities=1500.0)
    assert got["value"] is None
    assert got["reason_he"] == "אין רישומים."


def test_debt_to_equity_ready_sheet():
    got = metrics.debt_to_equity(_sheet(), "2026-03-31")
    assert got["value"] == 0.5


@pytest.mark.parametrize("sheet", [
    _sheet(status="unknown", message="אין רישומים."),
    _sheet(status="partial"),
    _sheet(status="compared"),
    _sheet(balanced=False),
    _sheet(equity=-40.0),
    _sheet(equity=0.0),
    _sheet(liabilities=None),
])
def test_debt_to_equity_null_with_reason_never_zero(sheet):
    got = metrics.debt_to_equity(sheet, "2026-03-31")
    assert got["value"] is None
    assert got["reason_he"]


# ---- burn and runway ------------------------------------------------------

def test_net_monthly_burn_from_measured_flows():
    assert metrics.net_monthly_burn(inflow=3000.0, outflow=12000.0, months=3) == 3000.0


@pytest.mark.parametrize("kwargs", [
    {"inflow": 0.0, "outflow": 0.0, "months": 3, "has_data": False},
    {"inflow": 1.0, "outflow": 2.0, "months": 0},
])
def test_net_monthly_burn_unknown_is_none(kwargs):
    assert metrics.net_monthly_burn(**kwargs) is None


@pytest.mark.parametrize("balance,burn,status,months", [
    (10000.0, 3000.0, "computed", 3.33),
    (None, 3000.0, "unavailable", None),
    (10000.0, None, "unavailable", None),
    (0.0, 3000.0, "not_positive", None),
    (-5.0, -100.0, "not_positive", None),
    (10000.0, 0.0, "infinite", None),
    (10000.0, -50.0, "infinite", None),
])
def test_runway_state_machine(balance, burn, status, months):
    got = metrics.runway(balance, burn)
    assert got["status"] == status
    assert got["months"] == months
    assert (got["reason_he"] is None) == (status == "computed")
