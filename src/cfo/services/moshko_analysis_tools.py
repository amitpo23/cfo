"""Moshko analysis tools: balance sheet, period comparison, financial ratios.

Thin, bounded wrappers over the exact functions the screens read:

* ``build_balance_sheet`` (the call behind the dashboard balance-sheet tab)
* ``period_payload`` (the one payload behind /pnl, /budget, /cashflow and /d)

Moshko and the screens therefore give the same number. Code computes, the model
explains. Nothing here reaches SUMIT or Open Finance (``provider_calls`` is 0),
states pass through as they are (withheld profit, ``unknown``, ``compared``,
``missing_label``), and an unknown input is a null with a Hebrew reason, never 0.

Output is bounded: section totals plus at most ``MAX_LINES`` lines per section,
with ``truncated`` / ``omitted_lines`` stated when lines are dropped.
"""
from __future__ import annotations

import re
from calendar import monthrange
from datetime import date
from itertools import islice
from typing import Any

from .dashboards.balance_sheet import build_balance_sheet
from .dashboards.period_compare import iter_buckets, period_payload

MAX_LINES = 10
MAX_BUCKETS = 24
GRAINS = ("month", "quarter", "year")
BALANCE_SOURCE = "dashboards.balance_sheet.build_balance_sheet"
PERIOD_SOURCE = "dashboards.period_compare.period_payload"
RATIO_SOURCE = f"{BALANCE_SOURCE} + {PERIOD_SOURCE}"
_DATE_HINT = "YYYY-MM-DD"


_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


class _InputError(ValueError):
    pass


def _today() -> date:
    """The tools' clock. Tests monkeypatch this; a model-supplied key never reaches it."""
    return date.today()


def _parse_date(value, field: str) -> date:
    if not value or not isinstance(value, str):
        raise _InputError(f"חסר תאריך: {field} (פורמט {_DATE_HINT}).")
    try:
        if not _ISO_DATE.fullmatch(value):
            raise ValueError(value)
        return date.fromisoformat(value)
    except ValueError:
        raise _InputError(f"תאריך לא תקין ב-{field}: '{value}'. הפורמט הנדרש {_DATE_HINT}.") from None


def _check_range(grain, start: date, end: date) -> None:
    if grain not in GRAINS:
        raise _InputError(f"grain חייב להיות אחד מ-{'/'.join(GRAINS)} (לא '{grain}').")
    if end < start:
        raise _InputError("תאריך הסיום קודם לתאריך ההתחלה.")
    narrow = (f"הטווח כולל יותר מ-{MAX_BUCKETS} תקופות והמקסימום הוא {MAX_BUCKETS}. "
              "יש לצמצם את הטווח או לבחור grain גדול יותר (quarter/year).")
    try:
        buckets = sum(1 for _ in islice(iter_buckets(grain, start, end), MAX_BUCKETS + 1))
    except (ValueError, OverflowError):
        raise _InputError(narrow) from None
    if buckets > MAX_BUCKETS:
        raise _InputError(narrow)


def _default_grain(lo: date, hi: date) -> str:
    """One bucket by default: a month with no book documents makes the whole-range
    books total unknown upstream, and the yearly screen view shows a number."""
    return "year" if lo.year == hi.year else "quarter"


def _error(message: str) -> dict:
    return {"error": message, "provider_calls": 0}


# ---------------------------------------------------------------- balance sheet

def _line_key(line: dict):
    amount = line.get("amount")
    return (amount is None, -abs(amount) if amount is not None else 0)


def _compact_lines(lines: list[dict] | None) -> dict:
    lines = list(lines or [])
    ordered = sorted(lines, key=_line_key)
    kept = ordered[:MAX_LINES]
    omitted = len(lines) - len(kept)
    return {
        "lines": [
            {k: line.get(k) for k in ("code", "name", "amount", "mapped", "reason")}
            for line in kept
        ],
        "truncated": omitted > 0,
        "omitted_lines": omitted,
        "line_count": len(lines),
    }


def _compact_section(section: dict | None, extra: tuple[str, ...] = ()) -> dict:
    section = section or {}
    out = {
        "status": section.get("status"),
        "total": section.get("total"),
        "source": section.get("source"),
        "source_label": section.get("source_label"),
        "synced_at": section.get("synced_at"),
    }
    for key in extra:
        out[key] = section.get(key)
    out.update(_compact_lines(section.get("lines")))
    return out


