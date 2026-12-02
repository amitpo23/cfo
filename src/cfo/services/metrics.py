"""One metrics module: every screen and channel gives the same number (U4).

Pure functions over the structures the screens already read:

* ``period_payload`` (behind /pnl, /budget, /cashflow, /d) for revenue, costs,
  net before tax and the margins;
* ``build_balance_sheet`` for debt-to-equity and the current ratio;
* measured bank flows and a live balance for burn and runway (the same state
  machine as ``LiveCashFlowService.burn_rate``).

No database, no provider. Unknown is None with a Hebrew reason, never 0 and
never an estimate. Tax is not estimated: the bottom line is net before tax.
A gross margin or current ratio exists only when cost of sales or the
current/non-current split is supplied by a typed chart (U4a); until then it is
None with a reason.

``METRICS`` is the registry: id -> function, Hebrew label and definition.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

BALANCE_SOURCE = "dashboards.balance_sheet.build_balance_sheet"
PERIOD_SOURCE = "dashboards.period_compare.period_payload"


# ---------------------------------------------------------------- shared shape

def ratio(label_he: str, num_label: str, den_label: str, numerator, denominator, *, source: str,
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


# ---------------------------------------------------------------- period amounts

def _books(payload: dict, key: str) -> dict:
    figure = ((payload.get("totals") or {}).get("books") or {}).get(key)
    if isinstance(figure, dict):
        return figure
    return {"amount": None, "source": PERIOD_SOURCE, "as_of": payload.get("end"),
            "missing_label": "אין נתוני ספרים לתקופה. לא הוזן 0."}


def revenue(payload: dict) -> dict:
    return _books(payload, "revenue")


def costs(payload: dict) -> dict:
    return _books(payload, "costs")


def net_before_tax(payload: dict) -> dict:
    return _books(payload, "net")


def _profit_block(payload: dict) -> str | None:
    claim = payload.get("profit_claim") or {}
    if claim.get("allowed") is False:
        return claim.get("reason_he") or "אי אפשר לטעון רווח כרגע."
    return None


def net_margin(payload: dict) -> dict:
    books = (payload.get("totals") or {}).get("books") or {}
    rev = books.get("revenue") or {}
    net = books.get("net") or {}
    block = _profit_block(payload)
    if block is None and net.get("amount") is None:
        block = net.get("missing_label") or rev.get("missing_label")
    return ratio(
        "שולי רווח נקי (לפני מס, נטו ממע\"מ, מצד הספרים)", "רווח בספרים", "הכנסות בספרים",
        net.get("amount"), rev.get("amount"),
        source=books.get("source") or PERIOD_SOURCE, as_of=payload.get("end"),
        reason_if_unknown=block,
    )


def gross_margin(payload: dict, *, cost_of_sales: float | None = None) -> dict:
    rev = revenue(payload).get("amount")
    if cost_of_sales is None:
        numerator = None
        block = "הספרים אינם מפרידים עלות מכר מהוצאות תפעול, ולכן אין רווח גולמי. לא הומצא פיצול."
    else:
        numerator = None if rev is None else round(rev - cost_of_sales, 2)
        block = _profit_block(payload)
    return ratio(
        "שולי רווח גולמי", "הכנסות פחות עלות המכר", "הכנסות", numerator, rev,
        source=PERIOD_SOURCE, as_of=payload.get("end"), reason_if_unknown=block,
    )


# ---------------------------------------------------------------- balance sheet ratios

def _sheet_block(sheet: dict) -> str | None:
    status = sheet.get("status")
    if status == "compared":
        return ("שני מקורות (פורטל וספרים) מוצגים זה לצד זה ואין לבחור ביניהם בשם המשתמש. "
                "יש להסביר את ההפרש לפני חישוב יחס.")
    if status == "unknown":
        return sheet.get("message") or "המאזן לא ידוע לתאריך הזה."
    if status != "ready":
        return sheet.get("message") or "המאזן חלקי ולכן היחס לא ידוע. חסר אינו אפס."
    if sheet.get("balanced") is False:
        return sheet.get("message") or "המאזן אינו מאוזן ולכן אי אפשר להסתמך על היחס."
    return None


def debt_to_equity(sheet: dict, as_of: str | None) -> dict:
    block = _sheet_block(sheet)
    liabilities = (sheet.get("liabilities") or {}).get("total")
    equity = (sheet.get("equity") or {}).get("total")
    if block is None and isinstance(equity, (int, float)) and equity < 0:
        block = "ההון העצמי שלילי — יחס חוב להון אינו בר-פירוש"
    return ratio(
        "יחס חוב להון", "התחייבויות", "הון עצמי", liabilities, equity,
        source=sheet.get("basis") or BALANCE_SOURCE, as_of=as_of, reason_if_unknown=block,
    )


def current_ratio(sheet: dict, as_of: str | None, *, current_assets: float | None = None,
                  current_liabilities: float | None = None) -> dict:
    if current_assets is None and current_liabilities is None:
        block = ("המאזן ברצף אינו מפריד בין שוטף ללא שוטף, ולכן אין נכסים או התחייבויות שוטפים. "
                 "לא הומצא פיצול.")
    else:
        block = _sheet_block(sheet)
    return ratio(
        "יחס שוטף", "נכסים שוטפים", "התחייבויות שוטפות", current_assets, current_liabilities,
        source=BALANCE_SOURCE, as_of=as_of, reason_if_unknown=block,
    )


# ---------------------------------------------------------------- burn and runway

def net_monthly_burn(*, inflow: float | None, outflow: float | None, months: int,
                     has_data: bool = True) -> float | None:
    """Average monthly outflow minus inflow. Positive = burning. No data is None, not 0."""
    if not has_data or months <= 0 or inflow is None or outflow is None:
        return None
    return round(round(outflow / months, 2) - round(inflow / months, 2), 2)


def runway(cash_balance: float | None, burn: float | None, *,
           balance_reason: str | None = None) -> dict:
    """Months of cash at the current net burn. ``status`` names the state in code."""
    if cash_balance is None:
        return {"status": "unavailable", "months": None, "reason_he": balance_reason or (
            "אין יתרת מזומנים חיה זמינה — לא ניתן לחשב כמה זמן הכסף יספיק.")}
    if burn is None:
        return {"status": "unavailable", "months": None,
                "reason_he": "אין קצב שריפה מדוד בחלון. לא הוזן 0."}
    if cash_balance <= 0:
        return {"status": "not_positive", "months": None,
                "reason_he": "יתרת המזומנים הידועה אינה חיובית — אין runway לחשב."}
    if burn <= 0:
        return {"status": "infinite", "months": None, "reason_he": (
            "אין שריפת מזומנים נטו בתקופה הנבדקת (ההכנסות מכסות את ההוצאות) — "
            "מושג ה-runway אינו רלוונטי.")}
    return {"status": "computed", "months": round(cash_balance / burn, 2), "reason_he": None}


# ---------------------------------------------------------------- registry

@dataclass(frozen=True)
class MetricSpec:
    id: str
    label_he: str
    definition_he: str
    unit: str
    fn: Callable[..., Any]


METRICS: dict[str, MetricSpec] = {spec.id: spec for spec in (
    MetricSpec("revenue", "הכנסות", "סך ההכנסות בספרים לתקופה, נטו ממע\"מ (period_payload).", "₪", revenue),
    MetricSpec("costs", "הוצאות", "סך ההוצאות בספרים לתקופה, נטו ממע\"מ (period_payload).", "₪", costs),
    MetricSpec("net_before_tax", "רווח לפני מס",
               "הכנסות פחות הוצאות בספרים. מס אינו מוערך; מעוכב כשיש תנועות לא מסווגות.", "₪",
               net_before_tax),
    MetricSpec("net_margin", "שולי רווח נקי (לפני מס)", "רווח לפני מס חלקי הכנסות, מצד הספרים.", "ratio",
               net_margin),
    MetricSpec("gross_margin", "שולי רווח גולמי",
               "הכנסות פחות עלות המכר, חלקי הכנסות. רק כשעלות המכר מסווגת (U4א); אחרת null.", "ratio",
               gross_margin),
    MetricSpec("current_ratio", "יחס שוטף",
               "נכסים שוטפים חלקי התחייבויות שוטפות. רק כשהחשבונות מסווגים (U4א); אחרת null.", "ratio",
               current_ratio),
    MetricSpec("debt_to_equity", "יחס חוב להון",
               "התחייבויות חלקי הון עצמי, רק ממאזן מוכן ומאוזן עם הון חיובי.", "ratio", debt_to_equity),
    MetricSpec("net_monthly_burn", "שריפת מזומנים חודשית נטו",
               "ממוצע יציאות חודשי פחות ממוצע כניסות חודשי מתנועות בנק מדודות.", "₪", net_monthly_burn),
    MetricSpec("runway_months", "חודשי מזומן (runway)",
               "יתרת מזומנים חיה חלקי שריפה חודשית נטו; null עם סטטוס כשאין שריפה או יתרה.", "months",
               runway),
)}
