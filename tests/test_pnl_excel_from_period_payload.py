"""P&L Excel (email_report profit_loss) is built from get_pnl / period_payload.

One source: the same quarter-snapped window and the same books totals as the
chat get_pnl answer and the /pnl screen. No tax-estimate row (no 0.23 factor);
a bucket or total that period_payload does not know is written as 'חסר', not 0.

Synthetic books: revenue 1,000, costs 400 -> net 600. A 23% estimate would
produce 138 (tax) and 462 (after tax); neither may appear.
"""
import asyncio
import io
from datetime import date

import openpyxl
import pytest

from cfo.database import SessionLocal
from cfo.services.ai_chat_tools import TOOLS
from cfo.services.dashboards.period_compare import period_payload

from tests.test_moshko_one_pnl import TODAY, _seed

ESTIMATE_VALUES = {138.0, 462.0}


@pytest.fixture(autouse=True)
def _fixed_clock(monkeypatch):
    from cfo.services import moshko_analysis_tools as mod
    monkeypatch.setattr(mod, "_today", lambda: TODAY)


@pytest.fixture
def sent(monkeypatch):
    from cfo.config import settings as global_settings
    monkeypatch.setattr(global_settings, "smtp_host", "smtp.example.com")
    monkeypatch.setattr(global_settings, "smtp_from", "rezef@example.com")
    monkeypatch.setattr(global_settings, "smtp_user", None)
    monkeypatch.setattr(global_settings, "smtp_password", None)
    captured = {}

    async def fake_send(to, subject, body, settings, *, attachments=None):
        captured["attachments"] = attachments
        captured["subject"] = subject
        return True

    monkeypatch.setattr("cfo.services.email_sender.send_email_smtp", fake_send)
    return captured


def _email_pnl(org_id, **kwargs):
    with SessionLocal() as db:
        return asyncio.run(TOOLS["email_report"].fn(
            db, org_id, report_type="profit_loss", recipient_email="a@example.com", **kwargs))


def _get_pnl(org_id, **kwargs):
    with SessionLocal() as db:
        return asyncio.run(TOOLS["get_pnl"].fn(db, org_id, **kwargs))


def _rows(captured):
    (_name, content, _subtype), = captured["attachments"]
    ws = openpyxl.load_workbook(io.BytesIO(content)).active
    return [[c.value for c in row] for row in ws.iter_rows()]


def _row(rows, label):
    return next(r for r in rows if r and r[0] == label)


def _assert_no_tax_estimate(rows):
    cells = [v for r in rows for v in r if v is not None]
    numbers = {round(float(v), 2) for v in cells if isinstance(v, (int, float))}
    assert 0.23 not in numbers
    assert not (ESTIMATE_VALUES & numbers)
    assert not any(isinstance(v, str) and "0.23" in v for v in cells)
    # The only tax mention is the explicit "not computed" marker.
    tax_rows = [r for r in rows if isinstance(r[0], str) and r[0].startswith("מס")]
    assert all("מס לא חושב" in (str(v) for v in r) for r in tax_rows)


def test_totals_equal_period_payload_and_get_pnl(fresh_org, sent):
    org_id = fresh_org()["org_id"]
    _seed(org_id)
    result = _email_pnl(org_id, period_months=2)
    assert result["status"] == "sent", result

    pnl = _get_pnl(org_id, months=2)
    lo, hi = (date.fromisoformat(pnl["period"][k]) for k in ("start", "end"))
    with SessionLocal() as db:
        raw = period_payload(db, org_id, grain=pnl["period"]["grain"], start=lo, end=hi, as_of=TODAY)
    want = [raw["totals"]["books"][k]["amount"] for k in ("revenue", "costs", "net")]
    assert want == [1000.0, 400.0, 600.0]

    rows = _rows(sent)
    assert _row(rows, 'סה"כ')[3:6] == want
    assert result["period"] == f"{pnl['period']['start']} עד {pnl['period']['end']}"
    _assert_no_tax_estimate(rows)


def test_window_is_the_same_quarter_snapped_window_as_get_pnl(fresh_org, sent):
    org_id = fresh_org()["org_id"]
    _seed(org_id)
    result = _email_pnl(org_id)  # default months, like get_pnl
    pnl = _get_pnl(org_id)
    assert pnl["period"]["start"] == "2025-07-01"  # snapped to a quarter start
    assert result["period"] == f"{pnl['period']['start']} עד {pnl['period']['end']}"
    rows = _rows(sent)
    labels = [p["label"] for p in pnl["books_by_period"]]
    assert [r[0] for r in rows if r[0] in labels] == labels


def test_missing_buckets_are_marked_chaser_not_zero(fresh_org, sent):
    org_id = fresh_org()["org_id"]
    _seed(org_id)
    _email_pnl(org_id)  # 2025-Q3 and 2025-Q4 have no book documents
    rows = _rows(sent)
    for label in ("2025-Q3", "2025-Q4"):
        assert _row(rows, label)[3:6] == ["חסר", "חסר", "חסר"]
    assert _row(rows, "2026-Q1")[3:6] == [1000.0, 400.0, 600.0]
    # A total over a range with missing buckets is unknown, not the sum of the known part.
    assert _row(rows, 'סה"כ')[3:6] == ["חסר", "חסר", "חסר"]
    assert _row(rows, "מס")[1] == "מס לא חושב"
    _assert_no_tax_estimate(rows)