def _compact_single(sheet: dict) -> dict:
    unclassified = sheet.get("unclassified") or {}
    unmapped = sheet.get("unmapped") or []
    return {
        "status": sheet.get("status"),
        "presentation": sheet.get("presentation"),
        "basis": sheet.get("basis"),
        "basis_label": sheet.get("basis_label"),
        "as_of": sheet.get("as_of"),
        "synced_at": sheet.get("synced_at"),
        "balanced": sheet.get("balanced"),
        "message": sheet.get("message"),
        "disclaimer": sheet.get("disclaimer"),
        "assets": _compact_section(sheet.get("assets")),
        "liabilities": _compact_section(sheet.get("liabilities")),
        "equity": _compact_section(sheet.get("equity"), ("opening_equity", "retained_earnings")),
        "unclassified": {
            "label": unclassified.get("label"),
            "amount": unclassified.get("amount"),
            "row_count": unclassified.get("row_count"),
            **_compact_lines(unclassified.get("lines")),
        },
        "unmapped_count": len(unmapped),
        "file_total": sheet.get("file_total"),
        "presented_total": sheet.get("presented_total"),
    }


def compact_balance_sheet(sheet: dict) -> dict:
    out = _compact_single(sheet)
    if sheet.get("status") == "compared" or sheet.get("portal") or sheet.get("books"):
        out["portal"] = _compact_single(sheet["portal"]) if sheet.get("portal") else None
        out["books"] = _compact_single(sheet["books"]) if sheet.get("books") else None
        out["difference"] = sheet.get("difference")
        out["gap_threshold"] = sheet.get("gap_threshold")
    else:
        out["difference"] = sheet.get("difference")
    out["provider_calls"] = 0
    out["omitted_sections"] = ["imports"]
    return out


def _as_of_note(requested: date, sheet_as_of: str | None) -> str | None:
    if sheet_as_of and sheet_as_of != requested.isoformat():
        return f"המאזן הוא מייצוא פורטל לתאריך {sheet_as_of}, לא לתאריך המבוקש {requested.isoformat()}."
    return None


async def get_balance_sheet(db, org_id: int, *, as_of: str | None = None, **_kwargs) -> dict:
    try:
        when = _parse_date(as_of, "as_of") if as_of else _today()
    except _InputError as exc:
        return _error(str(exc))
    sheet = build_balance_sheet(db, org_id, when)
    out = compact_balance_sheet(sheet)
    out["source"] = BALANCE_SOURCE
    out["requested_as_of"] = when.isoformat()
    if out.get("status") == "unknown" and out.get("as_of") is None:
        # No sheet exists, so there is no date of its own: say what was asked.
        out["as_of"] = when.isoformat()
    note = _as_of_note(when, out.get("as_of")) if out.get("status") != "compared" else None
    if note:
        out["as_of_note_he"] = note
    return out


# ---------------------------------------------------------------- period compare

def _fig(figure: dict | None) -> dict:
    figure = figure or {}
    out = {"amount": figure.get("amount")}
    if figure.get("missing_label"):
        out["missing_label"] = figure["missing_label"]
    if figure.get("missing_periods"):
        # A range total with a gap: what is known, and which buckets are missing.
        for key in ("partial_amount", "known_periods", "missing_periods", "partial_label_he"):
            out[key] = figure.get(key)
    return out


def _fig_group(group: dict | None, keys: tuple[str, ...]) -> dict:
    group = group or {}
    return {key: _fig(group.get(key)) for key in keys}


def _compact_period(period: dict) -> dict:
    budget = _fig_group(period.get("budget"), ("revenue", "costs", "net"))
    for key in ("months_filled", "months_missing", "months_ahead"):
        if key in (period.get("budget") or {}):
            budget[key] = period["budget"][key]
    bank = _fig_group(period.get("bank"), ("in", "out", "net"))
    bank["count"] = (period.get("bank") or {}).get("count")
    return {
        "label": period.get("label"),
        "start": period.get("start"),
        "end": period.get("end"),
        "elapsed": period.get("elapsed"),
        "budget": budget,
        "books": _fig_group(period.get("books"), ("revenue", "costs", "net")),
        "bank": bank,
        "variance": _fig_group(period.get("variance"), ("books_vs_budget", "bank_vs_budget")),
    }


def compact_period_payload(payload: dict) -> dict:
    totals = payload.get("totals") or {}
    return {
        "grain": payload.get("grain"),
        "start": payload.get("start"),
        "end": payload.get("end"),
        "as_of": payload.get("as_of"),
        "provider_calls": 0,
        "source": PERIOD_SOURCE,
        "periods": [_compact_period(p) for p in payload.get("periods") or []],
        "totals": {
            "budget": _fig_group(totals.get("budget"), ("revenue", "costs", "net")),
            "books": _fig_group(totals.get("books"), ("revenue", "costs", "net")),
            "bank": _fig_group(totals.get("bank"), ("in", "out", "net")),
            "cash": _fig_group(totals.get("cash"), ("in", "out", "net")),
        },
        "partial_banner": payload.get("partial_banner"),
        "unclassified_outflows": payload.get("unclassified_outflows"),
        "profit_claim": payload.get("profit_claim"),
        "dashboard_slug": payload.get("dashboard_slug"),
        "note_he": payload.get("note_he"),
        "omitted_sections": [
            "profit", "periods[].budget.month_context", "periods[].budget.ahead",
            "periods[].bank.lines", "figures[].source", "figures[].as_of",
        ],
    }


async def compare_periods(db, org_id: int, *, start: str | None = None, end: str | None = None,
                          grain: str | None = None, **_kwargs) -> dict:
    try:
        lo = _parse_date(start, "start")
        hi = _parse_date(end, "end")
        _check_range(grain, lo, hi)
    except _InputError as exc:
        return _error(str(exc))
    payload = period_payload(db, org_id, grain=grain, start=lo, end=hi, as_of=_today())
    return compact_period_payload(payload)


# ---------------------------------------------------------------- ratios

def _ratio(label_he: str, num_label: str, den_label: str, numerator, denominator, *, source: str,
           as_of: str | None, reason_if_unknown: str | None = None, note_he: str | None = None) -> dict:
    out: dict[str, Any] = {
        "label_he": label_he,
        "value": None,
        "numerator": {"label": num_label, "amount": numerator},
        "denominator": {"label": den_label, "amount": denominator},
        "source": source,
        "as_of": as_of,
        "reason_he": None,
    }
    if reason_if_unknown:
        out["reason_he"] = reason_if_unknown
    elif numerator is None or denominator is None:
        out["reason_he"] = "אחד הנתונים חסר ולכן היחס לא ידוע. חסר אינו אפס."
    elif denominator == 0:
        out["reason_he"] = "המכנה הוא אפס ולכן אי אפשר לחשב את היחס."
    else:
        out["value"] = round(numerator / denominator, 4)
        if note_he:
            out["note_he"] = note_he
    return out


def _balance_ratios(sheet: dict, as_of: str) -> dict:
    status = sheet.get("status")
    block = None
    if status == "compared":
        block = ("שני מקורות (פורטל וספרים) מוצגים זה לצד זה ואין לבחור ביניהם בשם המשתמש. "
                 "יש להסביר את ההפרש לפני חישוב יחס.")
    elif status == "unknown":
        block = sheet.get("message") or "המאזן לא ידוע לתאריך הזה."
    elif status != "ready":
        block = sheet.get("message") or "המאזן חלקי ולכן היחס לא ידוע. חסר אינו אפס."
    elif sheet.get("balanced") is False:
        block = sheet.get("message") or "המאזן אינו מאוזן ולכן אי אפשר להסתמך על היחס."
    liabilities = (sheet.get("liabilities") or {}).get("total")
    equity = (sheet.get("equity") or {}).get("total")
    if block is None and isinstance(equity, (int, float)) and equity < 0:
        block = "ההון העצמי שלילי — יחס חוב להון אינו בר-פירוש"
    source = sheet.get("basis") or BALANCE_SOURCE
    debt = _ratio(
        "יחס חוב להון", "התחייבויות", "הון עצמי", liabilities, equity,
        source=source, as_of=as_of, reason_if_unknown=block,
    )
    current = _ratio(
        "יחס שוטף", "נכסים שוטפים", "התחייבויות שוטפות", None, None,
        source=BALANCE_SOURCE, as_of=as_of,
        reason_if_unknown="המאזן ברצף אינו מפריד בין שוטף ללא שוטף, ולכן אין נכסים או התחייבויות שוטפים. לא הומצא פיצול.",
    )
    return {"current_ratio": current, "debt_to_equity": debt}


def _period_ratios(payload: dict) -> dict:
    books = (payload.get("totals") or {}).get("books") or {}
    revenue = (books.get("revenue") or {})
    net = (books.get("net") or {})
    claim = payload.get("profit_claim") or {}
    block = None
    if claim.get("allowed") is False:
        block = claim.get("reason_he") or "אי אפשר לטעון רווח כרגע."
    elif net.get("amount") is None:
        block = net.get("missing_label") or revenue.get("missing_label")
    margin = _ratio(
        "שולי רווח נקי (לפני מס, נטו ממע\"מ, מצד הספרים)", "רווח בספרים", "הכנסות בספרים",
        net.get("amount"), revenue.get("amount"),
        source=books.get("source") or PERIOD_SOURCE, as_of=payload.get("end"),
        reason_if_unknown=block,
    )
    gross = _ratio(
        "שולי רווח גולמי", "הכנסות פחות עלות המכר", "הכנסות", None, revenue.get("amount"),
        source=PERIOD_SOURCE, as_of=payload.get("end"),
        reason_if_unknown="הספרים אינם מפרידים עלות מכר מהוצאות תפעול, ולכן אין רווח גולמי. לא הומצא פיצול.",
    )
    return {"gross_margin": gross, "net_margin": margin}


async def get_financial_ratios(db, org_id: int, *, as_of: str | None = None, start: str | None = None,
                               end: str | None = None, grain: str | None = None, **_kwargs) -> dict:
    try:
        when = _parse_date(as_of, "as_of") if as_of else _today()
        lo = _parse_date(start, "start") if start else date(when.year, 1, 1)
        hi = _parse_date(end, "end") if end else when
        if not end and lo > hi:
            raise _InputError(
                f"start ({lo.isoformat()}) מאוחר מ-as_of ({when.isoformat()}), שהוא ברירת המחדל של end. "
                "יש לציין end או להקדים את start."
            )
        use_grain = grain or _default_grain(lo, hi)
        _check_range(use_grain, lo, hi)
    except _InputError as exc:
        return _error(str(exc))
    sheet = build_balance_sheet(db, org_id, when)
    payload = period_payload(db, org_id, grain=use_grain, start=lo, end=hi, as_of=_today())
    sheet_as_of = sheet.get("as_of") or when.isoformat()
    ratios = {**_balance_ratios(sheet, sheet_as_of), **_period_ratios(payload)}
    note = _as_of_note(when, sheet.get("as_of")) if sheet.get("status") != "compared" else None
    extra = {"as_of_note_he": note} if note else {}
    return {
        **extra,
        "source": RATIO_SOURCE,
        "as_of": sheet_as_of,
        "requested_as_of": when.isoformat(),
        "balance_sheet_as_of": sheet_as_of,
        "period": {"start": lo.isoformat(), "end": hi.isoformat(), "grain": use_grain},
        "provider_calls": 0,
        "balance_sheet_status": sheet.get("status"),
        "profit_claim": payload.get("profit_claim"),
        "partial_banner": payload.get("partial_banner"),
        "ratios": ratios,
        "note_he": "היחסים נגזרים מהמאזן ומהדוח התקופתי שמוצגים במסכים, ללא חישוב עצמאי של מקור. "
                   "חסר או חסום מוצג כ-null עם סיבה, לא כאפס.",
    }


# ---------------------------------------------------------------- one P&L

DEFAULT_PNL_MONTHS = 6


def _bucket_books(period: dict) -> dict:
    return {
        "label": period.get("label"),
        "start": period.get("start"),
        "end": period.get("end"),
        "books": _fig_group(period.get("books"), ("revenue", "costs", "net")),
    }


def _is_empty_partial_bucket(period: dict, hi: date) -> bool:
    """The last, still-running bucket with no book documents on either side."""
    try:
        bucket_end = date.fromisoformat(period["end"])
    except (KeyError, TypeError, ValueError):
        return False
    if bucket_end != hi or hi.month % 3 == 0 and hi.day == monthrange(hi.year, hi.month)[1]:
        return False  # not the current bucket, or the quarter is already complete
    books = period.get("books") or {}
    return ((books.get("revenue") or {}).get("amount") is None
            and (books.get("costs") or {}).get("amount") is None)


async def get_pnl(db, org_id: int, *, months: int | None = None, start: str | None = None,
                  end: str | None = None, **_kwargs) -> dict:
    """Profit and loss from the same payload the /pnl screen reads. No tax estimate.

    ``months`` (default 6) means today minus N months through today. An explicit
    ``start``/``end`` overrides it. Books figures are the payload totals as they
    are (null with ``missing_label`` when unknown, withheld when the profit claim
    is not allowed). Bank in/out/net is a separate cash view, not profit.
    """
    snapped = False
    months_form = not (start or end)
    try:
        if start or end:
            lo = _parse_date(start, "start") if start else None
            hi = _parse_date(end, "end") if end else _today()
            if lo is None:
                raise _InputError("חסר start: כשמציינים end יש לציין גם start (פורמט YYYY-MM-DD).")
        else:
            n = DEFAULT_PNL_MONTHS if months is None else months
            if isinstance(n, bool) or not isinstance(n, int) or n < 1:
                raise _InputError(f"months חייב להיות מספר שלם חיובי (לא '{n}').")
            from dateutil.relativedelta import relativedelta
            hi = _today()
            try:
                raw_lo = hi - relativedelta(months=n)
            except (ValueError, OverflowError):
                raise _InputError("months גדול מדי.") from None
            # Whole quarters only: a one-day stub bucket would null the whole-range total.
            lo = date(raw_lo.year, ((raw_lo.month - 1) // 3) * 3 + 1, 1)
            if lo != raw_lo:
                snapped = True
        use_grain = _default_grain(lo, hi) if hi >= lo else "year"
        _check_range(use_grain, lo, hi)
    except _InputError as exc:
        return _error(str(exc))
    payload = period_payload(db, org_id, grain=use_grain, start=lo, end=hi, as_of=_today())
    trimmed_to = None
    periods = payload.get("periods") or []
    if months_form and len(periods) > 1 and _is_empty_partial_bucket(periods[-1], hi):
        # The current quarter has no documents yet: end at the previous quarter's last day.
        hi = date.fromisoformat(periods[-2]["end"])
        trimmed_to = hi
        payload = period_payload(db, org_id, grain=use_grain, start=lo, end=hi, as_of=_today())
    totals = payload.get("totals") or {}
    notes = []
    if snapped:
        notes.append("תחילת התקופה עוגלה לתחילת הרבעון הקלנדרי, כדי שכל תקופת חשבון תהיה רבעון שלם.")
    if trimmed_to:
        notes.append(f"ברבעון הנוכחי עדיין אין מסמכים, ולכן התקופה מסתיימת ב-{trimmed_to.isoformat()}.")
    # Document-count disclosure only (no money figure): a lopsided org must not be
    # read as "in loss". Same block the old report carried.
    from .financial_reports_service import FinancialReportsService
    coverage = FinancialReportsService(db)._coverage_disclosure(org_id, lo, hi)
    return {
        "source": PERIOD_SOURCE,
        "provider_calls": 0,
        "period": {"start": lo.isoformat(), "end": hi.isoformat(), "grain": use_grain},
        **({"period_note_he": " ".join(notes)} if notes else {}),
        "basis_he": ("רווח לפני מס, נטו ממע\"מ, מצד הספרים (חשבוניות, חשבוניות ספק והוצאות שתויקו ברצף). "
                     "פקודות יומן ידניות או מיובאות אינן כלולות. מס אינו מוערך כאן."),
        "books": _fig_group(totals.get("books"), ("revenue", "costs", "net")),
        "books_by_period": [_bucket_books(p) for p in payload.get("periods") or []],
        "cash_label_he": "תזרים בנק (תנועות BOOKED). זהו מזומן ולא רווח.",
        "cash": _fig_group(totals.get("cash"), ("in", "out", "net")),
        "profit_claim": payload.get("profit_claim"),
        "partial_banner": payload.get("partial_banner"),
        "coverage": coverage,
        "note_he": "אותם מספרים כמו מסך /pnl. לפירוט לפי חודש או להשוואה בין תקופות יש להשתמש ב-compare_periods.",
    }
