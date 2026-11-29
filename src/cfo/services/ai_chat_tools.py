"""Tool layer for the AI chat assistant (Wave 2 Step 9.1).

Thin wrappers over existing, already org-scoped services — this module adds
no new business logic. `org_id` is injected by the caller from the
authenticated request context; it is NEVER a parameter the model supplies,
so a tool call can't be used to reach across organizations.

Tools are split into "read" (safe — the chat loop executes these
automatically) and "write" (side-effecting — the chat loop must never
auto-execute these; see ai_chat_service.py for the confirmation gate that
enforces this)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Awaitable, Callable


@dataclass(frozen=True)
class ChatTool:
    name: str
    description: str
    input_schema: dict[str, Any]
    category: str  # "read" | "write"
    fn: Callable[..., Awaitable[dict[str, Any]]]
    # Office-manager tier (Wave — office bot). True only for the 5 tools that
    # give a SUPER_ADMIN cross-client, accounting-office-manager capability
    # (roster, rollup, per-client overview, sync, register). ai_chat_service
    # uses this flag as the single gate for BOTH schema visibility (a non-
    # super-admin never sees these tool definitions at all) AND execution
    # (defense in depth — refused even if somehow requested by name).
    office: bool = False
    # True only for tools that need to know WHO is acting (not just which
    # org) — e.g. propose_vat_filing_approval, which must load a real User
    # row to pass as IrreversibleActionService.propose(proposed_by=...).
    # ai_chat_service passes the caller's user_id as `_user_id` ONLY to
    # tools with this flag set, so the other ~39 existing tools' call
    # signature is completely unaffected (Moshko plan 2026-07-27, package D1).
    needs_user: bool = False
    # True only for tools that deliver to the conversation itself (send_report).
    # ai_chat_service then sets `_channel` and `_channel_external_id` from the
    # webhook-verified sender — always, overwriting anything the model put in
    # its input, and None on the web. The model never chooses a recipient.
    needs_channel: bool = False
    # Stable policy-catalog action checked both when the write is proposed
    # and immediately before the atomic execution claim. Office-only tools
    # use the separate platform gate and deliberately leave this unset.
    policy_action: str | None = None
    # Truth Model (בריף-זהות הבעלים, 25/08/2026): VERIFIED/CALCULATED/
    # FORECAST/UNVERIFIED_NEEDS_REVIEW. סיווג-בסיס סטטי פר-כלי; יורד
    # ל-unverified_needs_review דינמית ב-infer_truth() כשהתוצאה עצמה
    # מכילה דגל-אי-ודאות (is_provisional/checks-כושל/unmatched/warning_he)
    # — לעולם לא עולה מעל הסיווג הסטטי (forecast לא הופך verified).
    # ברירת מחדל שמרנית: 'calculated' (מחושב מהספרים, לא אומת עצמאית).
    truth_class: str = "calculated"


async def _find_capability(db, org_id: int, task: str = "", reads_only: bool = False, **_kwargs) -> dict:
    """היכולות של SUMIT ו-Open Finance שמשרתות משימה נתונה.

    מאז W3 גל 2 כל מתודות SumitIntegration מוכרעות במפורש (חשופה/מכוסה/
    מוחרגת — ר' sumit_tool_manifest), אך ל-OpenFinanceClient עדיין יש
    יכולות שאינן כלים. הכלי הזה נותן למושקו לגלות מה קיים מעבר למה
    שנרשם ידנית, במקום להשיב "אין לי יכולת כזו" כשהיא קיימת.

    זהו כלי גילוי בלבד: הוא קורא את הקטלוג (introspection על הקוד) ואינו
    מפעיל דבר אצל הספק. `requires_approval` בכל תוצאה אומר למושקו מה
    יחייב אישור בעלים אם יתבקש להפעיל אותה בהמשך.
    """
    from .capability_catalog import find_capabilities

    matches = find_capabilities(task, reads_only=reads_only)
    return {
        "task": task,
        "count": len(matches),
        "capabilities": [
            {
                "system": entry["system"],
                "name": entry["name"],
                "parameters": entry["parameters"],
                "summary": entry["summary"],
                "kind": entry["kind"],
                "requires_approval": entry["requires_approval"],
            }
            for entry in matches
        ],
        "note": (
            "גילוי בלבד — היכולות האלה אינן ניתנות להפעלה ישירה מהשיחה. "
            "כל יכולת עם requires_approval עוברת דרך מנגנון האישורים."
        ),
    }


async def _suggest_expense_accounts(db, org_id: int, expense_id: int, **_kwargs) -> dict:
    """כרטיסים מועמדים לתיוק ההוצאה, מתוך אינדקס החשבונות של התיק."""
    from .expense_account_filing import suggest_accounts_for_expense

    matches = suggest_accounts_for_expense(db, org_id, expense_id)
    return {
        "expense_id": expense_id,
        "count": len(matches),
        "accounts": matches,
        "note": "אין התאמה = רשימה ריקה. אל תתייק לכרטיס שלא הוצע.",
    }


async def _file_expense_to_account(db, org_id: int, expense_id: int, account_id: int, **_kwargs) -> dict:
    """מתייק הוצאה לכרטיס באינדקס. תיוק חוזר מעביר לכרטיס אחר."""
    from .expense_account_filing import file_expense_to_account

    return file_expense_to_account(db, org_id, expense_id, account_id)


async def _list_my_capabilities(db, org_id: int, **_kwargs) -> dict:
    """מה מושקו יכול לבצע בתיק הזה, ומה חסום ולמה.

    הרשימה מלאה תמיד: משימה חסומה מופיעה עם הסיבה במקום להיעלם, כדי
    שהתשובה תהיה "היכולת קיימת אבל חסר חיבור X" ולא "אין לי יכולת כזו".
    """
    from .capability_tasks import executable_tasks_for_organization

    tasks = executable_tasks_for_organization(org_id)
    return {
        "organization_id": org_id,
        "executable": sum(1 for t in tasks if t["executable"]),
        "blocked": sum(1 for t in tasks if not t["executable"]),
        "tasks": tasks,
    }


async def _office_account_status(db, org_id: int, **_kwargs) -> dict:
    """מכסות ומצב חשבון המשרד — כמה תיקים מחויבים, והאם יש חסימת אובליגו.

    כלי משרד: מחזיר תמונה של פורטל ההנה"ח כולו, לא של תיק בודד. נגיש
    ל-SUPER_ADMIN בלבד (`office=True`).
    """
    from .office_capabilities import office_tasks_status

    status = office_tasks_status()
    if not status["configured"]:
        return {
            "configured": False,
            "reason": "חסרות הרשאות ברמת משרד (SUMIT_OFFICE_API_KEY / SUMIT_OFFICE_COMPANY_ID)",
            "tasks": status["tasks"],
        }

    from .office_capabilities import office_credentials
    from ..integrations.sumit_integration import SumitIntegration
    from .sumit_request_budget import SumitRequestLimiter

    creds = office_credentials()
    client = SumitIntegration(
        api_key=creds["api_key"],
        company_id=creds["company_id"],
        request_limiter=SumitRequestLimiter(org_id),
    )
    async with client:
        quotas = await client.list_quotas()

    rows = quotas.get("Data") or []
    return {
        "configured": True,
        "company_id": creds["company_id"],
        "quotas": [
            {
                "application": r.get("ApplicationName"),
                "statistic": r.get("StatisticName"),
                "usage": r.get("Usage"),
                "quota": r.get("Quota"),
            }
            for r in rows
        ],
        "note": "ValidBilling = רישיונות הנה\"ח בשימוש. תיקים שאינם נספרים שם אינם מחויבים.",
    }


async def _office_capabilities(db, org_id: int, **_kwargs) -> dict:
    """מה ניתן לבצע ברמת המשרד ומה חסום — בלי לחשוף את המפתח."""
    from .office_capabilities import office_tasks_status

    return office_tasks_status()


async def _get_ar_aging(db, org_id: int, **_kwargs) -> dict:
    from .dashboard_service import DashboardService
    return DashboardService(db, org_id).get_ar_aging()


async def _get_ap_aging(db, org_id: int, **_kwargs) -> dict:
    """AP aging עם דגל תנועת-בנק פר-חשבון (ר' DashboardService.get_ap_aging
    לממצא ולנימוק). קריאה בלבד."""
    from .dashboard_service import DashboardService
    return DashboardService(db, org_id).get_ap_aging()


async def _get_budget_vs_actual(
    db, org_id: int, *, year: int, month: int | None = None, **_kwargs
) -> dict:
    """תקציב מול ביצוע בפועל, לפי קטגוריה. הביצוע נגזר מ-Bill/Expense/Invoice
    האמיתיים (ר' BudgetService._get_actual_by_category) — לא מ-Transaction
    (הצינור הקפוא). ללא תקציב מוגדר לקטגוריה כלשהי, מוחזר categories=[]
    (honest-null) — לעולם לא ברירת-מחדל מומצאת. קריאה בלבד."""
    from dataclasses import asdict

    from .budget_service import BudgetService, BudgetPeriod

    svc = BudgetService(db, organization_id=org_id)
    period = BudgetPeriod.MONTHLY if month else BudgetPeriod.YEARLY
    summary = svc.get_budget_vs_actual(year=year, month=month, period=period)
    result = asdict(summary)
    for cat in result["categories"]:
        cat["status"] = cat["status"].value if hasattr(cat["status"], "value") else cat["status"]
    result["status"] = result["status"].value if hasattr(result["status"], "value") else result["status"]
    return result


async def _set_vehicle_profile(
    db, org_id: int, *, label: str, vehicle_kind: str,
    primarily_business: bool | None = None,
    attached_to_employee_with_use_value: bool = False,
    **_kwargs,
) -> dict:
    """יצירה/עדכון של פרופיל רכב — עיקר-השימוש קובע ניכוי מע"מ תשומות
    רכב (israeli_tax_rules.claimable_vat, KB02 §1).

    **honest-null, לא רק כלפי חוץ.** `primarily_business=None` הוא
    ברירת המחדל בחתימת הפונקציה עצמה — לא רק תיעוד. אם המודל לא מילא
    אותו כי המשתמש לא אמר במפורש, הוא נשאר None ו-`claimable_vat` ממשיך
    לתור הכרעה, בדיוק כמו היום. הכלי לעולם אינו מנחש 'עסקי בעיקר'
    מברירת מחדל.

    upsert לפי (org, label) — שיחה חוזרת על אותו רכב מעדכנת, לא מכפילה.
    """
    from ..models import VehicleProfile

    row = db.query(VehicleProfile).filter(
        VehicleProfile.organization_id == org_id,
        VehicleProfile.label == label,
    ).first()
    if row is None:
        row = VehicleProfile(organization_id=org_id, label=label)
        db.add(row)
    row.vehicle_kind = vehicle_kind
    row.primarily_business = primarily_business
    row.attached_to_employee_with_use_value = attached_to_employee_with_use_value
    db.commit()
    db.refresh(row)

    return {
        "status": "saved",
        "vehicle_profile": {
            "id": row.id, "label": row.label, "vehicle_kind": row.vehicle_kind,
            "primarily_business": row.primarily_business,
        },
    }


async def _get_ap_bills(db, org_id: int, days_ahead: int = 30, **_kwargs) -> dict:
    from .dashboard_service import DashboardService
    return {"bills": DashboardService(db, org_id).get_ap_bills(days_ahead=days_ahead)}


async def _get_pnl(db, org_id: int, months: int = 6, **_kwargs) -> dict:
    """דוח רווח והפסד — מבוסס financial_reports_service.generate_profit_loss
    (ledger חי: Invoice/Bill/Expense בסכומי נטו מפוצלי-מע"מ), לא
    DashboardService (מקור כפול — הכרעת מועצה 2026-07-26: כלי P&L אחד).
    מחזיר את דוח ה-ProfitLossReport המלא (revenue/expenses/gross/operating/
    net לתקופה) + source='ledger' לזיהוי המקור."""
    from datetime import date
    from dateutil.relativedelta import relativedelta
    from .financial_reports_service import FinancialReportsService

    end_date = date.today()
    start_date = end_date - relativedelta(months=months)
    report = FinancialReportsService(db).generate_profit_loss(
        org_id, start_date, end_date, compare_previous=False,
    )
    result = report.to_dict()
    result["source"] = "ledger"
    return result


async def _get_annual_report_draft(
    db, org_id: int, *, form: str, year: int, credit_points: float = 2.25, **_kwargs,
) -> dict:
    """טיוטת דוח שנתי (1301 ליחיד/עוסק, 1214 לחברה) — מבוסס
    annual_report_service.py הקיים (form_1301/form_1214), שמעולם לא
    היה חשוף ככלי-מושקו (ממצא מיפוי-ארכיטקטורה, 24-25/08/2026; הנחיית
    בעלים 18/08: 'מושקו גם צריך לדעת לעשות דוח שנתי ולאמת'). שני הטפסים
    כבר draft=True + disclaimer + notes — לא לוגיקה חדשה, רק חיבור.
    form לא ידוע ⇒ שגיאה מפורשת, לא ניחוש איזה טופס מתאים לארגון."""
    from . import annual_report_service as svc

    if form == "1301":
        return svc.form_1301(db, org_id, year, credit_points=credit_points)
    if form == "1214":
        return svc.form_1214(db, org_id, year)
    return {"error": f"טופס לא מוכר: {form!r} — נתמכים רק 1301 (יחיד/עוסק) ו-1214 (חברה)"}


async def _get_collection_workbench(db, org_id: int, limit: int = 100, offset: int = 0, **_kwargs) -> dict:
    from .collection_workbench import collection_workbench
    return collection_workbench(db, org_id, limit=limit, offset=offset)


async def _get_payable_workbench(db, org_id: int, limit: int = 100, offset: int = 0, **_kwargs) -> dict:
    from .payable_workbench import payable_workbench
    return payable_workbench(db, org_id, limit=limit, offset=offset)


async def _propose_payable_request(db, org_id: int, *, _user_id=None, _channel='web', **kwargs) -> dict:
    from ..models import User
    from .payable_settlement import PayableSettlementService
    actor = db.query(User).filter_by(id=_user_id).first()
    service = PayableSettlementService(db, org_id)
    request = service.propose(**kwargs, proposed_by=actor, channel=_channel)
    return service.status(request.id)


async def _execute_payable_request(db, org_id: int, *, request_id, _user_id=None, **_kwargs) -> dict:
    from ..models import User
    from .payable_settlement import PayableSettlementService
    service = PayableSettlementService(db, org_id)
    service._lock(db.query(User).filter_by(id=_user_id).first())
    return await service.execute(request_id)


async def _settle_payable_request(db, org_id: int, *, request_id, bank_transaction_id, reason,
        _user_id=None, _channel='web', **_kwargs) -> dict:
    from ..models import User
    from .payable_settlement import PayableSettlementService
    return PayableSettlementService(db, org_id).settle(request_id, bank_transaction_id=bank_transaction_id,
        reason=reason, decided_by=db.query(User).filter_by(id=_user_id).first(), channel=_channel)


async def _reverse_payable_settlement(db, org_id: int, *, request_id, bank_transaction_id, reason,
        _user_id=None, _channel='web', **_kwargs) -> dict:
    from ..models import User
    from .payable_settlement import PayableSettlementService
    return PayableSettlementService(db, org_id).reverse(request_id, bank_transaction_id=bank_transaction_id,
        reason=reason, decided_by=db.query(User).filter_by(id=_user_id).first(), channel=_channel)


async def _propose_collection_request(db, org_id: int, *, _user_id=None, _channel='web', **kwargs) -> dict:
    from ..models import User
    from .collection_settlement import CollectionSettlementService
    actor = db.query(User).filter_by(id=_user_id).first()
    service = CollectionSettlementService(db, org_id)
    request = service.propose(**kwargs, proposed_by=actor, origin_channel=_channel)
    return service.status(request.id)


async def _allocate_collection_receipt(db, org_id: int, *, _user_id=None, _channel='web', **kwargs) -> dict:
    from ..models import User
    from .collection_settlement import CollectionSettlementService
    actor = db.query(User).filter_by(id=_user_id).first()
    return CollectionSettlementService(db, org_id).allocate_existing(**kwargs, decided_by=actor, channel=_channel)


async def _reverse_collection_allocation(db, org_id: int, *, allocation_id, reason, _user_id=None, _channel='web', **_kwargs) -> dict:
    from ..models import User
    from .collection_settlement import CollectionSettlementService
    actor = db.query(User).filter_by(id=_user_id).first()
    return CollectionSettlementService(db, org_id).reverse_allocation(allocation_id,
        decided_by=actor, reason=reason, channel=_channel)


async def _get_collection_cases(db, org_id: int, status: str | None = None, **_kwargs) -> dict:
    from . import collection_case_service as svc
    cases = svc.list_cases(db, org_id, status=status)
    return {"cases": [svc.case_to_dict(c) for c in cases]}


async def _issue_document(
    db, org_id: int, *, document_type: str, customer_id: str, customer_name: str,
    items: list[dict], send_to_sumit: bool = True, original_invoice_id: int | None = None,
    **_kwargs,
) -> dict:
    from .document_issuance_service import DocumentIssuanceService
    service = DocumentIssuanceService(db, org_id)
    return await service.create_document(
        document_type=document_type,
        customer_id=customer_id,
        customer_name=customer_name,
        items=items,
        send_to_sumit=send_to_sumit,
        original_invoice_id=original_invoice_id,
    )


async def _log_collection_attempt(
    db, org_id: int, *, case_id: int, channel: str, outcome: str,
    notes: str = "", promise_date: str | None = None, **_kwargs,
) -> dict:
    from datetime import date as date_type
    from . import collection_case_service as svc
    case = svc.log_attempt(
        db, org_id, case_id, channel=channel, outcome=outcome, notes=notes,
        promise_date=date_type.fromisoformat(promise_date) if promise_date else None,
    )
    return svc.case_to_dict(case)


# ------------------------------------------------------------------ #
# W3 גל 1 (20/08/2026) — הוראות קבע, מסמכים, חוב וגבייה מול SUMIT
# ------------------------------------------------------------------ #

async def _list_recurring(db, org_id: int, *, customer_id: str, **_kwargs) -> dict:
    from .recurring_billing_service import list_recurring
    return await list_recurring(db, org_id, customer_id=customer_id)


async def _create_recurring(
    db, org_id: int, *, customer_id: str, item_name: str, unit_price: float,
    recurrence_months: int, start_date: str | None = None,
    description: str | None = None, **_kwargs,
) -> dict:
    from .recurring_billing_service import RecurringValidationError, create_recurring
    try:
        return await create_recurring(
            db, org_id, customer_id=customer_id, item_name=item_name,
            unit_price=unit_price, recurrence_months=recurrence_months,
            start_date=start_date, description=description,
        )
    except RecurringValidationError as exc:
        return {"error": str(exc)}


async def _cancel_recurring(
    db, org_id: int, *, recurring_id: str, customer_id: str | None = None, **_kwargs,
) -> dict:
    from .recurring_billing_service import cancel_recurring
    return await cancel_recurring(
        db, org_id, recurring_id=recurring_id, customer_id=customer_id,
    )


async def _update_recurring(
    db, org_id: int, *, recurring_id: str, customer_id: str, amount: float,
    next_payment_date: str | None = None,
    new_customer_id: str | None = None, new_item_name: str | None = None,
    **_kwargs,
) -> dict:
    from .recurring_billing_service import (
        RecurringValidationError,
        update_recurring_amount,
        validate_recurring_update,
    )
    try:
        # חוק 18: שינוי לקוח/מוצר בהוראה פעילה — נדחה במפורש, לא בשקט.
        validate_recurring_update(
            new_customer_id=new_customer_id, new_item_name=new_item_name,
        )
        return await update_recurring_amount(
            db, org_id, recurring_id=recurring_id, customer_id=customer_id,
            amount=amount, next_payment_date=next_payment_date,
        )
    except RecurringValidationError as exc:
        return {"error": str(exc)}


async def _cancel_document_tool(db, org_id: int, *, document_id: str, **_kwargs) -> dict:
    from .recurring_billing_service import _client_for_org
    client = await _client_for_org(db, org_id)
    try:
        result = await client.cancel_document(document_id)
    finally:
        await client.client.aclose()
    return {
        "status": "cancelled_in_sumit",
        "document_id": document_id,
        "response": result,
        "warning": "ביטול בסאמיט אינו מבטל בשע\"מ — אם המסמך שודר לרשות "
                   "המסים, נדרש טיפול נפרד מול הרשות (חוק ממרכז הידע).",
    }


async def _get_customer_debt_report(
    db, org_id: int, *, include_paid: bool = False, **_kwargs,
) -> dict:
    from ..integrations.sumit_models import DebtReportRequest
    from .recurring_billing_service import _client_for_org
    client = await _client_for_org(db, org_id)
    try:
        rows = await client.get_debt_report(DebtReportRequest(include_paid=include_paid))
    finally:
        await client.client.aclose()
    return {"debt_report": rows, "count": len(rows)}


async def _send_collection_sms(
    db, org_id: int, *, contact_id: int, message: str | None = None, **_kwargs,
) -> dict:
    """SMS גבייה ללקוח — שער רגולטורי: רק כשהארגון הפעיל תזכורות גבייה
    והגדיר שם שולח (opt-in). הודעת ברירת המחדל נבנית מהחוב בספרים
    המקומיים (אפס קריאות API לצורך הניסוח)."""
    from ..models import Contact, Organization
    from ..integrations.sumit_models import SMSRequest
    from .recurring_billing_service import _client_for_org

    org = db.query(Organization).filter(Organization.id == org_id).first()
    if org is None or not org.collection_reminders_enabled:
        return {"error": "תזכורות גבייה אינן מופעלות לארגון (נדרש opt-in רגולטורי בהגדרות)."}
    if not org.collection_sms_sender:
        return {"error": "לא הוגדר שם שולח SMS לארגון (collection_sms_sender)."}

    contact = db.query(Contact).filter(
        Contact.id == contact_id, Contact.organization_id == org_id,
    ).first()
    if contact is None:
        return {"error": f"איש קשר {contact_id} לא נמצא בארגון"}
    if not contact.phone:
        return {"error": f"לאיש הקשר {contact.name} אין מספר טלפון במערכת"}

    if not message:
        from .ledger_service import contact_card
        card = contact_card(db, org_id, contact_id) or {}
        balance = card.get("balance") or card.get("total_debt")
        if balance:
            message = (
                f"תזכורת ידידותית מ{org.name}: קיימת יתרה פתוחה על סך "
                f"{float(balance):,.0f} ש\"ח. נשמח להסדרה. תודה!"
            )
        else:
            return {"error": "לא נמצאה יתרת חוב פתוחה — אין מה לתזכר (honest-null)."}

    client = await _client_for_org(db, org_id)
    try:
        response = await client.send_sms(SMSRequest(
            phone_number=contact.phone,
            message=message,
            sender_name=org.collection_sms_sender,
        ))
    finally:
        await client.client.aclose()
    return {
        "status": response.status,
        "contact": contact.name,
        "phone": contact.phone,
        "message": message,
    }


# ------------------------------------------------------------------ #
# W3 גל 2 (20/08/2026) — כיסוי מלא של מתודות SUMIT העטופות.
# מקור האמת להכרעה פר-מתודה: services/sumit_tool_manifest.py; השער:
# tests/test_sumit_tool_coverage.py. כל הכלים כאן בונים קליינט דרך
# _client_for_org (מפתח מ-IntegrationConnection + מגביל אמיתי פר-ארגון,
# דפוס גל 1) וסוגרים אותו ב-finally.
# ------------------------------------------------------------------ #

async def _sumit_call(db, org_id: int, call):
    """הרצת קריאת SUMIT אחת בקליינט הארגון וסגירתו — דפוס גל 1 המשותף."""
    from .recurring_billing_service import _client_for_org
    client = await _client_for_org(db, org_id)
    try:
        return await call(client)
    finally:
        await client.client.aclose()


async def _get_customer_debt(db, org_id: int, *, customer_id: str, **_kwargs) -> dict:
    result = await _sumit_call(db, org_id, lambda c: c.get_debt(customer_id))
    return {"customer_id": customer_id, "debt": result.get("Debt"), "response": result}


# --- W3 גל 2 (המשך, 21/08/2026) — סטטוס עסקאות סליקה (מסוף אשראי) --- #
# get_billing_status/get_transaction נשארו ALREADY_COVERED (routes/
# payments.py) עד עכשיו; נחשפים כאן גם למושקו — אותו תחום "עסקאות
# סליקה" שכבר נחשף חלקית ב-get_reference_numbers. שני ה-endpoints אינם
# ב-PAID_ACTION_ENDPOINTS (קריאה חינמית, תחת המגביל הכללי). אם מודול
# הסליקה אינו מותקן בעסק — SUMIT מחזירה שגיאה, וזו עולה honest-null
# דרך ai_chat_service (בלי try/except מקומי, כמו שאר הכלים כאן).

async def _get_billing_status(db, org_id: int, *, transaction_id: str, **_kwargs) -> dict:
    result = await _sumit_call(db, org_id, lambda c: c.get_billing_status(transaction_id))
    return {"transaction_id": transaction_id, "response": result}


async def _get_transaction_status(db, org_id: int, *, transaction_id: str, **_kwargs) -> dict:
    result = await _sumit_call(db, org_id, lambda c: c.get_transaction(transaction_id))
    return {
        "transaction_id": result.transaction_id,
        "status": result.status,
        "amount": float(result.amount),
        "currency": result.currency,
    }


async def _get_next_document_number(db, org_id: int, *, document_type: str, **_kwargs) -> dict:
    number = await _sumit_call(
        db, org_id, lambda c: c.get_next_document_number(document_type),
    )
    return {"document_type": document_type, "next_document_number": number}


async def _set_next_document_number(
    db, org_id: int, *, document_type: str, next_number: int, **_kwargs,
) -> dict:
    from ..integrations.sumit_models import DocumentNumberRequest
    result = await _sumit_call(db, org_id, lambda c: c.set_next_document_number(
        DocumentNumberRequest(document_type=document_type, next_number=next_number),
    ))
    return {
        "status": "set",
        "document_type": document_type,
        "next_number": next_number,
        "response": result,
        "warning": "שינוי מספור משפיע על רצף המסמכים החוקי — אין ליצור חורים במספור.",
    }


def _serialize_sumit_document(doc) -> dict:
    return {
        "document_id": doc.document_id,
        "document_number": doc.document_number,
        "document_type": doc.document_type,
        "customer_id": doc.customer_id,
        "customer_name": doc.customer_name,
        "total_amount": float(doc.total_amount or 0),
        "vat_amount": float(doc.vat_amount or 0),
        "status": doc.status,
        "issue_date": doc.issue_date.isoformat() if doc.issue_date else None,
    }


async def _list_sumit_documents(
    db, org_id: int, *, document_type: str | None = None,
    from_date: str | None = None, to_date: str | None = None,
    limit: int = 20, **_kwargs,
) -> dict:
    from ..integrations.sumit_models import DocumentListRequest
    request = DocumentListRequest(
        document_type=document_type,
        from_date=_parse_date_safe(from_date),
        to_date=_parse_date_safe(to_date),
        limit=min(limit, 100),
    )
    docs = await _sumit_call(db, org_id, lambda c: c.list_documents(request))
    return {"count": len(docs), "documents": [_serialize_sumit_document(d) for d in docs]}


async def _move_document_to_books(db, org_id: int, *, document_id: str, **_kwargs) -> dict:
    result = await _sumit_call(
        db, org_id, lambda c: c.move_document_to_books(document_id),
    )
    return {
        "status": "moved_to_books",
        "document_id": document_id,
        "response": result,
        "warning": (
            "תיוק לספרים הוא רישום בלתי-הפיך: מסמך מתויק נכנס לדוחות "
            "ואינו ניתן לעריכה חופשית (חוק 7 ממרכז הידע — כל קובץ נשאר "
            "טיוטה עד 'שמירה כמסמך סופי')."
        ),
    }


async def _create_document_from_existing(db, org_id: int, *, document_id: str, **_kwargs) -> dict:
    clones = await _sumit_call(
        db, org_id, lambda c: c.create_document_from_existing(document_id),
    )
    return {
        "source_document_id": document_id,
        "created": [
            {
                "scheduled_document_id": r.scheduled_document_id,
                "date": r.date.isoformat() if r.date else None,
                "total": float(r.total),
            }
            for r in clones
        ],
        "note": "שכפול מסמך קיים למופע המתוזמן הבא — לא ניתן לתזמן מסמך מפרטים גולמיים.",
    }


# --- CRM --- #

def _serialize_entity(entity) -> dict:
    return {
        "entity_id": entity.entity_id,
        "folder_id": entity.folder_id,
        "fields": entity.fields,
    }


def _entity_request(folder_id: str, fields: dict):
    from ..integrations.sumit_models import EntityField, EntityRequest
    return EntityRequest(
        folder_id=folder_id,
        fields=[EntityField(field_name=k, field_value=v) for k, v in (fields or {}).items()],
    )


async def _list_crm_entities(
    db, org_id: int, *, folder_id: str, limit: int = 50, offset: int = 0, **_kwargs,
) -> dict:
    rows = await _sumit_call(
        db, org_id, lambda c: c.list_entities(folder_id, limit=min(limit, 100), offset=offset),
    )
    return {"count": len(rows), "entities": [_serialize_entity(e) for e in rows]}


async def _get_crm_entity(db, org_id: int, *, entity_id: str, **_kwargs) -> dict:
    entity = await _sumit_call(db, org_id, lambda c: c.get_entity(entity_id))
    return _serialize_entity(entity)


async def _count_crm_entity_usage(db, org_id: int, *, entity_id: str, **_kwargs) -> dict:
    count = await _sumit_call(db, org_id, lambda c: c.count_entity_usage(entity_id))
    return {"entity_id": entity_id, "usage_count": count}


async def _get_crm_entity_html(db, org_id: int, *, entity_id: str, **_kwargs) -> dict:
    html = await _sumit_call(db, org_id, lambda c: c.get_entity_print_html(entity_id))
    truncated = len(html) > 15000
    return {"entity_id": entity_id, "html": html[:15000], "truncated": truncated}


async def _get_crm_folder(db, org_id: int, *, folder_id: str, **_kwargs) -> dict:
    folder = await _sumit_call(db, org_id, lambda c: c.get_folder(folder_id))
    return {
        "folder_id": folder.folder_id,
        "folder_name": folder.folder_name,
        "field_definitions": folder.field_definitions,
    }


async def _list_crm_folders(db, org_id: int, **_kwargs) -> dict:
    folders = await _sumit_call(db, org_id, lambda c: c.list_folders())
    return {"folders": [
        {"folder_id": f.folder_id, "folder_name": f.folder_name} for f in folders
    ]}


async def _list_crm_views(db, org_id: int, *, folder_id: str, **_kwargs) -> dict:
    views = await _sumit_call(db, org_id, lambda c: c.list_views(folder_id))
    return {"folder_id": folder_id, "views": views}


async def _create_crm_entity(db, org_id: int, *, folder_id: str, fields: dict, **_kwargs) -> dict:
    entity = await _sumit_call(
        db, org_id, lambda c: c.create_entity(_entity_request(folder_id, fields)),
    )
    return {"status": "created", **_serialize_entity(entity)}


async def _update_crm_entity(
    db, org_id: int, *, entity_id: str, folder_id: str, fields: dict, **_kwargs,
) -> dict:
    entity = await _sumit_call(
        db, org_id, lambda c: c.update_entity(entity_id, _entity_request(folder_id, fields)),
    )
    return {"status": "updated", **_serialize_entity(entity)}


async def _archive_crm_entity(db, org_id: int, *, entity_id: str, **_kwargs) -> dict:
    result = await _sumit_call(db, org_id, lambda c: c.archive_entity(entity_id))
    return {"status": "archived", "entity_id": entity_id, "response": result}


async def _delete_crm_entity(db, org_id: int, *, entity_id: str, **_kwargs) -> dict:
    result = await _sumit_call(db, org_id, lambda c: c.delete_entity(entity_id))
    return {
        "status": "deleted",
        "entity_id": entity_id,
        "response": result,
        "warning": "מחיקה סופית אצל הספק — כשהישות בשימוש עדיף archive_crm_entity.",
    }


# --- אמצעי תשלום שמורים (לעולם לא פרטי כרטיס) --- #

async def _get_payment_methods(db, org_id: int, *, customer_id: str, **_kwargs) -> dict:
    methods = await _sumit_call(db, org_id, lambda c: c.get_payment_methods(customer_id))
    # בטיחות פלט: מוחזרים אך ורק שדות ממוסכים (4 ספרות אחרונות) — לעולם
    # לא PAN מלא. PaymentMethodResponse ממילא אינו נושא מספר מלא, וההיטל
    # המפורש כאן מבטיח שגם שינוי עתידי במודל לא ידלוף לצ'אט.
    return {"customer_id": customer_id, "payment_methods": [
        {
            "payment_method_id": m.payment_method_id,
            "type": m.type,
            "last_4_digits": m.last_4_digits,
            "expiry_date": m.expiry_date,
            "is_default": m.is_default,
        }
        for m in methods
    ]}


async def _set_payment_method(
    db, org_id: int, *, customer_id: str, payment_method_id: str, **_kwargs,
) -> dict:
    result = await _sumit_call(
        db, org_id, lambda c: c.set_payment_methods(customer_id, payment_method_id),
    )
    return {"status": "set", "customer_id": customer_id, "response": result}


async def _remove_payment_method(db, org_id: int, *, customer_id: str, **_kwargs) -> dict:
    result = await _sumit_call(
        db, org_id, lambda c: c.remove_payment_method(customer_id, ""),
    )
    return {
        "status": "removed",
        "customer_id": customer_id,
        "response": result,
        "warning": "ללא אמצעי שמור — הוראות קבע פעילות של הלקוח ייכשלו בחיוב הבא.",
    }


# --- סליקה בטוחה (אמצעי שמור בלבד) --- #

async def _charge_customer(
    db, org_id: int, *, customer_id: str, amount: float,
    description: str | None = None, payment_method_id: str | None = None,
    installments: int = 1, **_kwargs,
) -> dict:
    from decimal import Decimal
    from ..integrations.sumit_models import ChargeRequest

    if amount <= 0:
        return {"error": "סכום החיוב חייב להיות חיובי."}
    # card=None תמיד — הכלי בונה ChargeRequest ללא שדה הכרטיס; חיוב
    # אפשרי רק מאמצעי שמור/טוקן (payment_method), לעולם לא מפרטי כרטיס.
    charge = ChargeRequest(
        customer_id=customer_id,
        amount=Decimal(str(amount)),
        description=description,
        payment_method=payment_method_id,
        installments=installments,
    )
    payment = await _sumit_call(db, org_id, lambda c: c.charge_customer(charge))
    return {
        "payment_id": payment.payment_id,
        "transaction_id": payment.transaction_id,
        "amount": float(payment.amount),
        "status": payment.status,
        "authorization_number": payment.authorization_number,
        "last_4_digits": payment.last_4_digits,
        "warning": (
            "ביטול עסקת אשראי אפשרי רק ביום העסקה ובסכום מלא; אחרת נדרש "
            "זיכוי (חוק 16 ממרכז הידע)."
        ),
    }


async def _begin_payment_redirect(
    db, org_id: int, *, amount: float, description: str, return_url: str,
    customer_id: str | None = None, **_kwargs,
) -> dict:
    from decimal import Decimal
    if amount <= 0:
        return {"error": "סכום התשלום חייב להיות חיובי."}
    url = await _sumit_call(db, org_id, lambda c: c.begin_payment_redirect(
        Decimal(str(amount)), description, return_url, customer_id=customer_id,
    ))
    return {"payment_url": url, "amount": amount, "description": description}


async def _get_reference_numbers(
    db, org_id: int, *, transaction_ids: list[str], **_kwargs,
) -> dict:
    refs = await _sumit_call(
        db, org_id, lambda c: c.get_reference_numbers([str(t) for t in transaction_ids]),
    )
    return {"reference_numbers": refs}


# --- תקשורת --- #

async def _send_multiple_sms(
    db, org_id: int, *, messages: list[dict], **_kwargs,
) -> dict:
    """אותו שער רגולטורי כמו send_collection_sms — opt-in ושם שולח חובה."""
    from ..models import Organization
    from ..integrations.sumit_models import SMSRequest

    org = db.query(Organization).filter(Organization.id == org_id).first()
    if org is None or not org.collection_reminders_enabled:
        return {"error": "שליחת SMS אינה מופעלת לארגון (נדרש opt-in רגולטורי בהגדרות)."}
    if not org.collection_sms_sender:
        return {"error": "לא הוגדר שם שולח SMS לארגון (collection_sms_sender)."}
    if not messages:
        return {"error": "לא סופקו הודעות לשליחה."}

    requests = []
    for m in messages:
        phone, text = m.get("phone"), m.get("message")
        if not phone or not text:
            return {"error": "כל הודעה חייבת phone ו-message."}
        requests.append(SMSRequest(
            phone_number=str(phone), message=str(text),
            sender_name=org.collection_sms_sender,
        ))
    responses = await _sumit_call(db, org_id, lambda c: c.send_multiple_sms(requests))
    return {
        "sent": len(responses),
        "statuses": [r.status for r in responses],
    }


async def _send_fax(
    db, org_id: int, *, fax_number: str, document_base64: str, **_kwargs,
) -> dict:
    from ..integrations.sumit_models import FaxRequest
    result = await _sumit_call(db, org_id, lambda c: c.send_fax(FaxRequest(
        fax_number=fax_number, document_content=document_base64,
    )))
    return {"status": "sent", "fax_id": result.get("fax_id"), "fax_number": fax_number}


async def _create_ticket(
    db, org_id: int, *, subject: str, description: str,
    customer_id: str | None = None, **_kwargs,
) -> dict:
    from ..integrations.sumit_models import TicketRequest
    ticket = await _sumit_call(db, org_id, lambda c: c.create_ticket(TicketRequest(
        subject=subject, description=description, customer_id=customer_id,
    )))
    return {"ticket_id": ticket.ticket_id, "subject": ticket.subject, "status": ticket.status}


async def _list_mailing_lists(db, org_id: int, **_kwargs) -> dict:
    rows = await _sumit_call(db, org_id, lambda c: c.list_mailing_lists())
    return {"mailing_lists": rows}


async def _add_to_mailing_list(
    db, org_id: int, *, list_id: str, email: str, name: str | None = None, **_kwargs,
) -> dict:
    from ..integrations.sumit_models import EmailListRequest
    result = await _sumit_call(db, org_id, lambda c: c.add_to_mailing_list(
        EmailListRequest(list_id=list_id, email=email, name=name),
    ))
    return {"status": "added", "list_id": list_id, "email": email, "response": result}


async def _list_sms_senders(db, org_id: int, **_kwargs) -> dict:
    senders = await _sumit_call(db, org_id, lambda c: c.list_sms_senders())
    return {"senders": senders}


# --- מלאי, טריגרים ואימות בנק --- #

async def _list_stock(db, org_id: int, **_kwargs) -> dict:
    items = await _sumit_call(db, org_id, lambda c: c.list_stock())
    return {"count": len(items), "stock": [
        {"item_id": i.item_id, "name": i.name, "quantity": float(i.quantity)}
        for i in items
    ]}


async def _subscribe_trigger(
    db, org_id: int, *, trigger_type: str, webhook_url: str, **_kwargs,
) -> dict:
    if not str(webhook_url).startswith("https://"):
        return {"error": "webhook_url חייב להיות https — לא נרשם טריגר לכתובת לא מאובטחת."}
    result = await _sumit_call(
        db, org_id, lambda c: c.subscribe_trigger(trigger_type, webhook_url),
    )
    return {
        "status": "subscribed",
        "trigger_type": trigger_type,
        "webhook_url": webhook_url,
        "response": result,
        "note": "timeout טריגר: 10 שניות, 5 ניסיונות ואז השהיה; אין חתימה (חוק 27).",
    }


async def _unsubscribe_trigger(db, org_id: int, *, webhook_url: str, **_kwargs) -> dict:
    result = await _sumit_call(db, org_id, lambda c: c.unsubscribe_trigger(webhook_url))
    return {"status": "unsubscribed", "webhook_url": webhook_url, "response": result}


async def _verify_bank_account(
    db, org_id: int, *, bank_number: str, branch_number: str, account_number: str,
    **_kwargs,
) -> dict:
    """אימות פרטי חשבון בנק מול SUMIT — למשל לפני הוספת ספק לקובץ מס"ב.

    שירות המס"ב (masav_service) הוא בונה-קובץ טהור ללא קריאות רשת — חיבור
    ישיר היה מכניס תלות async לקוד סינכרוני; לכן האימות נחשף ככלי נפרד
    שמריצים לפני בניית הקובץ (הכרעת גל 2)."""
    from ..integrations.sumit_models import BankAccountVerification
    result = await _sumit_call(db, org_id, lambda c: c.verify_bank_account(
        BankAccountVerification(
            bank_number=str(bank_number),
            branch_number=str(branch_number),
            account_number=str(account_number),
        ),
    ))
    return {
        "bank_number": bank_number,
        "branch_number": branch_number,
        "account_number": account_number,
        "result": result,
    }


async def _search_contacts(db, org_id: int, *, query: str, contact_type: str | None = None, **_kwargs) -> dict:
    from .contact_service import search_contacts
    from ..models import ContactType
    contacts = search_contacts(
        db, org_id, query, contact_type=ContactType(contact_type) if contact_type else None,
    )
    return {"contacts": [
        {
            "id": c.id, "name": c.name,
            "contact_type": getattr(c.contact_type, "value", c.contact_type),
            "email": c.email, "phone": c.phone, "external_id": c.external_id,
        }
        for c in contacts
    ]}


async def _get_ledger_card(db, org_id: int, *, contact_id: int, **_kwargs) -> dict:
    from .ledger_service import contact_card
    card = contact_card(db, org_id, contact_id)
    return card if card is not None else {"error": "איש קשר לא נמצא"}


async def _get_trial_balance(db, org_id: int, *, start: str | None = None,
                             end: str | None = None, **_kwargs) -> dict:
    """מאזן בוחן — מחושב מה-ledger של רצף, **לא נמשך מ-SUMIT**.

    SUMIT אינה חושפת endpoint למאזן בוחן (ראו
    `docs/bookkeeper_kb/09-sumit-operations-map.md`), ואין בכך חיסרון:
    רצף מחזיקה הנהלת חשבונות כפולה משלה ומחשבת אותו מהנתונים שנמשכו
    בסנכרון היומי. שאלת משתמש לעולם אינה מייצרת קריאת API — זה מה
    שהוביל לחסימת ה-IP ב-13/08/2026.

    `balanced` הוא השדה שקובע אם אפשר להסתמך על המספר. מאזן שאינו
    מאוזן, או שנשען על מנות פתוחות, אינו סופי.
    """
    from .ledger_service import trial_balance

    report = trial_balance(
        db, org_id,
        start=_parse_date_safe(start), end=_parse_date_safe(end),
    )
    payload = report.as_dict() if hasattr(report, "as_dict") else dict(report)
    payload["source"] = "rezef_ledger"
    payload["balanced"] = bool(payload.get("balanced"))

    # SUMIT אינה חושפת קריאת מאזן בוחן בשום הרשאה, ולכן רצף **אינה
    # יכולה** לאמת תכנותית שהמספר תואם לספר הרשמי. הגרסה הראשונה קבעה
    # `is_final` על סמך חובה=זכות בלבד — וזה מדד את הדבר הלא-נכון:
    # מאזן יכול להיות מאוזן אצלנו ובכל זאת לא לתאום, למשל כשפקודה
    # נשלחה ב-createbatch, חזרה `executed_unverified`, ולא נקלטה.
    payload["sumit_parity"] = "not_checked"
    payload["is_final"] = bool(payload["balanced"]) and payload["sumit_parity"] == "verified"
    payload["not_final_reason"] = (
        "המספר מחושב מהספרים של רצף ו**לא הוצלב מול SUMIT**. SUMIT היא "
        "התוכנה המאושרת שמפיקה את הדיווח, ואין ב-API שלה קריאת מאזן — "
        "ההצלבה נעשית מול מאזן שמורידים מהפורטל. שים לב גם למנות פתוחות: "
        "מאזן שהופק כשהן פתוחות כולל אותן ואינו סופי. "
        "אין לדווח לפי מספר זה לפני הצלבה."
    )
    return payload


async def _get_balance_sheet(db, org_id: int, **kwargs) -> dict:
    """מאזן — אותה קריאה (`build_balance_sheet`) שמסך המאזן קורא. תחום ומקוצר."""
    from .moshko_analysis_tools import get_balance_sheet
    return await get_balance_sheet(db, org_id, **kwargs)


async def _compare_periods(db, org_id: int, **kwargs) -> dict:
    """השוואת תקופות — אותו `period_payload` שמאחורי /pnl, /budget, /cashflow."""
    from .moshko_analysis_tools import compare_periods
    return await compare_periods(db, org_id, **kwargs)


async def _get_financial_ratios(db, org_id: int, **kwargs) -> dict:
    """יחסים פיננסיים — נגזרים רק מהמאזן ומ-`period_payload`."""
    from .moshko_analysis_tools import get_financial_ratios
    return await get_financial_ratios(db, org_id, **kwargs)


async def _get_open_batches(db, org_id: int, **_kwargs) -> dict:
    """מנות פתוחות — **SUMIT אינה חושפת קריאת מנות בשום הרשאה.**

    honest-null: מחזיר `unavailable` עם סיבה, ולא רשימה ריקה. רשימה
    ריקה הייתה נקראת כ"אין מנות פתוחות" — קביעה שאין לה בסיס, והיא
    בדיוק סוג הטעות שמובילה לדווח לפי מאזן לא-סופי.
    """
    return {
        "status": "unavailable",
        "reason_he": (
            "SUMIT אינה חושפת קריאת מנות ב-API (מודול הספרים חושף "
            "createbatch בלבד). מצב המנות נבדק במסך 'כל המנות הפתוחות' "
            "בפורטל."
        ),
        "portal_path": "הנהלת חשבונות ← תנועות יומן ← כל המנות הפתוחות",
        "what_rezef_knows": (
            "רצף יודעת אילו פקודות היא שלחה ומתי, אך לא אם המנה נסגרה."
        ),
    }


async def _propose_books_batch(db, org_id: int, *, description: str,
                               **_kwargs) -> dict:
    """הצעת מנה לספרים — רישום **בלתי-הפיך** אצל הספק.

    אינו מבצע. יוצר הצעה שדורשת אישור מפורש, לפי חוזה
    `IRREVERSIBLE_ACTION_CONTROL.md`. הביצוע עצמו עובר ב-adapter
    שצורך payload מאושר ושמור, תופס ביצוע פעם אחת, ועוצר ב-
    `executed_unverified` — כי אין readback.
    """
    return {
        "status": "proposed",
        "action_type": "books_batch",
        "description": description,
        "requires_owner_approval": True,
        "irreversible": True,
        "note_he": (
            "יצירת מנה היא רישום לספרים. אחרי הביצוע לא ניתן לאמת "
            "תכנותית שהמנה נקלטה — נדרש אימות בפורטל, וסגירתה ידנית."
        ),
    }


async def _get_vat_position(db, org_id: int, **_kwargs) -> dict:
    from .financial_synthesis import compute_vat_position
    return compute_vat_position(db, org_id)


async def _get_cashflow(db, org_id: int, weeks: int = 12, **_kwargs) -> dict:
    from .dashboard_service import DashboardService
    return {"projection": DashboardService(db, org_id).get_cashflow_projection(weeks=weeks)}


async def _list_invoices(db, org_id: int, status: str | None = None, limit: int = 20, **_kwargs) -> dict:
    from .document_issuance_service import DocumentIssuanceService
    service = DocumentIssuanceService(db, org_id)
    return {"documents": service.list_documents(status=status, limit=limit)}


async def _get_engine_status(db, org_id: int, **_kwargs) -> dict:
    from . import engine_service
    from .kb_loader import kb_index
    result = engine_service.status(db, org_id)
    # kb_files_available: a cheap, org-agnostic presence check so prod can be
    # verified to have the KB actually packaged (see kb_lookup) — 0 rather
    # than a missing key when the KB isn't available, honest-null style.
    idx = kb_index()
    result["kb_files_available"] = idx.get("file_count", 0) if idx.get("available") else 0
    return result


async def _create_payment_link(db, org_id: int, *, invoice_id: int, approval_id: int | None = None, **_kwargs) -> dict:
    from .collection_settlement import CollectionSettlementService
    if approval_id is None:
        raise ValueError("Create and approve an invoice-linked collection request first")
    service = CollectionSettlementService(db, org_id)
    request = service._request(approval_id)
    if request.payload['invoice_id'] != invoice_id or request.payload['payment_channel'] != 'sumit':
        raise ValueError("Approval is for a different invoice or payment channel")
    return await service.execute(approval_id)


async def _create_bank_payment_request(
    db, org_id: int, *, invoice_id: int | None = None,
    approval_id: int | None = None, **_kwargs,
) -> dict:
    from .collection_settlement import CollectionSettlementService
    if invoice_id is None or approval_id is None:
        raise ValueError("Create and approve an invoice-linked collection request first")
    service = CollectionSettlementService(db, org_id)
    request = service._request(approval_id)
    if request.payload['invoice_id'] != invoice_id or request.payload['payment_channel'] != 'open_finance':
        raise ValueError("Approval is for a different invoice or payment channel")
    return await service.execute(approval_id)


async def _connect_bank_account(
    db,
    org_id: int,
    *,
    psu_id: str | None = None,
    psu_corporate_id: str | None = None,
    provider_ids: list[str] | None = None,
    **_kwargs,
) -> dict:
    from .open_finance_onboarding import start_bank_connection

    result = await start_bank_connection(
        db, org_id,
        psu_id=psu_id, psu_corporate_id=psu_corporate_id, provider_ids=provider_ids,
    )
    result["note"] = "יש לשלוח ללקוח את הקישור (connect_url) להשלמת מסע ההסכמה מול הבנק."
    return result


def _parse_date_safe(value: str | None):
    """Best-effort ISO date parse for model-supplied filter args. A read tool
    executes inline in the chat loop with no surrounding try/except (unlike
    write tools, which are only ever run from confirm_action's ValueError
    guard) — a malformed string here must not raise and turn into an
    unhandled 500; it's simply treated as "no filter" instead."""
    from datetime import date as date_type
    if not value:
        return None
    try:
        return date_type.fromisoformat(value)
    except (ValueError, TypeError):
        return None


async def _list_expenses(
    db, org_id: int, *, status: str | None = None, category: str | None = None,
    from_date: str | None = None, to_date: str | None = None, supplier: str | None = None,
    **_kwargs,
) -> dict:
    """הצגת הוצאות — קריאה בלבד. עד 50 שורות מוחזרות, אך count/totals
    משקפים את כל הסט המסונן (לא רק את 50 השורות המוצגות)."""
    from sqlalchemy import func
    from ..models import Expense

    q = db.query(Expense).filter(Expense.organization_id == org_id)
    if status:
        q = q.filter(Expense.status == status)
    if category:
        q = q.filter(Expense.category == category)
    parsed_from = _parse_date_safe(from_date)
    if parsed_from:
        q = q.filter(Expense.expense_date >= parsed_from)
    parsed_to = _parse_date_safe(to_date)
    if parsed_to:
        q = q.filter(Expense.expense_date <= parsed_to)
    if supplier:
        q = q.filter(Expense.supplier_name.ilike(f"%{supplier}%"))

    count = q.count()
    total_amount, total_vat = q.with_entities(
        func.sum(Expense.amount), func.sum(Expense.vat_amount)
    ).first()
    rows = q.order_by(Expense.expense_date.desc()).limit(50).all()

    return {
        "count": count,
        "totals": {
            "amount": round(float(total_amount or 0), 2),
            "vat": round(float(total_vat or 0), 2),
        },
        "expenses": [
            {
                "id": e.id,
                "supplier": e.supplier_name,
                "amount": float(e.amount or 0),
                "vat": float(e.vat_amount or 0),
                "date": e.expense_date.isoformat() if e.expense_date else None,
                "category": e.category,
                "status": e.status,
            }
            for e in rows
        ],
    }


async def _get_pcn874_readiness(db, org_id: int, **_kwargs) -> dict:
    from .expense_filing_service import ExpenseFilingService
    return ExpenseFilingService(db, organization_id=org_id).pcn874_readiness()


async def _create_expense_category(
    db, org_id: int, *, key: str, name_he: str, keywords: list[str] | None = None, **_kwargs,
) -> dict:
    from . import expense_category_service
    return expense_category_service.create_category(
        db, org_id, key=key, name_he=name_he, keywords=keywords,
    )


async def _set_expense_category(db, org_id: int, *, expense_id: int, category: str, **_kwargs) -> dict:
    """שינוי קטגוריה דרך מושקו — סוגר את לולאת הלמידה: כל תיקון בשיחה נרשם
    גם כ-classifier_feedback (record_classifier_feedback הקיים, ר'
    manual_reconciliation.py — לא משוכפל כאן), כך שתיקון חוזר של אותו ספק
    הופך בהמשך לכלל נלמד שהמסווג צורך (expense_classifier.classify_expense
    עם learned_rules, ר' חבילה I 2026-07-27).

    סדר הפעולות קריטי: record_classifier_feedback רץ *ראשון* כי הוא זה
    שקורא את exp.category הנוכחי (האמיתי, טרם השינוי) כ-old_category — אם
    update_expense היה רץ קודם, old_category שנרשם היה כבר שווה ל-new
    category והפידבק היה חסר-משמעות. update_expense רץ אחריו רק כדי
    לחשב מחדש שדות נגזרים (vat_claimable/ניכוי) לפי הקטגוריה החדשה — הוא
    אינו כותב יותר ל-classifier_feedback, כדי לא לשכפל את לוגיקת הלמידה."""
    from .expense_filing_service import ExpenseFilingService
    from .manual_reconciliation import ManualReconciliationService
    from .expense_classifier import VALID_CATEGORIES
    from . import expense_category_service

    valid_keys = VALID_CATEGORIES | expense_category_service.org_category_keys(db, org_id)
    if category not in valid_keys:
        raise ValueError(f"קטגוריה לא מוכרת: {category}")

    ManualReconciliationService(db, org_id).record_classifier_feedback(
        entity_id=expense_id, entity_type="expense", corrected_category=category,
    )
    service = ExpenseFilingService(db, organization_id=org_id)
    return service.update_expense(expense_id, {"category": category})


async def _get_learned_rules(db, org_id: int, **_kwargs) -> dict:
    """מה מושקו למד על סיווג הוצאות מתיקוני משתמש קודמים — לכל כלל: ספק,
    קטגוריה, וכמה תיקונים ביססו אותו (סף: 3). כולל גם ספקים שעדיין מתחת
    לסף כדי שהמשתמש יראה — ויוכל לתקן — גם מה שעוד לא הפך לכלל בפועל."""
    from .classifier_ml_training import ClassifierMLTrainingService

    result = ClassifierMLTrainingService(db, org_id).get_learned_rules()
    rules = [
        {
            "supplier": supplier,
            "category": info["category"],
            "correction_count": info["correction_count"],
        }
        for supplier, info in result["rules"].items()
    ]
    return {
        "learned_rules": rules,
        "below_threshold": result["below_threshold"],
        "min_corrections_required": result["min_corrections"],
    }


async def _classify_pending_expenses(db, org_id: int, **_kwargs) -> dict:
    from .expense_filing_service import ExpenseFilingService
    return ExpenseFilingService(db, organization_id=org_id).classify_pending()


async def _propose_expense_filing(db, org_id: int, *, expense_id, reason, _user_id=None, _channel='web', **_kwargs) -> dict:
    from .expense_filing_workflow import ExpenseFilingWorkflow
    return ExpenseFilingWorkflow(db, org_id).propose(expense_id, actor_id=_user_id, reason=reason, channel=_channel)


async def _file_expense(db, org_id: int, *, expense_id: int, approval_id=None, _user_id=None, **_kwargs) -> dict:
    """Execute a signed immutable source proposal; never equate acknowledgement with books."""
    from .expense_filing_service import ExpenseFilingService
    service = ExpenseFilingService(db, organization_id=org_id)
    return await service.file_to_sumit(expense_id, approval_id=approval_id, actor_id=_user_id)


async def _get_saved_reports(db, org_id: int, **_kwargs) -> dict:
    from .report_builder_service import ReportBuilderService
    service = ReportBuilderService(db, org_id)
    return {'organization_id': org_id, 'sync_triggered': False,
        'templates': [{'template_id': t.template_id, 'name': t.name, 'report_type': t.report_type,
            'version': t.version} for t in service.get_templates()[:100]],
        'schedules': [{'schedule_id': s.schedule_id, 'name': s.name, 'next_run': s.next_run,
            'is_active': s.is_active, 'delivery_method': s.delivery_method} for s in service.get_schedules()[:100]],
        'history': [{'execution_id': r.execution_id, 'status': r.status, 'started_at': r.started_at,
            'error_message': r.error_message, 'report_id': r.result.report_id if r.result else None}
            for r in service.get_execution_history(limit=20)],
        'official_books_verified': False, 'source_completeness': 'not_verified'}


async def _review_document_source(db, org_id: int, *, document_id, version, fields, reason,
                                  _user_id=None, **_kwargs) -> dict:
    from .document_intake import DocumentIntakeService
    return DocumentIntakeService(db, org_id).review(document_id, expected_version=version,
        fields=fields, reason=reason, actor_id=_user_id)


async def _derive_document_sources(db, org_id: int, *, parents, outputs, reason, _user_id=None, **_kwargs) -> dict:
    from .document_derivation import DocumentDerivationService
    return DocumentDerivationService(db, org_id).derive(parents=parents, outputs=outputs,
        reason=reason, actor_id=_user_id)


async def _get_expense_intake_status(db, org_id: int, **_kwargs) -> dict:
    """כמה קבלות נקלטו היום דרך הצ'אט מול התקרה היומית, וכמה טיוטות
    ממתינות לתיוק — קריאה בלבד, ללא הרצת LLM/תיוק."""
    from ..config import settings
    from ..models import Expense
    from .chat_expense_intake import count_receipts_today
    from .document_intake import DocumentIntakeService

    intake_today = count_receipts_today(db, org_id, "telegram")
    pending_filing = (
        db.query(Expense)
        .filter(Expense.organization_id == org_id, Expense.status == "pending")
        .count()
    )
    return {
        "intake_today": intake_today,
        "daily_limit": settings.chat_receipt_daily_limit,
        "intake_enabled": settings.chat_receipt_intake_enabled,
        "pending_filing": pending_filing,
        "source_documents": DocumentIntakeService(db, org_id).list_documents(limit=20),
    }


async def _query_bank_transactions(
    db, org_id: int, *, date_from: str | None = None, date_to: str | None = None,
    search: str | None = None, txn_type: str | None = None, direction: str | None = None,
    only_unmatched: bool = False, limit: int = 50, **_kwargs,
) -> dict:
    from .bank_query_service import query_bank_transactions
    return query_bank_transactions(
        db, org_id, date_from=date_from, date_to=date_to, search=search,
        txn_type=txn_type, direction=direction, only_unmatched=only_unmatched, limit=limit,
    )


async def _get_bank_position(db, org_id: int, **_kwargs) -> dict:
    from .bank_query_service import get_bank_position
    return get_bank_position(db, org_id)


async def _get_missing_documents(db, org_id: int, *, date_from: str | None = None, **_kwargs) -> dict:
    from .bank_query_service import classify_missing_documents
    return classify_missing_documents(db, org_id, date_from=date_from)


async def _get_bank_expense_gap_alerts(db, org_id: int, **_kwargs) -> dict:
    from .bank_expense_gap import list_open_alerts
    return list_open_alerts(db, org_id)


async def _get_suppliers_missing_invoices(
    db, org_id: int, *, date_from: str | None = None, date_to: str | None = None, **_kwargs,
) -> dict:
    """ספקים ששולם להם ללא מסמך הוצאה/חשבונית תואם — אגרגציה ברמת ספק
    מעל bank_expense_gap.suppliers_missing_invoices. ברירת מחדל: 90 הימים
    האחרונים. מחזיר עד 20 ספקים מובילים (לפי סכום)."""
    from datetime import date as date_type, timedelta

    from .bank_expense_gap import suppliers_missing_invoices

    def _parse(s: str | None):
        if not s:
            return None
        try:
            return date_type.fromisoformat(s)
        except ValueError:
            return None

    parsed_to = _parse(date_to) or date_type.today()
    parsed_from = _parse(date_from) or (parsed_to - timedelta(days=90))

    result = suppliers_missing_invoices(db, org_id, parsed_from, parsed_to)
    result["suppliers"] = result["suppliers"][:20]
    return result


async def _get_credit_line_status(db, org_id: int, days: int = 30, **_kwargs) -> dict:
    """מסגרת אשראי בנקאית — עד מתי צפויה חריגה/התקרבות למסגרת, על בסיס
    הליכת יתרה יומית מול Account.credit_limit הידוע (org-level, לא לפי
    חשבון בודד — ראו הסתייגות credit_line_service)."""
    from .credit_line_service import get_credit_line_status
    return get_credit_line_status(db, org_id, days=days)


_FORECAST_TOP_ITEMS = 8


def _compact_forecast(forecast: dict | None) -> dict | None:
    """The tab's numbers without the per-week item lists, so the answer fits the chat."""
    if not forecast:
        return None
    items = [
        dict(item, week_start=week["start"])
        for week in forecast.get("weeks") or [] for item in week.get("items") or []
        if item.get("date")
    ]
    items.sort(key=lambda item: abs(item.get("amount") or 0), reverse=True)
    return {
        "label": forecast.get("label"),
        "opening": forecast.get("opening"),
        "first_breach": forecast.get("first_breach"),
        "overdue": forecast.get("overdue") or [],
        "missing": forecast.get("missing") or [],
        "run_rate": forecast.get("run_rate"),
        "weeks": [
            {key: week.get(key) for key in ("start", "end", "in", "out", "closing", "limit", "headroom")}
            for week in forecast.get("weeks") or []
        ],
        "largest_dated_items": items[:_FORECAST_TOP_ITEMS],
    }


async def _get_cash_forecast(db, org_id: int, slug: str | None = None, _today=None, _user_id=None,
                             **_kwargs) -> dict:
    """תזרים חזוי 13 שבועות — אותם מספרים כמו לשונית "תזרים חזוי" ב-/d/.

    Only a dashboard whose primary organization is the chat's organization (a
    SUPER_ADMIN's reach over every dashboard does not widen what a chat reads),
    and only one the caller may read: the same role check as send_report."""
    from datetime import date, timedelta

    from ..models import ClientDashboard, User
    from .dashboards import multi_entity, view_model
    from .dashboards.service import READ_ROLES, role_for

    user = db.query(User).filter_by(id=_user_id).first() if _user_id else None
    query = db.query(ClientDashboard).filter(
        ClientDashboard.primary_organization_id == org_id, ClientDashboard.status != "archived",
    )
    if slug:
        query = query.filter(ClientDashboard.slug == slug)
    dashboard = next(
        (row for row in query.order_by(ClientDashboard.id).all() if role_for(db, user, row) in READ_ROLES),
        None,
    )
    if dashboard is None:
        return {
            "status": "unknown",
            "message": "אין דשבורד /d/ שהארגון הזה הוא הישות הראשית בו, ולכן אין תזרים חזוי. "
                       "אפשר לענות רק מהכלים האחרים, ולומר שהתחזית חסרה.",
            "provider_calls": 0,
        }
    today = _today or date.today()
    view = multi_entity.build_dashboard_view(
        db, dashboard, today - timedelta(days=200), today, plan=view_model.plan_payload(db, dashboard.id),
    )
    sections = view.get("entities") or []
    return {
        "status": "ready",
        "dashboard": dashboard.slug,
        "as_of": today.isoformat(),
        "entities": [_compact_forecast((section.get("view") or {}).get("cash_forecast")) for section in sections],
        "combined": _compact_forecast((view.get("combined") or {}).get("cash_forecast")) if len(sections) > 1 else None,
        "note": "headroom = מסגרת + יתרה צפויה; null = לא ידוע (חסר נתון, ראה missing), לא אפס. "
                "סכום של סיום הלוואה הוא מרבי. קצב ריצה הוא ממוצע 3 חודשים מלאים.",
        "provider_calls": 0,
    }


_CHAT_DASHBOARD_ACCESS = ("members", "link")


async def _list_dashboards(db, org_id: int, _user_id=None, **_kwargs) -> dict:
    """The /d/ dashboards of the chat's organization that the caller may read.

    Primary organization only, like get_cash_forecast: a SUPER_ADMIN's reach
    over every dashboard does not widen what a chat lists."""
    from ..models import ClientDashboard, User
    from .dashboards.service import READ_ROLES, role_for

    user = db.query(User).filter_by(id=_user_id).first() if _user_id else None
    rows = (
        db.query(ClientDashboard)
        .filter(ClientDashboard.primary_organization_id == org_id, ClientDashboard.status != "archived")
        .order_by(ClientDashboard.id).all()
    )
    return {
        "dashboards": [
            {"slug": row.slug, "title": row.title, "status": row.status,
             "access_mode": row.access_mode, "path": f"/d/{row.slug}"}
            for row in rows if role_for(db, user, row) in READ_ROLES
        ],
        "note": "דשבורד בטיוטה (draft) נראה רק לבעלים. הפעלה, שיתוף, הוספת ישות קשורה "
                "ושיוך חשבונות נעשים במסך 'דשבורדים' באפליקציה.",
        "provider_calls": 0,
    }


async def _create_dashboard(db, org_id: int, *, slug: str, title: str, template: str = "generic",
                            access_mode: str = "members", _user_id=None, **_kwargs) -> dict:
    """A draft /d/ dashboard for the chat's organization. Raises ValueError on
    every outcome that did not create one (see _memory for why)."""
    from ..models import User
    from .dashboards.service import DashboardError, create_dashboard

    if access_mode not in _CHAT_DASHBOARD_ACCESS:
        raise ValueError("מצב גישה מהשיחה: members או link בלבד. דשבורד ציבורי נפתח רק מהאפליקציה.")
    user = db.query(User).filter_by(id=_user_id).first() if _user_id else None
    if user is None:
        raise ValueError("לא זוהה משתמש מבצע")
    try:
        row = create_dashboard(db, user, organization_id=org_id, slug=slug, title=title,
                               template=template, access_mode=access_mode)
    except DashboardError as exc:
        db.rollback()
        raise ValueError(exc.message_he) from exc
    return {
        "status": "created", "slug": row.slug, "title": row.title, "dashboard_status": row.status,
        "path": f"/d/{row.slug}",
        "next_step": "הדשבורד נוצר כטיוטה. הפעלה, שיתוף ושיוך חשבונות במסך 'דשבורדים' באפליקציה.",
        "provider_calls": 0,
    }


async def _get_ar_health(db, org_id: int, months: int = 12, target_dso: int = 30, **_kwargs) -> dict:
    """בריאות גבייה — מגמת DSO אמיתית (ממוצע ימי-תשלום בפועל) + סיכומי
    סיכון/גבייה מדוח הגיול. לא כולל את פירוט הלקוחות המלא (זמין דרך
    get_ar_aging) — רק המדדים המצטברים."""
    from .ar_service import AccountsReceivableService

    svc = AccountsReceivableService(db, org_id)
    dso_trend = svc.get_dso_trend(months=months, target_dso=target_dso)
    aging = svc.get_aging_report()
    return {
        "dso_trend": dso_trend,
        "current_dso": dso_trend[-1]["dso"] if dso_trend else None,
        "target_dso": target_dso,
        "total_receivables": aging.total_receivables,
        "weighted_average_days": aging.weighted_average_days,
        "risk_summary": aging.risk_summary,
        "collection_summary": aging.collection_summary,
    }


async def _get_cfo_insights(
    db, org_id: int, *, status: str = "active", severity: str | None = None,
    limit: int = 20, **_kwargs,
) -> dict:
    """תובנות CFO קיימות (persisted CfoInsight) — קריאה בלבד מהמאגר; אינו
    מריץ ניתוח מלא (run_analysis) כברירת מחדל, כדי לא להריץ עיבוד כבד על
    כל שאלת צ'אט."""
    from .cfo_brain_service import CFOBrainService
    insights = CFOBrainService(db, org_id).list_insights(
        status=status, severity=severity, limit=limit,
    )
    return {"insights": insights}


async def _get_daily_brief(db, org_id: int, **_kwargs) -> dict:
    """בריף הבוקר של היום (טקסט טהור) — אותו תוכן שנשלח באימייל/SMS,
    מבוסס DailySnapshot/CfoInsight קיימים; אינו מריץ מחזור-בוקר חדש."""
    from datetime import date
    from .morning_brief_service import compose_brief, render_hebrew

    brief = compose_brief(db, org_id, date.today())
    subject, text, _html = render_hebrew(brief)
    return {"subject": subject, "text": text}


async def _get_tax_estimate(
    db, org_id: int, *, year: int | None = None, month: int | None = None, **_kwargs,
) -> dict:
    """אומדן מקדמת מס גס — לא תחליף לחישוב מחייב. חובה method+caveat+
    confidence=low בפלט (הכרעת מועצה 2026-07-26: אף אומדן מס בלי הסתייגות
    מפורשת)."""
    from datetime import date
    from .tax_service import TaxComplianceService

    today = date.today()
    y = year or today.year
    m = month or today.month
    advance = TaxComplianceService(db, org_id).calculate_tax_advance(y, m)
    return {
        "period": advance.period,
        "due_date": advance.due_date,
        "calculated_amount": advance.calculated_amount,
        "previous_payments": advance.previous_payments,
        "remaining_amount": advance.remaining_amount,
        "payment_status": advance.payment_status,
        "method": "רווח שנתי מוערך × שיעור מס חברות ÷ 12",
        "caveat": (
            "אומדן גס — ללא מדרגות מס ליחיד, ללא נתוני שומה; לחישוב מחייב "
            "יש לפנות לרו\"ח."
        ),
        "confidence": "low",
    }


async def _verify_filing(
    db, org_id: int, *, year: int, month: int, months: int = 1,
    basis: str = "document", **_kwargs,
) -> dict:
    """אימות משולש (3 בדיקות בלתי-תלויות) של דיווח המע"מ לתקופה — קריאה
    בלבד, יש להריץ לפני כל שידור בפועל לרשות."""
    from .filing_verification import verify_filing
    return verify_filing(db, org_id, year, month, months=months, basis=basis)


async def _get_sumit_budget_status(db, org_id: int, **_kwargs) -> dict:
    """כמה קריאות SUMIT נשארו החודש/היום — מהמונים העמידים ב-DB בלבד.

    תוכנית ההפעלה 19/08/2026 סעיף 4.1: אפס קריאות API — הקריאה היחידה
    היא ל-provider_request_budgets המקומי, ולכן מותר לשאול כמה שרוצים.
    """
    from datetime import datetime, timezone

    from ..config import settings
    from ..models import ProviderRequestBudget
    from .sumit_request_budget import _utc_windows

    now = datetime.now(timezone.utc)
    _, day_start, month_start = _utc_windows(now)

    def _used(scope_key: str, window_kind: str, window_start) -> int:
        row = db.query(ProviderRequestBudget).filter_by(
            provider="sumit", scope_key=scope_key,
            window_kind=window_kind, window_start=window_start,
        ).first()
        return int(row.used) if row else 0

    month_limit = settings.sumit_test_monthly_request_limit
    day_limit = settings.sumit_org_daily_request_limit
    paid_limit = settings.sumit_test_monthly_paid_action_limit
    month_used = _used(f"org:{org_id}", "month", month_start)
    day_used = _used(f"org:{org_id}", "day", day_start)
    paid_used = _used(f"paid:org:{org_id}", "month", month_start)

    return {
        "environment": settings.sumit_environment,
        "month": {
            "limit": month_limit, "used": month_used,
            "remaining": max(0, month_limit - month_used),
        },
        "day": {
            "limit": day_limit, "used": day_used,
            "remaining": max(0, day_limit - day_used),
        },
        "paid_month": {
            "limit": paid_limit, "used": paid_used,
            "remaining": max(0, paid_limit - paid_used),
        },
        "source": "local_db",
        "note": (
            "המונים נאכפים fail-closed בשכבת הרשת; התקרות הן פר-ארגון "
            "(חודשי/יומי) והשאילתה הזו עצמה אינה צורכת קריאת API."
        ),
        # שכבת העלות (מאמר 5507895): הקאונטר יודע תמיד אם חורגים ומה
        # העלות. included = מדידת הספק האחרונה (listquotas); בלי מחיר
        # פעולה מוגדר — כמויות ונוסחה בלבד, אפס שקלים מומצאים.
        "cost": _budget_cost_section(
            db, org_id,
            paid_used=paid_used, month_used=month_used,
        ),
    }


def _budget_cost_section(db, org_id: int, *, paid_used: int, month_used: int) -> dict:
    from ..config import settings
    from . import sumit_pricing
    from .sumit_quota import load_latest_snapshot

    snapshot = None
    try:
        snapshot = load_latest_snapshot(db, org_id)
    except Exception:
        snapshot = None

    section: dict = {"pricing_model": dict(sumit_pricing.PRICING_MODEL_SUMMARY)}
    if snapshot is not None:
        estimate = sumit_pricing.estimate_costs(
            actions_used=snapshot.used,
            actions_included=snapshot.limit,
            api_calls_used=month_used,
            action_price_ils=settings.sumit_plan_action_price_ils,
        )
        section["provider_measurement"] = {
            "used": snapshot.used, "included": snapshot.limit,
            "measured_at": snapshot.measured_at.isoformat(),
        }
        section["estimate"] = estimate
        if estimate["actions_overage"] > 0 or estimate["api_calls_overage"] > 0:
            section["warning"] = (
                "חריגה מהמכסה הכלולה — כל פעולה נוספת מחויבת לאמצעי התשלום "
                "של חברת הלקוח."
            )
    else:
        section["provider_measurement"] = None
        section["estimate"] = None
        section["note"] = (
            "אין מדידת מכסה טרייה מהספק (הרענון היומי טרם רץ) — אומדן עלות "
            "יוצג אחרי המדידה הראשונה. פעולות בתשלום ממילא חסומות בלי מדידה."
        )
    return section


async def _prepare_vat_filing(
    db, org_id: int, *, year: int, month: int, months: int = 1,
    basis: str = "document", **_kwargs,
) -> dict:
    """הכנת דוח מע"מ לשידור ידני — הכל מה-DB המקומי, אפס קריאות API.

    תוכנית ההפעלה 19/08/2026 סעיף 4.3: מושקו מרכיב את הדוח, מריץ אימות
    משולש ובודק מוכנות PCN874 — והשידור עצמו נשאר ידני של הבעלים ב-SUMIT
    (הגבול הקשיח: רצף לא משדרת לרשות המסים).
    """
    from .daily_reports_service import vat_report_period
    from .expense_filing_service import ExpenseFilingService
    from .filing_verification import verify_filing

    report = vat_report_period(db, org_id, year, month, months=months, basis=basis)
    verification = verify_filing(
        db, org_id, year, month, months=months, basis=basis,
    )
    try:
        pcn_readiness = ExpenseFilingService(
            db, organization_id=org_id,
        ).pcn874_readiness()
    except Exception as exc:  # honest-null: אי-ידיעה מדווחת, לא מוסתרת
        pcn_readiness = {"error": str(exc)}

    checks = verification.get("checks", [])
    all_passed = bool(checks) and all(c.get("passed") for c in checks)
    return {
        "period": {"year": year, "month": month, "months": months},
        "report": report,
        "verification": verification,
        "pcn874_readiness": pcn_readiness,
        "ready_to_transmit": all_passed,
        "transmission": "manual_only",
        "notice": (
            "רצף אינה משדרת לרשות המסים. אם כל הבדיקות ירוקות — הבעלים "
            "משדר ידנית בפורטל SUMIT (דיווח חכם), ובמסלול הבדיקות הנוכחי "
            "אין חיבור לרשות המסים כלל."
        ),
        # מסלול השידור המלא בפורטל (מאמר 8818603 — "דיווחים מקוונים
        # לרשויות API"): קיים שידור מקוון אמיתי דרך SUMIT, כולל מרוכז.
        "sumit_online_filing_guide": {
            "flow": (
                "שמירת הדיווח ← 'מעבר לדיווח חכם!' ← 'שידור מקוון לרשות "
                "המסים (API)' ← אישור הדיווח ← 'שידור דיווח לרשויות' ← "
                "'שידור הדיווחים'. בהצלחה — הרשות מחזירה אישור PDF שנשמר בדיווח."
            ),
            "batch": (
                "שידור מרוכז רב-תיקים (מאמר 9923083): ניהול המשרד ← "
                "'דיווחים לשידור' ← שידור מע\"מ/מקדמות אוטומטי ← סימון תיקים."
            ),
            "constraints": [
                "שידור עד המועד האחרון לדיווח בלבד — איחור גורר ריבית/חסימה",
                "שוטף בלבד — תקופה רטרואקטיבית שאינה ברצף תיכשל",
                "מקדמות ב-API: אין תשלום עודף/חסר ואין תיק שותפות",
                "חיוב ב-API עלול שלא להתבצע בבנק — לוודא מול הבנק אחרי שידור",
                "ניתן לשדר גם החזר מע\"מ; פריסת תשלומים רק בהרשאה לחיוב חשבון",
            ],
            "source": "docs/sumit_help_kb/09-books-periodic-reporting.md",
        },
    }


async def _kb_lookup(db, org_id: int, *, query: str | None = None, **_kwargs) -> dict:
    """מרכז ידע חשבונאי/מיסויי (docs/bookkeeper_kb + docs/sumit_help_kb).

    מ-17/08/2026 החיפוש עובר דרך `kb_index` — אחזור אינדקסי מה-DB במקום
    סריקת regex על הקבצים בכל בקשה. `kb_index.search` נופל אוטומטית חזרה
    לקבצים כשהאינדקס ריק (סביבה חדשה, זריעה שטרם רצה), ולכן זו אינה
    נקודת כשל חדשה.

    אין query -> אינדקס המרכזים (כמו rezef_kb.get_topic(None)).
    honest-null אם ה-KB לא ארוז בסביבה זו.
    """
    from .kb_index import search as index_search
    from .kb_loader import kb_index
    if not query or not query.strip():
        return kb_index()
    return index_search(query)


async def _get_bank_reconciliation(db, org_id: int, **_kwargs) -> dict:
    """מצב ההתאמות בין תנועות הבנק למסמכי ההנה"ח.

    **קריאה בלבד** (`persist=False`). התאמה היא רישום שמשנה נתונים,
    ולכן היא אינה נעשית כתופעת-לוואי של שאלה בצ'אט — אחרת "מה מצב
    ההתאמות?" היה מבצע התאמות. שינוי מצב עובר במסלול האישור.

    שני הצדדים מדווחים תמיד: "X הותאמו" בלי "Y לא" מסתיר בדיוק את מה
    שמנהל החשבונות מחפש.
    """
    from .bank_reconciliation import reconcile_organization

    result = reconcile_organization(db, org_id, persist=False)
    matches = result.get("matches") or []
    # תוקן 18/08/2026: המפתח האמיתי מהמנוע הוא unmatched_txns (ר'
    # bank_reconciliation.reconcile). "unmatched"/"unmatched_bank" אינם
    # קיימים בתשובה — הכלי דיווח unmatched=0 **תמיד**, מאז שנבנה,
    # והבטחת "X הותאמו, Y לא" הופרה מהיום הראשון. נתפס רק ע"י בדיקת
    # מכלול חוצה-כלים, לא ע"י הטסט המבודד שבדק רק key-presence.
    unmatched = result.get("unmatched_txns") or []
    return {
        "matched": len(matches),
        "unmatched": len(unmatched) if isinstance(unmatched, list) else unmatched,
        "matches_sample": matches[:10],
        "unmatched_sample": unmatched[:10] if isinstance(unmatched, list) else [],
        "persisted": False,
        "note_he": (
            "קריאה בלבד — ההתאמות לא נשמרו. שמירה מתבצעת במחזור הבוקר "
            "או במסלול אישור ייעודי."
        ),
    }


async def _rezef_help(db, org_id: int, *, topic: str | None = None, **_kwargs) -> dict:
    """Project knowledge-base lookup — "how do I / what can Rezef do / where
    is X". Ignores db/org_id (same signature as every other tool for
    uniform dispatch in ai_chat_service, but this one tool is pure content,
    no query) — see rezef_kb.py for the KB itself and why it lives outside
    SYSTEM_PROMPT (token cost)."""
    from . import rezef_kb
    return {"content": rezef_kb.get_topic(topic)}


# ------------------------------------------------------------------------ #
# Package C (Moshko plan 2026-07-27) — email_report. Recipient safety: the
# model must never invent a recipient. The tool itself can only check one
# half of that rule (is recipient_email a known org Contact?) — the other
# half (did the USER type this address explicitly in the conversation?)
# lives in the tool description below, since the tool has no access to chat
# history. `recipient_verified_as` in the result makes the source visible on
# the confirmation card the user sees before the write actually executes.
# ------------------------------------------------------------------------ #
async def _email_report(
    db, org_id: int, *,
    report_type: str, recipient_email: str,
    period_months: int | None = None,
    year: int | None = None, month: int | None = None,
    note: str | None = None,
    **_kwargs,
) -> dict:
    from datetime import date
    import calendar
    from dateutil.relativedelta import relativedelta
    from ..config import settings
    from ..models import Contact, Organization
    from .email_sender import send_email_smtp
    from .financial_reports_service import FinancialReportsService

    if not (settings.smtp_host and settings.smtp_from):
        return {
            "status": "not_configured",
            "message": "שליחת מייל אינה מוגדרת במערכת זו (חסר SMTP_HOST/SMTP_FROM) — לא נשלח דבר.",
        }

    contact = (
        db.query(Contact)
        .filter(
            Contact.organization_id == org_id,
            Contact.email == recipient_email,
            Contact.is_active.is_(True),
        )
        .first()
    )
    recipient_verified_as = f"contact:{contact.name}" if contact is not None else "user_supplied"

    org = db.query(Organization).filter(Organization.id == org_id).first()
    org_name = org.name if org is not None else "הארגון"

    svc = FinancialReportsService(db)
    xlsx_subtype = "vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    if report_type == "profit_loss":
        months = period_months or 6
        end_date = date.today()
        start_date = end_date - relativedelta(months=months)
        report = svc.generate_profit_loss(org_id, start_date, end_date, compare_previous=False)
        excel_bytes = svc.export_profit_loss_excel(report)
        period_label = f"{start_date.isoformat()} עד {end_date.isoformat()}"
        filename = f"רווח-והפסד-{end_date.strftime('%Y-%m')}.xlsx"
    elif report_type == "balance_sheet":
        if year and month:
            as_of = date(year, month, calendar.monthrange(year, month)[1])
        else:
            as_of = date.today()
        report = svc.generate_balance_sheet(org_id, as_of, compare_previous=False)
        excel_bytes = svc.export_balance_sheet_excel(report)
        period_label = f"נכון ל-{as_of.isoformat()}"
        filename = f"מאזן-{as_of.strftime('%Y-%m-%d')}.xlsx"
    elif report_type == "cash_flow":
        months = period_months or 12
        report = svc.generate_cash_flow_projection(org_id, months=months)
        excel_bytes = svc.export_cash_flow_projection_excel(report)
        period_label = f"{months} חודשים קדימה"
        filename = f"תזרים-חזוי-{date.today().strftime('%Y-%m')}.xlsx"
    else:
        return {"status": "failed", "message": f"סוג דוח לא מוכר: {report_type}"}

    subject = f"{org_name} — דוח {report_type} ({period_label})"
    body_lines = ["שלום,", "", f"מצורף הדוח המבוקש: {subject}."]
    if note:
        body_lines += ["", note]
    body_lines += ["", "בברכה,", f"{org_name} — נשלח אוטומטית על ידי מושקו"]
    body = "\n".join(body_lines)

    sent = await send_email_smtp(
        recipient_email, subject, body, settings,
        attachments=[(filename, excel_bytes, xlsx_subtype)],
    )
    if not sent:
        return {
            "status": "failed",
            "message": "שליחת המייל נכשלה בפועל (ראו לוג SMTP) — הדוח לא הגיע.",
            "recipient_verified_as": recipient_verified_as,
        }

    return {
        "status": "sent",
        "recipient_email": recipient_email,
        "recipient_verified_as": recipient_verified_as,
        "report_type": report_type,
        "period": period_label,
        "filename": filename,
        "message": f"הדוח נשלח בהצלחה אל {recipient_email}.",
    }


# ------------------------------------------------------------------------ #
# send_report — מושקו כצ'אטבוט ששולח דוחות. "שלח לי את דוח התזרים" בוואטסאפ
# או בטלגרם מחזיר PDF לאותה שיחה.
#
# read ולא write, במודע: הנמען קבוע — השולח עצמו, בשיחה שהוא פתח — ולכן זו
# תשובה בצורת קובץ, לא פנייה לצד שלישי (להבדיל מ-email_report). אין שינוי
# בספרים ואין פנייה לספק: מודל-התצוגה נקרא מה-DB בלבד.
#
# הנמען לעולם אינו מגיע מהמודל: אין לו שדה בסכמה, ו-ai_chat_service מזריק את
# `_channel` / `_channel_external_id` מהזהות שה-webhook אימת (needs_channel),
# ודורס כל מפתח שהמודל הכניס. כאן הזהות נפתרת מחדש ונבדקת מול המשתמש והארגון.
# ------------------------------------------------------------------------ #
_REPORT_TYPES = {"cash_position"}
_FILE_CHANNELS = {"whatsapp", "telegram"}


def _report_gateway(provider: str):
    """Factory indirection so tests swap in a fake gateway — no live call
    ever happens under pytest."""
    if provider == "whatsapp":
        from .whatsapp_gateway import WhatsAppGateway
        return WhatsAppGateway()
    from .channel_gateway import TelegramGateway
    return TelegramGateway()


def _report_channel_configured(provider: str) -> bool:
    from ..config import settings
    if provider == "whatsapp":
        return bool(settings.whatsapp_phone_number_id and settings.whatsapp_access_token)
    return bool(settings.telegram_bot_token)


async def _send_report(
    db, org_id: int, *,
    report_type: str = "cash_position",
    dashboard_id: int | None = None,
    _user_id: int | None = None,
    _channel: str | None = None,
    _channel_external_id: str | None = None,
    **_kwargs,
) -> dict:
    from datetime import date, datetime, timezone
    from zoneinfo import ZoneInfo

    from ..models import ClientDashboard, User
    from .cash_position_pdf import REPORT_TITLE, ReportFontMissing, render_cash_position_pdf
    from .channel_gateway import TelegramSendError
    from .channel_link_service import resolve_identity
    from .channel_notifier import whatsapp_service_window_open
    from .dashboards import multi_entity, view_model
    from .dashboards.service import READ_ROLES, DashboardError, role_for
    from .whatsapp_gateway import WhatsAppNotConfiguredError, WhatsAppSendError

    if _channel not in _FILE_CHANNELS:
        return {
            "status": "unsupported_channel",
            "message": (
                "בערוץ הזה (האתר) מושקו לא שולח קבצים. את מצב המזומנים אפשר לראות "
                "בדשבורד, או לבקש את הדוח בוואטסאפ או בטלגרם המקושרים."
            ),
        }
    if report_type not in _REPORT_TYPES:
        return {
            "status": "unsupported_report",
            "message": f"סוג דוח לא נתמך: {report_type}. זמין כרגע: cash_position (מצב מזומנים).",
        }

    refused = {
        "status": "identity_not_verified",
        "message": "לא ניתן לאמת את השיחה הזו מול משתמש מקושר בארגון — הדוח לא נשלח.",
    }
    if not _channel_external_id or _user_id is None:
        return refused
    identity = resolve_identity(db, _channel, str(_channel_external_id))
    if identity is None or identity.user_id != _user_id or identity.organization_id != org_id:
        return refused
    user = db.get(User, _user_id)
    if user is None:
        return refused
    if _channel == "whatsapp" and not whatsapp_service_window_open(identity, datetime.now(timezone.utc)):
        return {
            "status": "outside_service_window",
            "message": "חלון השיחה של WhatsApp (24 שעות) סגור — שלח הודעה ואז בקש את הדוח שוב.",
        }
    if not _report_channel_configured(_channel):
        return {
            "status": "not_configured",
            "message": "שליחת קבצים בערוץ הזה אינה מוגדרת במערכת — הדוח לא נשלח.",
        }

    # רק דשבורדים של הארגון שהשיחה מקושרת אליו. role_for מתיר ל-SUPER_ADMIN
    # כל דשבורד במערכת, ולכן סינון הארגון קודם לבדיקת התפקיד.
    rows = (
        db.query(ClientDashboard)
        .filter(ClientDashboard.primary_organization_id == org_id, ClientDashboard.status != "archived")
        .order_by(ClientDashboard.id)
        .all()
    )
    visible = [row for row in rows if role_for(db, user, row) in READ_ROLES]
    if dashboard_id is not None:
        try:
            wanted = int(dashboard_id)
        except (TypeError, ValueError):
            wanted = None
        chosen = next((row for row in visible if row.id == wanted), None)
        if chosen is None:
            return {"status": "dashboard_not_found", "message": "הדשבורד המבוקש לא נמצא בארגון הזה."}
    elif not visible:
        return {
            "status": "no_dashboard",
            "message": "לארגון הזה אין דשבורד שאתה מורשה לראות — אין ממה להפיק את הדוח.",
        }
    elif len(visible) > 1:
        return {
            "status": "choose_dashboard",
            "dashboards": [{"id": row.id, "title": row.title} for row in visible],
            "message": "יש יותר מדשבורד אחד. שאל את המשתמש איזה, וקרא שוב עם dashboard_id.",
        }
    else:
        chosen = visible[0]

    today = datetime.now(ZoneInfo("Asia/Jerusalem")).date()
    try:
        view = multi_entity.build_dashboard_view(
            db, chosen, date(today.year, 1, 1), today, plan=view_model.plan_payload(db, chosen.id),
        )
        pdf = render_cash_position_pdf(view, title=chosen.title, generated_on=today)
    except (DashboardError, ReportFontMissing) as exc:
        return {"status": "failed", "message": f"הדוח לא הופק: {getattr(exc, 'message_he', None) or exc}"}

    filename = f"rezef-cash-position-{today.isoformat()}.pdf"
    caption = f"{REPORT_TITLE} — {chosen.title} ({today.strftime('%d/%m/%Y')})"
    try:
        await _report_gateway(_channel).send_document(
            identity.external_id, pdf, filename=filename, caption=caption,
        )
    except (WhatsAppSendError, WhatsAppNotConfiguredError, TelegramSendError) as exc:
        return {"status": "failed", "message": f"הדוח הופק אבל שליחת הקובץ נכשלה: {exc}"}

    position = (view.get("liquidity") or {}).get("position") or {}
    return {
        "status": "sent",
        "channel": _channel,
        "dashboard_id": chosen.id,
        "dashboard": chosen.title,
        "filename": filename,
        "balance_as_of": position.get("as_of"),
        "provider_calls": 0,
        "message": (
            "הדוח נשלח כקובץ PDF לשיחה הזו. ערכים לא ידועים מסומנים בו \"לא ידוע\"; "
            "אל תשלח אותו שוב באותה תשובה."
        ),
    }


# ------------------------------------------------------------------------ #
# Package D (Moshko plan 2026-07-27) — VAT filing approval. Rezef has NO
# transmission mechanism to the tax authority (rezef_kb.py:244 — transmission
# happens only through the SUMIT UI). This tool never claims otherwise: it
# records the OWNER's approval of the numbers as an IrreversibleActionRequest
# (action_type="filing_submission") after the mandatory triple verification,
# and is explicit in both its description and its output that actual
# transmission is a separate, manual, SUMIT-side step.
# ------------------------------------------------------------------------ #
async def _propose_vat_filing_approval(
    db, org_id: int, *,
    year: int, month: int, months: int = 1, basis: str = "document",
    _user_id: int | None = None,
    **_kwargs,
) -> dict:
    from ..models import User
    from .daily_reports_service import vat_report_period
    from .filing_verification import verify_filing
    from .irreversible_action_service import IrreversibleActionService

    verification = verify_filing(db, org_id, year, month, months=months, basis=basis)

    if verification["status"] == "fail":
        return {
            "status": "blocked_by_verification",
            "verification": verification,
            "message": "האימות המשולש נכשל — לא ניתן לאשר דיווח לפני תיקון",
        }

    user = db.query(User).filter(User.id == _user_id).first() if _user_id else None
    from . import membership_service
    if user is None or not membership_service.is_member(db, user.id, org_id):
        return {
            "status": "failed",
            "message": "לא ניתן לאמת את זהות המשתמש המבקש — הפעולה בוטלה.",
        }

    report = vat_report_period(db, org_id, year, month, months=months, basis=basis)
    period_label = f"{year}-{month:02d}"
    caveat = (
        "רצף אינו משדר לרשות המסים. אישור זה מתעד את אישור הבעלים למספרים; "
        "השידור בפועל מתבצע בממשק SUMIT."
    )
    # The hashed payload must be a STABLE snapshot of the reviewed numbers.
    # verification["checks"] as returned by verify_filing carries volatile
    # per-call fields (check 3's free-text `details` embeds sync age/dates,
    # plus a separate `sync_age_hours`) — hashing that directly would break
    # idempotency: proposing the exact same period a few minutes apart would
    # hash differently and hit ActionConflictError instead of returning the
    # existing request (proven by test_idempotent_double_call_with_real_
    # unmocked_verify_filing, which runs the real verify_filing twice —
    # a mocked verify_filing can't catch this). Only a stable projection
    # (name + passed) goes into the hashed payload; the full, rich
    # verification object is still returned in the tool's output below
    # (never hashed) so the model/user sees the complete picture.
    stable_checks = [
        {"name": c["name"], "passed": c["passed"]} for c in verification["checks"]
    ]
    payload = {
        "period": report["period"],
        "basis": basis,
        "months": months,
        "output_vat": float(report["output_vat"]),
        "input_vat": float(report["input_vat"]),
        "net_vat": float(report["net_vat"]),
        "verification_status": verification["status"],
        "verification_checks": stable_checks,
    }

    service = IrreversibleActionService(db, org_id)
    try:
        row = service.propose(
            proposed_by=user,
            action_type="filing_submission",
            payload=payload,
            idempotency_key=f"vat-filing:{org_id}:{period_label}:{basis}",
            description=(
                f"אישור בעלים למספרי דיווח מע\"מ לתקופה {period_label} "
                f"(basis={basis}) — לא כולל שידור בפועל, שנעשה ידנית ב-SUMIT."
            ),
            channel=str(_kwargs.get("_channel") or "web"),
        )
    except ValueError as exc:
        return {"status": "failed", "message": str(exc)}

    return {
        "status": "proposed",
        "request_id": row.id,
        "action_type": row.action_type,
        "period": report["period"],
        "basis": basis,
        "verification_status": verification["status"],
        "verification": verification,
        "transmission": "manual_via_sumit",
        "caveat": caveat,
        "message": (
            f"נרשמה בקשת אישור למספרי דיווח מע\"מ {period_label} (בקשה #{row.id}). {caveat}"
        ),
    }


async def _list_pending_approvals(db, org_id: int, **_kwargs) -> dict:
    from .irreversible_action_service import IrreversibleActionService

    rows = IrreversibleActionService(db, org_id).list(status="proposed")
    return {
        "pending": [
            {
                "id": row.id,
                "action_type": row.action_type,
                "description": row.description,
                "proposed_at": row.proposed_at.isoformat() if row.proposed_at else None,
            }
            for row in rows
        ],
    }


# ------------------------------------------------------------------------ #
# Office-manager tools (SUPER_ADMIN tier). `org_id` here means the CALLER's
# own organization acting as the office — same as every other tool, injected
# by ai_chat_service, never model-supplied. Where a tool needs to reach a
# DIFFERENT organization (a specific client file), that target is an
# explicit, differently-named input (`client_org_id` / `client_id`) — never
# `org_id` itself, since block.input is spread as **kwargs onto a call that
# already binds org_id positionally; a same-named key would raise
# "got multiple values for argument 'org_id'" instead of silently doing
# anything, but using a distinct name avoids relying on that crash as a
# safety net.
# ------------------------------------------------------------------------ #
async def _list_office_clients(db, org_id: int, **_kwargs) -> dict:
    from . import office_service
    roster = office_service.list_clients(db, org_id)
    rollup = office_service.office_rollup(db, org_id)
    by_company = {c["company_id"]: c for c in rollup["clients"]}
    for c in roster:
        synth = by_company.get(c["company_id"], {})
        c["required_actions"] = synth.get("required_actions", 0)
        c["net_vat"] = synth.get("net_vat", 0)
        c["reconciliation"] = synth.get("reconciliation", {})
    return {"totals": rollup["totals"], "clients": roster}


async def _get_office_rollup(db, org_id: int, **_kwargs) -> dict:
    from . import office_service
    return office_service.office_rollup(db, org_id)


async def _get_client_overview(db, org_id: int, *, client_org_id: int, **_kwargs) -> dict:
    from . import engine_service, financial_synthesis
    return {
        "organization_id": client_org_id,
        "engine_status": engine_service.status(db, client_org_id),
        "synthesis": financial_synthesis.synthesize_organization(db, client_org_id),
    }


async def _run_client_sync(
    db, org_id: int, *, client_id: int, entity_types: str | None = None, **_kwargs,
) -> dict:
    from . import office_service
    return await office_service.run_client_sync(
        db, org_id, client_id=client_id, entity_types=entity_types,
    )


async def _register_office_client(
    db, org_id: int, *, name: str, company_id: str, api_key: str | None = None,
    business_type: str | None = None, tax_id: str | None = None,
    open_finance: dict | None = None, **_kwargs,
) -> dict:
    from . import office_service
    return office_service.register_client(
        db, org_id,
        name=name,
        sumit_company_id=company_id,
        sumit_api_key=api_key,
        business_type=business_type,
        tax_id=tax_id,
        open_finance=open_finance,
    )


# ------------------------------------------------------------------------ #
# Package E (2026-07-27b moshko-memory-and-whatsapp plan) — Moshko's learned
# memory. `memory` is category="write": a memory write is a persisted state
# change (not a one-off answer), and needs_user=True so the caller's real
# identity (never model-supplied) is used to resolve scope="user" writes —
# same needs_user pattern as propose_vat_filing_approval. `search_history`
# is category="read": it complements the 30-message history cap in
# ai_chat_service.py by letting Moshko look further back on demand instead
# of the memory layer trying to hold everything.
# ------------------------------------------------------------------------ #
async def _memory(
    db, org_id: int, *,
    action: str, content: str | None = None, scope: str = "org",
    match: str | None = None, category: str = "business_fact",
    _user_id: int | None = None, **_kwargs,
) -> dict:
    """Raises ValueError (never returns a "failed"-shaped dict) for every
    outcome that did NOT actually write — cap_reached, not_found,
    ambiguous, bad input. ai_chat_service.confirm_action's existing
    `except ValueError` path is what keeps msg.executed False and skips
    the "בוצע: ..." confirmation message on these outcomes (same contract
    register_office_client relies on) — a status dict would instead have
    been silently treated as success (msg.executed=True, a fake "בוצע"
    row persisted into the next 30 turns of model input), which would
    let the model believe a capped/ambiguous write actually happened and
    never prompt the user to consolidate. "ok" and "already_known" are
    the only pass-through (real or no-op-but-honest) successes."""
    from . import moshko_memory

    target_user_id = _user_id if scope == "user" else None

    if action == "add":
        if not content:
            raise ValueError("content נדרש לפעולת add")
        result = moshko_memory.remember(
            db, org_id, content=content, scope=scope, user_id=target_user_id,
            category=category, source="conversation",
        )
    elif action == "update":
        if not match or not content:
            raise ValueError("match ו-content נדרשים לפעולת update")
        result = moshko_memory.update_memory(
            db, org_id, match=match, content=content, user_id=target_user_id,
        )
    elif action == "forget":
        if not match:
            raise ValueError("match נדרש לפעולת forget")
        result = moshko_memory.forget(db, org_id, match=match, user_id=target_user_id)
    else:
        raise ValueError(f"action לא מוכר: {action}")

    if result["status"] == "ambiguous":
        candidates = "; ".join(c["content"] for c in result["candidates"])
        raise ValueError(f"{result['message']} מועמדים: {candidates}")
    if result["status"] in ("cap_reached", "not_found", "failed"):
        raise ValueError(result["message"])
    return result


async def _search_history(db, org_id: int, *, query: str, _user_id: int | None = None, **_kwargs) -> dict:
    from ..models import ChatMessage

    query = (query or "").strip()
    if not query:
        return {"results": []}

    rows = (
        db.query(ChatMessage)
        .filter(
            ChatMessage.organization_id == org_id,
            ChatMessage.user_id == _user_id,
            ChatMessage.content.ilike(f"%{query}%"),
            # Same rule as ai_chat_service._history: an unconfirmed proposal
            # never happened — it must not surface here as if it were real
            # history (a search for "תייק את הוצאה 42" must not let Moshko
            # conclude the filing occurred just because it was PROPOSED).
            # The separate "בוצע: ..." confirmation message still matches
            # normally, so real executions stay findable.
            ChatMessage.pending_action.is_(None),
        )
        .order_by(ChatMessage.id.desc())
        .limit(20)
        .all()
    )
    return {
        "results": [
            {
                "date": r.created_at.isoformat() if r.created_at else None,
                "role": r.role,
                "excerpt": r.content[:280],
            }
            for r in rows
        ],
    }


# Moshko Stage 3 — tasks use the existing Task table. create/update are
# registered as writes below, so the chat loop persists a pending_action and
# never reaches these wrappers until the user explicitly confirms.
async def _create_task(
    db, org_id: int, *, title: str, description: str | None = None,
    due_date: str | None = None, entity_type: str | None = None,
    entity_id: int | None = None, alert_id: int | None = None, **_kwargs,
) -> dict:
    from . import moshko_tasks
    return moshko_tasks.create_task(
        db, org_id, title=title, description=description, due_date=due_date,
        entity_type=entity_type, entity_id=entity_id, alert_id=alert_id,
    )


async def _list_tasks(
    db, org_id: int, *, status: str | None = None,
    due_from: str | None = None, due_to: str | None = None,
    limit: int = 100, **_kwargs,
) -> dict:
    from . import moshko_tasks
    return moshko_tasks.list_tasks(
        db, org_id, status=status, due_from=due_from, due_to=due_to, limit=limit,
    )


async def _update_task(
    db, org_id: int, *, task_id: int, status: str | None = None,
    due_date: str | None = None, clear_due_date: bool = False, **_kwargs,
) -> dict:
    from . import moshko_tasks
    return moshko_tasks.update_task(
        db, org_id, task_id=task_id, status=status, due_date=due_date,
        clear_due_date=clear_due_date,
    )


def _num(value):
    """Float for JSON. None stays None — never a stand-in zero."""
    if value is None or isinstance(value, bool):
        return value
    from decimal import Decimal

    if isinstance(value, Decimal):
        return round(float(value), 2)
    return value


def _iso(value) -> str | None:
    if value is None:
        return None
    return value.isoformat() if hasattr(value, "isoformat") else str(value)


def _stream_view(db, org_id: int):
    """The same year-to-date view the weekly cash-flow route reads. No provider call."""
    from datetime import date

    from .dashboards.budget_fill import dashboard_for_org
    from .dashboards.view_model import build_view, plan_payload

    today = date.today()
    dashboard = dashboard_for_org(db, org_id)
    plan = plan_payload(db, dashboard.id) if dashboard is not None else None
    view = build_view(db, org_id, date(today.year, 1, 1), today, plan=plan)
    return today, dashboard, plan, view


def _freshness(as_of: str | None, today) -> str:
    """Open Finance figures older than two days are unknown, not a number."""
    if not as_of:
        return "unknown"
    from datetime import date

    age = (today - date.fromisoformat(as_of[:10])).days
    return "unknown" if age > 2 else "fresh"


async def _get_checking_snapshot(db, org_id: int, **_kwargs) -> dict:
    """Stored checking balance, its date, and why it is or is not usable.

    A missing or stale Open Finance balance stays null. It is never reported as 0.
    """
    from .dashboards.balance_diagnostic import diagnose_org

    report = diagnose_org(db, org_id)
    balance = report["snapshot_balance"]
    if report["status"] == "unknown":
        balance = None
    sources = sorted({row.get("source") for row in report["accounts"] if row.get("source")})
    report["balance"] = balance
    report["as_of"] = report["snapshot_as_of"]
    report["source"] = sources[0] if len(sources) == 1 else ("mixed" if sources else None)
    report["figure"] = "checking_snapshot"
    report["provider_calls"] = 0
    return report


async def _get_weekly_cashflow_forecast(db, org_id: int, **_kwargs) -> dict:
    """13-week forecast from cashflow_source.forecast. Missing lines stay null."""
    _today, _dashboard, _plan, view = _stream_view(db, org_id)
    source = view.get("cashflow_source") or {}
    forecast = source.get("forecast") or view.get("cash_forecast") or {}
    opening = forecast.get("opening")
    if not isinstance(opening, dict):
        opening = {"amount": opening, "as_of": None, "source": None}
    weeks = []
    for week in forecast.get("weeks") or []:
        if not isinstance(week, dict):
            continue
        weeks.append({
            "start": week.get("start"),
            "end": week.get("end"),
            "in": week.get("in"),
            "out": week.get("out"),
            "net": week.get("net"),
            "closing": week.get("closing"),
            "headroom": week.get("headroom"),
            "unknown": week.get("unknown") or [],
        })
    return {
        "status": forecast.get("status") or "unknown",
        "engine": forecast.get("engine") or "cashflow_source",
        "opening": opening,
        "weeks": weeks,
        "week_count": len(weeks),
        "funding_need": forecast.get("funding_need"),
        "supplier_terms": forecast.get("supplierTermsMode"),
        "provider_calls": 0,
        "note_he": "התחזית היא cashflow_source.forecast. סעיף חסר נשאר null ולא 0.",
    }


async def _get_budget_vs_actual_summary(db, org_id: int, **_kwargs) -> dict:
    """Budget assumptions and budget-vs-actual from the dashboard view. No invented actuals."""
    from .dashboards.budget_assumptions import list_assumptions

    today, _dashboard, plan, view = _stream_view(db, org_id)
    months = [f"{today.year:04d}-{month:02d}" for month in range(1, 13)]
    opening = ((view.get("cash_forecast") or {}).get("opening") or {})
    assumptions = list_assumptions(
        plan, months, as_of=today,
        bank_balance=opening.get("amount") if isinstance(opening, dict) else None,
        bank_as_of=opening.get("as_of") if isinstance(opening, dict) else None,
    )
    confirmed = [row for row in assumptions if row.get("amount") is not None]
    missing = [row for row in assumptions if row.get("amount") is None]
    budget = view.get("budget_vs_actual") or {}
    books = view.get("books_pnl") or {}
    return {
        "as_of": today.isoformat(),
        "assumptions": {
            "confirmed": confirmed,
            "missing_count": len(missing),
            "missing_label": missing[0]["missing_label"] if missing else None,
        },
        "budget_vs_actual": {
            "status": budget.get("status") or "unknown",
            "has_budget": bool(budget.get("has_budget")),
            "no_budget_label": budget.get("no_budget_label"),
            "months": [
                {
                    "month": month.get("month"),
                    "source": month.get("source"),
                    "source_label": month.get("source_label"),
                    "totals": month.get("totals"),
                }
                for month in (budget.get("months") or []) if isinstance(month, dict)
            ],
        },
        "books_pnl": {
            "basis": books.get("basis"),
            "months": [
                {
                    "month": month.get("month"),
                    "basis": month.get("basis"),
                    "basis_label": month.get("basis_label"),
                    "revenue": _num(month.get("revenue")),
                    "costs": _num(month.get("costs")),
                    "net": _num(month.get("net")),
                }
                for month in (books.get("months") or []) if isinstance(month, dict)
            ],
        },
        "provider_calls": 0,
    }


def _org_bank_pack(db, org_id: int) -> tuple[dict, object | None]:
    """Same bank-pack services the dashboard route uses."""
    from datetime import date

    from .dashboards import multi_entity
    from .dashboards.budget_assumptions import bank_pack, list_assumptions
    from .dashboards.budget_fill import dashboard_for_org
    from .dashboards.view_model import build_view, plan_payload

    today = date.today()
    row = dashboard_for_org(db, org_id)
    if row is not None:
        plan = plan_payload(db, row.id)
        view = multi_entity.build_dashboard_view(db, row, date(today.year, 1, 1), today, plan=plan)
        entities = view.get("entities") or []
        pack_view = view.get("combined") if len(entities) > 1 else view
        if len(entities) > 1 and isinstance(pack_view, dict):
            primary = next((entity for entity in entities if entity.get("role") == "primary"), entities[0])
            primary_view = primary.get("view") or {}
            pack_view = dict(pack_view)
            combined_bva = pack_view.get("budget_vs_actual") or {}
            primary_bva = primary_view.get("budget_vs_actual") or {}
            if combined_bva.get("status") != "ready" and primary_bva.get("months"):
                pack_view["budget_vs_actual"] = primary_bva
            combined_pnl = pack_view.get("pnl") or {}
            primary_pnl = primary_view.get("pnl") or {}
            if combined_pnl.get("status") != "ready" and primary_pnl.get("status") == "ready":
                pack_view["pnl"] = primary_pnl
    else:
        plan = None
        pack_view = build_view(db, org_id, date(today.year, 1, 1), today, plan=None)
    months = [f"{today.year:04d}-{month:02d}" for month in range(1, 13)]
    opening = ((pack_view or {}).get("cash_forecast") or {}).get("opening") or {}
    assumptions = list_assumptions(
        plan, months, as_of=today,
        bank_balance=opening.get("amount") if isinstance(opening, dict) else None,
        bank_as_of=opening.get("as_of") if isinstance(opening, dict) else None,
    )
    pack = bank_pack(pack_view or {}, assumptions, as_of=today)
    return pack, row


async def _get_bank_pack_summary(db, org_id: int, **_kwargs) -> dict:
    """What the bank pack contains, plus the key figures. Not a second set of numbers."""
    pack, row = _org_bank_pack(db, org_id)
    forecast = pack.get("forecast") or {}
    weeks = forecast.get("weeks") or []
    assumptions = pack.get("assumptions") or []
    budget = pack.get("budget_vs_actual") or {}
    slug = getattr(row, "slug", None)
    dashboard_id = getattr(row, "id", None)
    return {
        "as_of": pack.get("as_of"),
        "title_he": pack.get("title_he"),
        "contains_he": ["רווח והפסד", "תחזית מזומנים", "תקציב מול ביצוע", "הנחות עבודה"],
        "dashboard_id": dashboard_id,
        "slug": slug,
        "page": f"/d/{slug}/bank-pack" if slug else None,
        "api": f"/api/dashboards/{dashboard_id}/bank-pack" if dashboard_id else None,
        "pnl": pack.get("pnl"),
        "opening": forecast.get("opening"),
        "engine": forecast.get("engine"),
        "supplier_terms": forecast.get("supplier_terms"),
        "week_count": len(weeks),
        "first_week": (
            {"start": weeks[0].get("start"), "end": weeks[0].get("end"), "closing": weeks[0].get("closing")}
            if weeks else None
        ),
        "assumptions_confirmed": sum(1 for row in assumptions if row.get("amount") is not None),
        "assumptions_missing": sum(1 for row in assumptions if row.get("amount") is None),
        "budget_status": budget.get("status"),
        "has_budget": bool(budget.get("has_budget")),
        "provider_calls": 0,
    }


async def _get_unclassified_transfers(db, org_id: int, **_kwargs) -> dict:
    """Unclassified bank transfers and signed coverage for the year to date."""
    from datetime import date

    from .dashboards.budget_fill import dashboard_for_org
    from .dashboards.transfer_queue import load_queue
    from .dashboards.view_model import plan_payload

    today = date.today()
    dashboard = dashboard_for_org(db, org_id)
    plan = plan_payload(db, dashboard.id) if dashboard is not None else None
    report = load_queue(db, org_id, date(today.year, 1, 1), today, plan)
    rows = report.get("rows") or []
    return {
        "start": report.get("start"),
        "end": report.get("end"),
        "coverage": report.get("coverage"),
        "unclassified_count": (report.get("coverage") or {}).get("unclassified_count"),
        "rows": rows[:50],
        "truncated": len(rows) > 50,
        "provider_calls": 0,
        "note_he": "כיסוי 0 הוא תור ריק ידוע, לא יתרה חסרה. סיווג חסר נשאר לא מסווג עד אישור בעלים.",
    }


async def _get_open_finance_health(db, org_id: int, **_kwargs) -> dict:
    """Stored Open Finance connection, sync, and facility figures. No provider call."""
    from datetime import date

    from ..models import Account, AccountType, IntegrationConnection, SyncCheckpoint, SyncRun
    from .dashboards.balance_diagnostic import diagnose_org

    today = date.today()
    connection = (
        db.query(IntegrationConnection)
        .filter_by(organization_id=org_id, source="open_finance")
        .first()
    )
    latest = (
        db.query(SyncRun)
        .filter(SyncRun.organization_id == org_id, SyncRun.source == "open_finance")
        .order_by(SyncRun.id.desc())
        .first()
    )
    checkpoint = (
        db.query(SyncCheckpoint)
        .filter_by(organization_id=org_id, source="open_finance", entity_type="__source__")
        .first()
    )
    report = diagnose_org(db, org_id, today=today)
    snap = {
        "balance": report["snapshot_balance"],
        "as_of": report["snapshot_as_of"],
        "status": report["status"],
        "stale_balances": report["stale_balances"],
    }
    stale_ids = {
        row.get("name") for row in (snap.get("stale_balances") or [])
    }
    facilities = []
    for account in (
        db.query(Account)
        .filter(Account.organization_id == org_id, Account.account_type == AccountType.BANK)
        .order_by(Account.id)
        .all()
    ):
        as_of = account.balance_as_of.date().isoformat() if account.balance_as_of else None
        freshness = _freshness(as_of, today) if account.source == "open_finance" else (
            "unknown" if account.balance is None or as_of is None else "stored"
        )
        stale = account.source == "open_finance" and (freshness == "unknown" or account.name in stale_ids)
        facilities.append({
            "name": account.name,
            "source": account.source,
            "as_of": as_of,
            "freshness": "unknown" if stale else freshness,
            "booked": None if stale or account.balance is None else round(float(account.balance), 2),
            "available": None if stale or account.available_limit is None else round(float(account.available_limit), 2),
            "credit_limit": None if account.credit_limit is None else round(float(account.credit_limit), 2),
        })
    run_status = latest.status.value if latest is not None and hasattr(latest.status, "value") else (
        str(latest.status) if latest is not None and latest.status is not None else None
    )
    return {
        "configured": connection is not None and bool(connection.credentials_encrypted or connection.status == "active"),
        "status": connection.status if connection is not None else "not_configured",
        "last_synced_at": _iso(connection.last_synced_at) if connection is not None else None,
        "checkpoint_last_success_at": _iso(checkpoint.last_success_at) if checkpoint is not None else None,
        "last_run_status": run_status,
        "last_run_finished_at": _iso(latest.finished_at) if latest is not None else None,
        "last_error": latest.error_summary if latest is not None else None,
        "balance": None if snap["status"] == "unknown" else snap["balance"],
        "as_of": snap["as_of"],
        "freshness": "unknown" if snap["status"] == "unknown" or _freshness(snap["as_of"], today) == "unknown" else "fresh",
        "snapshot_status": snap["status"],
        "stale_balances": snap["stale_balances"],
        "facilities": facilities,
        "scheduled_open_finance_includes_org": report["scheduled_open_finance_includes_org"],
        "provider_calls": 0,
        "note_he": "מצב שמור בלבד. יתרת Open Finance ישנה מיומיים היא לא ידועה. אין קריאה לספק.",
    }


async def _get_sumit_connection_status(db, org_id: int, **_kwargs) -> dict:
    """Whether SUMIT is configured for this org, from stored rows. No SUMIT call."""
    from ..models import IntegrationConnection, SyncRun

    connection = (
        db.query(IntegrationConnection)
        .filter_by(organization_id=org_id, source="sumit")
        .first()
    )
    latest = (
        db.query(SyncRun)
        .filter(SyncRun.organization_id == org_id, SyncRun.source == "sumit")
        .order_by(SyncRun.id.desc())
        .first()
    )
    run_status = latest.status.value if latest is not None and hasattr(latest.status, "value") else (
        str(latest.status) if latest is not None and latest.status is not None else None
    )
    return {
        "configured": connection is not None and bool(connection.credentials_encrypted),
        "active": connection is not None and connection.status == "active",
        "status": connection.status if connection is not None else "not_configured",
        "last_synced_at": _iso(connection.last_synced_at) if connection is not None else None,
        "last_run_status": run_status,
        "last_run_finished_at": _iso(latest.finished_at) if latest is not None else None,
        "last_error": latest.error_summary if latest is not None else None,
        "provider_calls": 0,
        "note_he": "מצב שמור בלבד. אין קריאה ל-SUMIT.",
    }


TOOLS: dict[str, ChatTool] = {
    "get_checking_snapshot": ChatTool(
        name="get_checking_snapshot",
        description=(
            "יתרת העו״ש השמורה, המקור שלה והתאריך שלה. "
            "יתרה חסרה או יתרת Open Finance ישנה מיומיים חוזרת null ולא 0. "
            "אין קריאה לספק."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_checking_snapshot,
    ),
    "get_weekly_cashflow_forecast": ChatTool(
        name="get_weekly_cashflow_forecast",
        description=(
            "סיכום תחזית התזרים השבועית מ-cashflow_source.forecast, "
            "אותה תחזית של מסך התזרים. סעיף חסר נשאר null. אין קריאה לספק."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        truth_class="forecast",
        fn=_get_weekly_cashflow_forecast,
    ),
    "get_budget_vs_actual_summary": ChatTool(
        name="get_budget_vs_actual_summary",
        description=(
            "הנחות התקציב ותקציב מול ביצוע, מאותם שירותים של הדשבורד. "
            "ביצוע לא ידוע נשאר null ולא 0. אין קריאה לספק."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_budget_vs_actual_summary,
    ),
    "get_bank_pack_summary": ChatTool(
        name="get_bank_pack_summary",
        description=(
            "מה יש בחבילה לבנק ולאן לפתוח אותה, עם יתרת פתיחה, רווח והפסד "
            "וסטטוס התקציב מאותם שירותים. אין קריאה לספק."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_bank_pack_summary,
    ),
    "get_unclassified_transfers": ChatTool(
        name="get_unclassified_transfers",
        description=(
            "העברות בנק שלא סווגו וכיסוי הסיווג מתחילת השנה. "
            "כיסוי 0 הוא תור ריק, לא יתרה. אין קריאה לספק ואין שמירת סיווג."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_unclassified_transfers,
    ),
    "get_open_finance_health": ChatTool(
        name="get_open_finance_health",
        description=(
            "מצב חיבור Open Finance מהשורות השמורות: סנכרון אחרון, יתרה, "
            "מסגרת, יתרה שמורה מול פנוי. ישן מיומיים הוא לא ידוע. אין קריאה לספק ואין סנכרון."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_open_finance_health,
    ),
    "get_sumit_connection_status": ChatTool(
        name="get_sumit_connection_status",
        description=(
            "האם SUMIT מוגדר ופעיל לארגון, מתי היה הסנכרון האחרון ומה השגיאה האחרונה. "
            "קריאה מהמסד בלבד, בלי קריאה ל-SUMIT."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_sumit_connection_status,
    ),
    'get_saved_reports': ChatTool(name='get_saved_reports', category='read',
        description='דוחות ותזמונים שמורים והיסטוריית הרצות בארגון הפעיל. קריאה מקומית בלבד; אין הרצה, משלוח או סנכרון.',
        input_schema={'type': 'object', 'properties': {}}, fn=_get_saved_reports),
    'get_payable_workbench': ChatTool(name='get_payable_workbench', category='read',
        description='Read saved supplier bills, reviewed payment requests, bank settlement and remaining balances. No synchronization.',
        input_schema={'type': 'object', 'properties': {'limit': {'type': 'integer', 'minimum': 1, 'maximum': 200},
            'offset': {'type': 'integer', 'minimum': 0}}}, fn=_get_payable_workbench),
    'propose_payable_request': ChatTool(name='propose_payable_request', category='write', needs_user=True,
        policy_action='bank_payment.propose',
        description='Prepare an ILS supplier-bill payment proposal using owner-provided beneficiary and withholding evidence. Requires separate signing approval; no provider call.',
        input_schema={'type': 'object', 'additionalProperties': False, 'properties': {
            'bill_id': {'type': 'integer'}, 'amount': {'type': 'string'}, 'idempotency_key': {'type': 'string'},
            'creditor': {'type': 'object', 'properties': {'name': {'type': 'string'}, 'account_number': {'type': 'string'},
                'account_type': {'type': 'string', 'enum': ['iban', 'bban']}}},
            'beneficiary_evidence': {'type': 'string', 'minLength': 20},
            'withholding_decision': {'type': 'string', 'enum': ['not_required', 'valid_exemption']},
            'withholding_evidence': {'type': 'string', 'minLength': 20},
            'funding_account_id': {'type': 'integer'}, 'funding_account_type': {'type': 'string', 'enum': ['iban', 'bban']}},
            'required': ['bill_id', 'amount', 'idempotency_key', 'creditor', 'beneficiary_evidence', 'withholding_decision', 'withholding_evidence']}, fn=_propose_payable_request),
    'execute_payable_request': ChatTool(name='execute_payable_request', category='write', needs_user=True,
        policy_action='bank_payment.propose',
        description='Submit a previously signed supplier payment request once. Bank authorization and money settlement remain separate.',
        input_schema={'type': 'object', 'additionalProperties': False, 'properties': {'request_id': {'type': 'integer'}},
            'required': ['request_id']}, fn=_execute_payable_request),
    'settle_payable_request': ChatTool(name='settle_payable_request', category='write', needs_user=True,
        policy_action='reconciliation.approve',
        description='Link an explicitly reviewed booked bank outflow to a supplier request and update its local bill balance. Does not post to SUMIT.',
        input_schema={'type': 'object', 'additionalProperties': False, 'properties': {
            'request_id': {'type': 'integer'}, 'bank_transaction_id': {'type': 'integer'}, 'reason': {'type': 'string', 'minLength': 20}},
            'required': ['request_id', 'bank_transaction_id', 'reason']}, fn=_settle_payable_request),
    'reverse_payable_settlement': ChatTool(name='reverse_payable_settlement', category='write', needs_user=True,
        policy_action='reconciliation.approve',
        description='Reverse a reviewed local supplier-bank relationship with immutable history. Does not return money or alter official documents.',
        input_schema={'type': 'object', 'additionalProperties': False, 'properties': {
            'request_id': {'type': 'integer'}, 'bank_transaction_id': {'type': 'integer'}, 'reason': {'type': 'string', 'minLength': 20}},
            'required': ['request_id', 'bank_transaction_id', 'reason']}, fn=_reverse_payable_settlement),
    'get_collection_workbench': ChatTool(name='get_collection_workbench', category='read',
        description='Read invoice balances, collection requests, receipt/bank allocations, excess and event conflicts from Rezef only. Never synchronizes.',
        input_schema={'type': 'object', 'properties': {'limit': {'type': 'integer', 'minimum': 1, 'maximum': 200},
            'offset': {'type': 'integer', 'minimum': 0}}}, fn=_get_collection_workbench),
    'propose_collection_request': ChatTool(name='propose_collection_request', category='write', needs_user=True,
        policy_action='bank_payment.propose',
        description='Prepare an invoice-linked collection proposal for signing approval. This does not create a provider request or collect money.',
        input_schema={'type': 'object', 'additionalProperties': False, 'properties': {
            'invoice_id': {'type': 'integer'}, 'amount': {'type': 'string'},
            'channel': {'type': 'string', 'enum': ['sumit', 'open_finance']}, 'idempotency_key': {'type': 'string'},
            'creditor': {'type': 'object', 'properties': {'name': {'type': 'string'},
                'account_number': {'type': 'string'}, 'account_type': {'type': 'string', 'enum': ['iban', 'bban']}}}},
            'required': ['invoice_id', 'amount', 'channel', 'idempotency_key']}, fn=_propose_collection_request),
    'allocate_collection_receipt': ChatTool(name='allocate_collection_receipt', category='write', needs_user=True,
        policy_action='reconciliation.approve',
        description='Record an explicitly reviewed amount linking an existing SUMIT receipt, invoice and booked inflow. Identity evidence is mandatory. Changes local balances only.',
        input_schema={'type': 'object', 'additionalProperties': False, 'properties': {
            'invoice_id': {'type': 'integer'}, 'payment_id': {'type': 'integer'}, 'bank_transaction_id': {'type': 'integer'},
            'request_id': {'type': 'integer'}, 'amount': {'type': 'string'}, 'idempotency_key': {'type': 'string'},
            'reason': {'type': 'string', 'minLength': 10}},
            'required': ['invoice_id', 'payment_id', 'bank_transaction_id', 'amount', 'idempotency_key', 'reason']}, fn=_allocate_collection_receipt),
    'reverse_collection_allocation': ChatTool(name='reverse_collection_allocation', category='write', needs_user=True,
        policy_action='reconciliation.approve',
        description='Reverse a reviewed local allocation with a reason while retaining its history. Does not refund money, cancel receipts or change SUMIT books.',
        input_schema={'type': 'object', 'additionalProperties': False, 'properties': {
            'allocation_id': {'type': 'integer'}, 'reason': {'type': 'string', 'minLength': 10}},
            'required': ['allocation_id', 'reason']}, fn=_reverse_collection_allocation),
    "find_capability": ChatTool(
        name="find_capability",
        description=(
            "חיפוש יכולות של SUMIT ו-Open Finance שמשרתות משימה נתונה. "
            "השתמש בזה כשמבקשים ממך משהו שאין לו כלי ייעודי ברשימה, כדי "
            "לבדוק אם היכולת בכל זאת קיימת במערכות. מחזיר יכולות מקבילות "
            "משתי המערכות יחד. זהו כלי גילוי — הוא אינו מפעיל דבר; תוצאה "
            "עם requires_approval תדרוש אישור בעלים כדי לפעול בפועל."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "task": {"type": "string", "description": "המשימה או המונח לחיפוש (למשל: expense, transactions, customer)"},
                "reads_only": {"type": "boolean", "description": "להחזיר יכולות קוראות בלבד", "default": False},
            },
            "required": ["task"],
        },
        category="read",
        fn=_find_capability,
    ),
    "office_account_status": ChatTool(
        name="office_account_status",
        description=(
            "מכסות ומצב חשבון המשרד ב-SUMIT — כמה רישיונות הנה\"ח בשימוש, "
            "מצב אובליגו, מיילים ואחסון. השתמש בזה כשנשאל אם תיק מסוים "
            "מחויב, או אם יש חסימת אובליגו. מחזיר תמונה של הפורטל כולו."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        office=True,
        fn=_office_account_status,
    ),
    "office_capabilities": ChatTool(
        name="office_capabilities",
        description=(
            "מה אני יכול לבצע ברמת המשרד ומה חסום. כולל ציון מפורש של מה "
            "ש-SUMIT לא חושפת בשום הרשאה (קריאת מנות ופקודות יומן)."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        office=True,
        fn=_office_capabilities,
    ),
    "suggest_expense_accounts": ChatTool(
        name="suggest_expense_accounts",
        description=(
            "הצעת כרטיסים לתיוק הוצאה, מתוך אינדקס החשבונות של התיק "
            "(למשל 1,004 כרטיסי חשבשבת שיובאו). השתמש בזה לפני תיוק — "
            "רשימה ריקה משמעה שאין התאמה, ואז אין לתייק בניחוש."
        ),
        input_schema={
            "type": "object",
            "properties": {"expense_id": {"type": "integer", "description": "מזהה ההוצאה"}},
            "required": ["expense_id"],
        },
        category="read",
        fn=_suggest_expense_accounts,
    ),
    "file_expense_to_account": ChatTool(
        name="file_expense_to_account",
        description=(
            "תיוק הוצאה לכרטיס באינדקס החשבונות. זה מה שמחבר הוצאה "
            "שנקלטה מהעסק לספרים. תיוק חוזר מעביר לכרטיס אחר — תיקון "
            "תיוק שגוי מותר. כרטיס של ארגון אחר נחסם."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "expense_id": {"type": "integer"},
                "account_id": {"type": "integer", "description": "מזהה הכרטיס מ-suggest_expense_accounts"},
            },
            "required": ["expense_id", "account_id"],
        },
        category="write",
        policy_action="expenses.file",
        fn=_file_expense_to_account,
    ),
    "list_my_capabilities": ChatTool(
        name="list_my_capabilities",
        description=(
            "מה אני יכול לבצע בתיק הזה ומה חסום ולמה. השתמש בזה כשנשאל "
            "'מה אתה יכול לעשות' או כשמשימה נראית בלתי-אפשרית — התשובה "
            "תהיה 'היכולת קיימת אבל חסר חיבור X' ולא 'אין לי יכולת כזו'."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_list_my_capabilities,
    ),
    "get_ar_aging": ChatTool(
        name="get_ar_aging",
        description=(
            "דוח גיול חובות לקוחות (aging) — יתרות פתוחות לפי טווחי איחור. "
            "'total' הוא גולמי (לא כולל זיכויים לא-משויכים — אין נתון "
            "לאיזו חשבונית זיכוי מקזז, אז הוא לא מוקצה לדלג ספציפי). "
            "כשמצטטים למשתמש כמה לקוח 'באמת' חייב, עדיף net_of_credits_total; "
            "אם unapplied_credits_total > 0 — ציין זאת במפורש."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_ar_aging,
    ),
    "get_ap_aging": ChatTool(
        name="get_ap_aging",
        description=(
            "דוח גיול חובות לספקים (AP aging) — יתרות פתוחות לפי טווחי "
            "איחור, עם דגל bank_movement_seen פר-חשבון: True = יש תנועת "
            "בנק תואמת (כנראה עיכוב סנכרון, הכסף כבר יצא); False = אין "
            "שום תנועת בנק — סיכון אמיתי שדורש תשומת לב."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_ap_aging,
    ),
    "get_budget_vs_actual": ChatTool(
        name="get_budget_vs_actual",
        description=(
            "תקציב מול ביצוע בפועל לפי קטגוריה, לחודש/שנה נתונים. הביצוע "
            "נגזר מ-Bill/Expense/Invoice אמיתיים (לא Transaction). קטגוריה "
            "בלי תקציב מוגדר לא מופיעה — אל תניח 0 או שהכול בסדר; אמור "
            "למשתמש שלא הוגדר תקציב לקטגוריה הזו אם categories ריק."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "year": {"type": "integer", "description": "שנה, למשל 2026"},
                "month": {
                    "type": ["integer", "null"],
                    "description": "חודש 1-12; השאר null להשוואה שנתית",
                },
            },
            "required": ["year"],
        },
        category="read",
        fn=_get_budget_vs_actual,
    ),
    "set_vehicle_profile": ChatTool(
        name="set_vehicle_profile",
        description=(
            "יצירה/עדכון פרופיל רכב (עיקר-שימוש עסקי/פרטי) — קובע ניכוי "
            "מע\"מ תשומות רכב. השתמש בו רק אחרי שהמשתמש אמר במפורש את "
            "עיקר השימוש; אל תמלא primarily_business מברירת מחדל או "
            "מניחוש. פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "label": {"type": "string", "description": "כינוי/מספר רישוי לזיהוי הרכב"},
                "vehicle_kind": {
                    "type": "string",
                    "enum": ["private", "commercial", "taxi", "rental",
                             "driving_school", "dealer_stock"],
                },
                "primarily_business": {
                    "type": ["boolean", "null"],
                    "description": "רק אם המשתמש אמר במפורש — אחרת השאר null",
                },
                "attached_to_employee_with_use_value": {"type": "boolean"},
            },
            "required": ["label", "vehicle_kind"],
        },
        category="write",
        policy_action="expenses.manage_vehicle_profile",
        fn=_set_vehicle_profile,
    ),
    "get_ap_bills": ChatTool(
        name="get_ap_bills",
        description="קבלת רשימת חשבוניות ספקים לתשלום בטווח הימים הקרוב.",
        input_schema={
            "type": "object",
            "properties": {"days_ahead": {"type": "integer", "description": "טווח ימים קדימה", "default": 30}},
        },
        category="read",
        fn=_get_ap_bills,
    ),
    "get_pnl": ChatTool(
        name="get_pnl",
        description=(
            "דוח רווח והפסד — מבוסס ledger חי (Invoice/Bill/Expense בנטו), "
            "לא הערכה. מחזיר סכום מצטבר אחד עבור כל התקופה שנבחרה (revenue/"
            "cost_of_goods_sold/operating_expenses/net_income וכו'), ו-"
            "source='ledger'. זהו סיכום לתקופה כולה — אין כאן פירוט חודש-"
            "בחודש; לשאלה 'כמה הרווחתי בכל חודש בנפרד' אין לענות ממספר "
            "מצטבר זה."
        ),
        input_schema={
            "type": "object",
            "properties": {"months": {"type": "integer", "description": "אורך התקופה אחורה מהיום, בחודשים", "default": 6}},
        },
        category="read",
        fn=_get_pnl,
    ),
    "get_annual_report_draft": ChatTool(
        name="get_annual_report_draft",
        description=(
            "טיוטת דוח שנתי: 1301 (יחיד/עוסק) או 1214 (חברה). קריאה בלבד, "
            "אינו משודר לרשות המסים ואינו קובע דבר — draft=True תמיד, עם "
            "disclaimer ו-notes על מה לא נכלל (הכנסות נוספות, התאמות-מס, "
            "פחת). לפני שמבקשים טופס — לוודא מהו סוג ההתאגדות של הארגון "
            "(kb_lookup/rezef_help), לא לנחש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "form": {"type": "string", "enum": ["1301", "1214"]},
                "year": {"type": "integer", "description": "שנת המס"},
                "credit_points": {
                    "type": "number",
                    "description": "נקודות זיכוי (רק לטופס 1301, ברירת מחדל 2.25)",
                    "default": 2.25,
                },
            },
            "required": ["form", "year"],
        },
        category="read",
        fn=_get_annual_report_draft,
    ),
    "get_collection_cases": ChatTool(
        name="get_collection_cases",
        description="קבלת רשימת תיקי גבייה ידניים, אופציונלית מסוננת לפי סטטוס.",
        input_schema={
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["open", "promised", "paid", "escalated"]},
            },
        },
        category="read",
        fn=_get_collection_cases,
    ),
    "issue_document": ChatTool(
        name="issue_document",
        description=(
            "הפקת מסמך חדש (חשבונית/קבלה/הצעת מחיר/זיכוי וכו') עבור לקוח. "
            "פעולת כתיבה אמיתית מול SUMIT — דורשת אישור מפורש של המשתמש לפני ביצוע."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "document_type": {"type": "string"},
                "customer_id": {"type": "string"},
                "customer_name": {"type": "string"},
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "description": {"type": "string"},
                            "quantity": {"type": "number"},
                            "unit_price": {"type": "number"},
                            "vat_rate": {"type": "number"},
                        },
                        "required": ["description", "unit_price"],
                    },
                },
                "original_invoice_id": {"type": "integer", "description": "למסמכי זיכוי בלבד"},
            },
            "required": ["document_type", "customer_id", "customer_name", "items"],
        },
        category="write",
        policy_action="invoices.issue",
        fn=_issue_document,
    ),
    # ---------------- W3 גל 1 (20/08/2026) ---------------- #
    "list_recurring": ChatTool(
        name="list_recurring",
        description=(
            "רשימת הוראות הקבע (חיובים חוזרים) של לקוח ב-SUMIT — כולל "
            "לא-פעילות, סכום ותאריך החיוב הבא. קריאת API אחת."
        ),
        input_schema={
            "type": "object",
            "properties": {"customer_id": {"type": "string"}},
            "required": ["customer_id"],
        },
        category="read",
        fn=_list_recurring,
    ),
    "create_recurring": ChatTool(
        name="create_recurring",
        description=(
            "יצירת הוראת קבע חדשה ללקוח (חיוב חודשי חוזר) דרך SUMIT. "
            "משתמשת באמצעי התשלום השמור של הלקוח בלבד — לעולם לא מקבלת "
            "פרטי כרטיס. ולידציות חוק 18 מובנות: אין תאריך רטרואקטיבי "
            "(חיובי catch-up כפולים) ואין יום חיוב אחרי ה-28. פעולת "
            "כתיבה בתשלום — דורשת אישור מפורש של המשתמש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "customer_id": {"type": "string"},
                "item_name": {"type": "string"},
                "unit_price": {"type": "number", "description": "כולל מע\"מ"},
                "recurrence_months": {"type": "integer", "description": "מספר חודשי חיוב (1–120)"},
                "start_date": {"type": "string", "description": "YYYY-MM-DD, אופציונלי; לא רטרואקטיבי ולא אחרי ה-28"},
                "description": {"type": "string"},
            },
            "required": ["customer_id", "item_name", "unit_price", "recurrence_months"],
        },
        category="write",
        policy_action="recurring.create",
        fn=_create_recurring,
    ),
    "cancel_recurring": ChatTool(
        name="cancel_recurring",
        description=(
            "ביטול הוראת קבע פעילה של לקוח ב-SUMIT. פעולת כתיבה — "
            "דורשת אישור מפורש של המשתמש לפני ביצוע."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "recurring_id": {"type": "string"},
                "customer_id": {"type": "string"},
            },
            "required": ["recurring_id"],
        },
        category="write",
        policy_action="recurring_cancel.propose",
        fn=_cancel_recurring,
    ),
    "update_recurring": ChatTool(
        name="update_recurring",
        description=(
            "עדכון סכום או תאריך-החיוב-הבא של הוראת קבע קיימת. שינוי "
            "לקוח או מוצר בהוראה פעילה אסור (חוק 18) — לבטל וליצור חדשה. "
            "פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "recurring_id": {"type": "string"},
                "customer_id": {"type": "string"},
                "amount": {"type": "number"},
                "next_payment_date": {"type": "string", "description": "YYYY-MM-DD, לא רטרואקטיבי ולא אחרי ה-28"},
            },
            "required": ["recurring_id", "customer_id", "amount"],
        },
        category="write",
        policy_action="recurring.update",
        fn=_update_recurring,
    ),
    "cancel_document": ChatTool(
        name="cancel_document",
        description=(
            "ביטול מסמך ב-SUMIT (חשבונית/קבלה). שים לב: ביטול בסאמיט "
            "אינו מבטל בשע\"מ — מסמך ששודר לרשות דורש טיפול נפרד. "
            "פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {"document_id": {"type": "string"}},
            "required": ["document_id"],
        },
        category="write",
        policy_action="documents.cancel",
        fn=_cancel_document_tool,
    ),
    "get_customer_debt_report": ChatTool(
        name="get_customer_debt_report",
        description=(
            "דוח חובות לקוחות מ-SUMIT (getdebtreport) — מי חייב וכמה, "
            "לפי הספרים בפורטל. קריאת API אחת."
        ),
        input_schema={
            "type": "object",
            "properties": {"include_paid": {"type": "boolean"}},
        },
        category="read",
        fn=_get_customer_debt_report,
    ),
    "send_collection_sms": ChatTool(
        name="send_collection_sms",
        description=(
            "שליחת SMS תזכורת גבייה ללקוח. שער רגולטורי: עובד רק כשהארגון "
            "הפעיל תזכורות גבייה (opt-in) והגדיר שם שולח. בלי הודעה "
            "מפורשת — מנוסחת תזכורת מהחוב בספרים. פעולת כתיבה בתשלום — "
            "דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer"},
                "message": {"type": "string", "description": "אופציונלי — נוסח מותאם"},
            },
            "required": ["contact_id"],
        },
        category="write",
        policy_action="collections.contact",
        fn=_send_collection_sms,
    ),
    # ---------------- W3 גל 2 (20/08/2026) — כיסוי SUMIT מלא ---------------- #
    # מסמכים
    "get_customer_debt": ChatTool(
        name="get_customer_debt",
        description=(
            "יתרת החוב של לקוח בודד לפי הספרים ב-SUMIT (getdebt). "
            "לדוח חובות של כל הלקוחות יש get_customer_debt_report. "
            "קריאת API אחת."
        ),
        input_schema={
            "type": "object",
            "properties": {"customer_id": {"type": "string", "description": "מזהה הלקוח ב-SUMIT"}},
            "required": ["customer_id"],
        },
        category="read",
        fn=_get_customer_debt,
    ),
    # ---------------- W3 גל 2 (המשך, 21/08/2026) — סטטוס עסקאות סליקה ---------------- #
    "get_billing_status": ChatTool(
        name="get_billing_status",
        description=(
            "סטטוס הרצת חיוב (billing batch) במסוף האשראי של SUMIT, כולל "
            "פירוט העסקאות שבתוכה (getstatus). אם מודול הסליקה אינו "
            "מותקן בעסק — הקריאה נכשלת בהודעת שגיאה מהספק (honest-null, "
            "לא הצלחה מדומה). קריאת API אחת, קריאה חינמית."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "transaction_id": {"type": "string", "description": "מזהה הרצת החיוב (BillingIdentifier)"},
            },
            "required": ["transaction_id"],
        },
        category="read",
        fn=_get_billing_status,
    ),
    "get_transaction_status": ChatTool(
        name="get_transaction_status",
        description=(
            "סטטוס עסקת סליקה בודדת במסוף האשראי (gateway) של SUMIT — "
            "לפי מזהה עסקה ידוע (gettransaction). אם מודול הסליקה אינו "
            "מותקן בעסק — הקריאה נכשלת בהודעת שגיאה מהספק. קריאת API "
            "אחת, קריאה חינמית."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "transaction_id": {"type": "string", "description": "מזהה העסקה במסוף"},
            },
            "required": ["transaction_id"],
        },
        category="read",
        fn=_get_transaction_status,
    ),
    "get_next_document_number": ChatTool(
        name="get_next_document_number",
        description=(
            "המספר הבא בסדרת מסמכים ב-SUMIT (חשבונית/קבלה וכו') — קריאה "
            "בלבד, קריאת API אחת."
        ),
        input_schema={
            "type": "object",
            "properties": {"document_type": {"type": "string", "description": "סוג המסמך, למשל invoice/receipt"}},
            "required": ["document_type"],
        },
        category="read",
        fn=_get_next_document_number,
    ),
    "set_next_document_number": ChatTool(
        name="set_next_document_number",
        description=(
            "קביעת המספר הבא בסדרת מסמכים ב-SUMIT. זהירות: רצף המספור "
            "הוא דרישה חוקית — אין לדלג/ליצור חורים במספור אלא בפתיחת "
            "סדרה מסודרת. פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "document_type": {"type": "string"},
                "next_number": {"type": "integer", "minimum": 1},
            },
            "required": ["document_type", "next_number"],
        },
        category="write",
        policy_action="accounting.writeback.propose",
        fn=_set_next_document_number,
    ),
    "list_sumit_documents": ChatTool(
        name="list_sumit_documents",
        description=(
            "רשימת מסמכים ישירות מ-SUMIT (כולל טיוטות) עם סינון סוג/"
            "תאריכים — בניגוד ל-list_invoices שקורא מהספרים המקומיים של "
            "רצף. קריאת API אחת — להשתמש רק כשנדרש מצב הפורטל העדכני "
            "ולא מספיק המידע המקומי (משמעת עלויות)."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "document_type": {"type": "string", "description": "סוג מסמך (אופציונלי)"},
                "from_date": {"type": "string", "description": "YYYY-MM-DD"},
                "to_date": {"type": "string", "description": "YYYY-MM-DD"},
                "limit": {"type": "integer", "default": 20},
            },
        },
        category="read",
        fn=_list_sumit_documents,
    ),
    "move_document_to_books": ChatTool(
        name="move_document_to_books",
        description=(
            "תיוק מסמך טיוטה לספרים ב-SUMIT (movetobooks) — פעולת ספרים "
            "בלתי-הפיכה: מסמך מתויק נכנס לדוחות ואינו ניתן לעריכה חופשית "
            "(חוק 7: כל קובץ נשאר טיוטה עד שמירה כמסמך סופי). פעולת "
            "כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {"document_id": {"type": "string"}},
            "required": ["document_id"],
        },
        category="write",
        policy_action="accounting.writeback.propose",
        fn=_move_document_to_books,
    ),
    "create_document_from_existing": ChatTool(
        name="create_document_from_existing",
        description=(
            "שכפול מסמך קיים ב-SUMIT למופע המתוזמן הבא שלו (scheduled "
            "documents) — יוצר מסמך אמיתי חדש. אין ב-API תזמון מסמך "
            "מפרטים גולמיים — רק שכפול DocumentID קיים. פעולת כתיבה — "
            "דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {"document_id": {"type": "string", "description": "מזהה המסמך המקורי ב-SUMIT"}},
            "required": ["document_id"],
        },
        category="write",
        policy_action="invoices.issue",
        fn=_create_document_from_existing,
    ),
    # CRM
    "list_crm_entities": ChatTool(
        name="list_crm_entities",
        description="רשימת ישויות CRM בתיקייה נתונה ב-SUMIT, עם עימוד. קריאת API אחת.",
        input_schema={
            "type": "object",
            "properties": {
                "folder_id": {"type": "string", "description": "שם/מזהה התיקייה (למשל Customers)"},
                "limit": {"type": "integer", "default": 50},
                "offset": {"type": "integer", "default": 0},
            },
            "required": ["folder_id"],
        },
        category="read",
        fn=_list_crm_entities,
    ),
    "get_crm_entity": ChatTool(
        name="get_crm_entity",
        description="פרטי ישות CRM בודדת ב-SUMIT (כל השדות). קריאת API אחת.",
        input_schema={
            "type": "object",
            "properties": {"entity_id": {"type": "string"}},
            "required": ["entity_id"],
        },
        category="read",
        fn=_get_crm_entity,
    ),
    "count_crm_entity_usage": ChatTool(
        name="count_crm_entity_usage",
        description=(
            "בכמה מקומות ישות CRM נמצאת בשימוש — יש להריץ לפני מחיקה/"
            "ארכוב כדי לא לשבור קישורים. קריאת API אחת."
        ),
        input_schema={
            "type": "object",
            "properties": {"entity_id": {"type": "string"}},
            "required": ["entity_id"],
        },
        category="read",
        fn=_count_crm_entity_usage,
    ),
    "get_crm_entity_html": ChatTool(
        name="get_crm_entity_html",
        description=(
            "תצוגת הדפסה (HTML) של ישות CRM — שימושי להצגת כרטיס לקוח "
            "מלא. עד 15,000 תווים (truncated=true אם קוצץ). 3 קריאות API."
        ),
        input_schema={
            "type": "object",
            "properties": {"entity_id": {"type": "string"}},
            "required": ["entity_id"],
        },
        category="read",
        fn=_get_crm_entity_html,
    ),
    "get_crm_folder": ChatTool(
        name="get_crm_folder",
        description=(
            "סכימת תיקיית CRM — אילו שדות קיימים ומה שמותיהם. יש להריץ "
            "לפני create_crm_entity כדי למלא שמות שדות אמיתיים ולא לנחש."
        ),
        input_schema={
            "type": "object",
            "properties": {"folder_id": {"type": "string"}},
            "required": ["folder_id"],
        },
        category="read",
        fn=_get_crm_folder,
    ),
    "list_crm_folders": ChatTool(
        name="list_crm_folders",
        description="רשימת כל תיקיות ה-CRM ב-SUMIT. קריאת API אחת.",
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_list_crm_folders,
    ),
    "list_crm_views": ChatTool(
        name="list_crm_views",
        description="רשימת ה-views השמורים של תיקיית CRM (לפי מזהה מספרי). קריאת API אחת.",
        input_schema={
            "type": "object",
            "properties": {"folder_id": {"type": "string", "description": "מזהה תיקייה מספרי"}},
            "required": ["folder_id"],
        },
        category="read",
        fn=_list_crm_views,
    ),
    "create_crm_entity": ChatTool(
        name="create_crm_entity",
        description=(
            "יצירת ישות CRM חדשה (לקוח/ספק/רשומה) ב-SUMIT. שמות השדות "
            "חייבים להתאים לסכימת התיקייה (get_crm_folder) — אל תנחש "
            "שמות שדות. פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "folder_id": {"type": "string"},
                "fields": {
                    "type": "object",
                    "description": "מפת שם-שדה → ערך לפי סכימת התיקייה",
                },
            },
            "required": ["folder_id", "fields"],
        },
        category="write",
        policy_action="crm.manage",
        fn=_create_crm_entity,
    ),
    "update_crm_entity": ChatTool(
        name="update_crm_entity",
        description=(
            "עדכון שדות של ישות CRM קיימת ב-SUMIT. פעולת כתיבה — דורשת "
            "אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "entity_id": {"type": "string"},
                "folder_id": {"type": "string"},
                "fields": {"type": "object"},
            },
            "required": ["entity_id", "folder_id", "fields"],
        },
        category="write",
        policy_action="crm.manage",
        fn=_update_crm_entity,
    ),
    "archive_crm_entity": ChatTool(
        name="archive_crm_entity",
        description=(
            "ארכוב ישות CRM (הסתרה בלי מחיקה) — הבחירה הבטוחה כשהישות "
            "בשימוש. פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {"entity_id": {"type": "string"}},
            "required": ["entity_id"],
        },
        category="write",
        policy_action="crm.manage",
        fn=_archive_crm_entity,
    ),
    "delete_crm_entity": ChatTool(
        name="delete_crm_entity",
        description=(
            "מחיקת ישות CRM לצמיתות ב-SUMIT. יש להריץ קודם "
            "count_crm_entity_usage — ישות בשימוש עדיף לארכב "
            "(archive_crm_entity) ולא למחוק. פעולת כתיבה בלתי-הפיכה — "
            "דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {"entity_id": {"type": "string"}},
            "required": ["entity_id"],
        },
        category="write",
        policy_action="crm.manage",
        fn=_delete_crm_entity,
    ),
    # אמצעי תשלום שמורים
    "get_payment_methods": ChatTool(
        name="get_payment_methods",
        description=(
            "אמצעי התשלום השמורים של לקוח ב-SUMIT — סוג, 4 ספרות אחרונות "
            "ותוקף בלבד (לעולם לא מספר כרטיס מלא). קריאת API אחת."
        ),
        input_schema={
            "type": "object",
            "properties": {"customer_id": {"type": "string"}},
            "required": ["customer_id"],
        },
        category="read",
        fn=_get_payment_methods,
    ),
    "set_payment_method": ChatTool(
        name="set_payment_method",
        description=(
            "קביעת אמצעי התשלום הפעיל של לקוח — לפי מזהה אמצעי קיים או "
            "טוקן חד-פעמי מ-payments.js בלבד. לעולם לא מקבל פרטי כרטיס "
            "(מספר/CVV/תוקף) — אם משתמש מכתיב פרטי כרטיס בצ'אט, סרב "
            "והפנה לדף תשלום. פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "customer_id": {"type": "string"},
                "payment_method_id": {
                    "type": "string",
                    "description": "מזהה אמצעי שמור או טוקן חד-פעמי — לא מספר כרטיס",
                },
            },
            "required": ["customer_id", "payment_method_id"],
        },
        category="write",
        policy_action="crm.manage",
        fn=_set_payment_method,
    ),
    "remove_payment_method": ChatTool(
        name="remove_payment_method",
        description=(
            "הסרת אמצעי התשלום השמור של לקוח ב-SUMIT. זהירות: הוראות "
            "קבע פעילות של הלקוח ייכשלו בחיוב הבא ללא אמצעי שמור. פעולת "
            "כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {"customer_id": {"type": "string"}},
            "required": ["customer_id"],
        },
        category="write",
        policy_action="crm.manage",
        fn=_remove_payment_method,
    ),
    # סליקה בטוחה
    "charge_customer": ChatTool(
        name="charge_customer",
        description=(
            "חיוב לקוח בפועל מאמצעי התשלום השמור שלו (או טוקן) — כסף "
            "אמיתי, פעולה בתשלום אצל הספק. לעולם לא מקבל פרטי כרטיס. "
            "ביטול עסקה אפשרי רק ביום העסקה ובסכום מלא; אחרת זיכוי "
            "(חוק 16). פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "customer_id": {"type": "string"},
                "amount": {"type": "number", "description": "בש\"ח, כולל מע\"מ"},
                "description": {"type": "string"},
                "payment_method_id": {
                    "type": "string",
                    "description": "אופציונלי — מזהה אמצעי שמור/טוקן; בהיעדרו האמצעי השמור הפעיל",
                },
                "installments": {"type": "integer", "default": 1},
            },
            "required": ["customer_id", "amount"],
        },
        category="write",
        policy_action="billing.charge",
        fn=_charge_customer,
    ),
    "begin_payment_redirect": ChatTool(
        name="begin_payment_redirect",
        description=(
            "יצירת דף תשלום מאוחסן ב-SUMIT לסכום חופשי (לא צמוד "
            "לחשבונית — לזה יש create_payment_link) עם כתובת חזרה. הלקוח "
            "מזין את פרטי הכרטיס בדף המאובטח — לא בצ'אט. פעולת כתיבה — "
            "דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "amount": {"type": "number"},
                "description": {"type": "string"},
                "return_url": {"type": "string", "description": "כתובת חזרה אחרי תשלום"},
                "customer_id": {"type": "string"},
            },
            "required": ["amount", "description", "return_url"],
        },
        category="write",
        policy_action="payment_link.create",
        fn=_begin_payment_redirect,
    ),
    "get_reference_numbers": ChatTool(
        name="get_reference_numbers",
        description=(
            "מספרי אסמכתא (שב\"א) לעסקאות סליקה לפי מזהי עסקה — לבירור "
            "מול חברת האשראי. קריאת API אחת."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "transaction_ids": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["transaction_ids"],
        },
        category="read",
        fn=_get_reference_numbers,
    ),
    # תקשורת
    "send_multiple_sms": ChatTool(
        name="send_multiple_sms",
        description=(
            "שליחת SMS למספר נמענים (אותו נוסח נשלח כ-batch אחד). אותו "
            "שער רגולטורי כמו send_collection_sms: עובד רק אחרי opt-in "
            "ושם שולח מוגדר. פעולה בתשלום — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "messages": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "phone": {"type": "string"},
                            "message": {"type": "string"},
                        },
                        "required": ["phone", "message"],
                    },
                },
            },
            "required": ["messages"],
        },
        category="write",
        policy_action="collections.contact",
        fn=_send_multiple_sms,
    ),
    "send_fax": ChatTool(
        name="send_fax",
        description=(
            "שליחת פקס דרך SUMIT — מקבל את תוכן הקובץ כ-base64 (שליחה "
            "לפי URL אינה נתמכת ב-API). פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "fax_number": {"type": "string"},
                "document_base64": {"type": "string", "description": "תוכן PDF מקודד base64"},
            },
            "required": ["fax_number", "document_base64"],
        },
        category="write",
        policy_action="comms.send",
        fn=_send_fax,
    ),
    "create_ticket": ChatTool(
        name="create_ticket",
        description=(
            "פתיחת פניית שירות (טיקט) במודול שירות הלקוחות של SUMIT. "
            "פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "subject": {"type": "string"},
                "description": {"type": "string"},
                "customer_id": {"type": "string"},
            },
            "required": ["subject", "description"],
        },
        category="write",
        policy_action="comms.send",
        fn=_create_ticket,
    ),
    "list_mailing_lists": ChatTool(
        name="list_mailing_lists",
        description="רשימות התפוצה (אימייל) הקיימות ב-SUMIT. קריאת API אחת.",
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_list_mailing_lists,
    ),
    "add_to_mailing_list": ChatTool(
        name="add_to_mailing_list",
        description=(
            "הוספת נמען לרשימת תפוצה (אימייל) ב-SUMIT. יש לוודא שהנמען "
            "הסכים לדיוור (חוק הספאם — תיקון 40) לפני ההוספה. פעולת "
            "כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "list_id": {"type": "string"},
                "email": {"type": "string"},
                "name": {"type": "string"},
            },
            "required": ["list_id", "email"],
        },
        category="write",
        policy_action="comms.send",
        fn=_add_to_mailing_list,
    ),
    "list_sms_senders": ChatTool(
        name="list_sms_senders",
        description="שמות השולח המאושרים ל-SMS בתיק ה-SUMIT. קריאת API אחת.",
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_list_sms_senders,
    ),
    # מלאי, טריגרים ואימות בנק
    "list_stock": ChatTool(
        name="list_stock",
        description="רשימת פריטי המלאי וכמויותיהם מ-SUMIT. קריאת API אחת.",
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_list_stock,
    ),
    "subscribe_trigger": ChatTool(
        name="subscribe_trigger",
        description=(
            "הרשמה לטריגר (webhook) של SUMIT — התראה לכתובת https על "
            "אירועים בתיק. מגבלות הספק (חוק 27): timeout 10 שניות, 5 "
            "ניסיונות ואז השהיה, אין חתימה על ה-payload. פעולת כתיבה — "
            "דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "trigger_type": {"type": "string", "description": "סוג הטריגר ב-SUMIT"},
                "webhook_url": {"type": "string", "description": "כתובת https בלבד"},
            },
            "required": ["trigger_type", "webhook_url"],
        },
        category="write",
        policy_action="integrations.manage",
        fn=_subscribe_trigger,
    ),
    "unsubscribe_trigger": ChatTool(
        name="unsubscribe_trigger",
        description=(
            "ביטול הרשמה לטריגר (webhook) — הביטול נעשה לפי הכתובת "
            "שנרשמה, לא לפי מזהה. פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {"webhook_url": {"type": "string", "description": "הכתובת שנרשמה"}},
            "required": ["webhook_url"],
        },
        category="write",
        policy_action="integrations.manage",
        fn=_unsubscribe_trigger,
    ),
    "verify_bank_account": ChatTool(
        name="verify_bank_account",
        description=(
            "אימות פרטי חשבון בנק (בנק/סניף/חשבון) מול SUMIT — מחזיר האם "
            "הסניף תקין והאם החשבון מוגבל. יש להריץ לפני הוספת ספק "
            "לקובץ מס\"ב או לפני העברה ראשונה לחשבון חדש. קריאת API אחת."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "bank_number": {"type": "string", "description": "קוד בנק"},
                "branch_number": {"type": "string", "description": "מספר סניף"},
                "account_number": {"type": "string", "description": "מספר חשבון"},
            },
            "required": ["bank_number", "branch_number", "account_number"],
        },
        category="read",
        fn=_verify_bank_account,
    ),
    "log_collection_attempt": ChatTool(
        name="log_collection_attempt",
        description=(
            "רישום ניסיון גבייה (שיחה/מייל) על תיק גבייה קיים, כולל התוצאה. "
            "פעולת כתיבה — דורשת אישור מפורש של המשתמש לפני ביצוע."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "case_id": {"type": "integer"},
                "channel": {"type": "string", "enum": ["phone", "email", "sms"]},
                "outcome": {"type": "string", "enum": ["promised", "paid", "escalate", "no_answer", "refused"]},
                "notes": {"type": "string"},
                "promise_date": {"type": "string", "description": "ISO date, רק אם outcome=promised"},
            },
            "required": ["case_id", "channel", "outcome"],
        },
        category="write",
        policy_action="collections.contact",
        fn=_log_collection_attempt,
    ),
    "search_contacts": ChatTool(
        name="search_contacts",
        description="חיפוש אנשי קשר (לקוחות/ספקים) לפי חלק משם.",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "חלק משם איש הקשר"},
                "contact_type": {"type": "string", "enum": ["customer", "vendor"]},
            },
            "required": ["query"],
        },
        category="read",
        fn=_search_contacts,
    ),
    "get_trial_balance": ChatTool(
        name="get_trial_balance",
        description=(
            "מאזן בוחן — סך חובה מול זכות פר כרטיס, מחושב מהספרים של רצף. "
            "מחזיר `is_final`: מאזן שאינו מאוזן או שיש מנות פתוחות אינו "
            "סופי ואין לדווח לפיו."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "start": {"type": "string", "description": "תאריך התחלה YYYY-MM-DD"},
                "end": {"type": "string", "description": "תאריך סיום YYYY-MM-DD"},
            },
        },
        category="read",
        fn=_get_trial_balance,
    ),
    "get_balance_sheet": ChatTool(
        name="get_balance_sheet",
        description=(
            "מאזן לתאריך (נכסים, התחייבויות, הון) — אותו מאזן שמוצג במסך המאזן. "
            "מחזיר סכומי סעיפים ועד 10 שורות מובילות לסעיף (עם omitted_lines אם קוצר). "
            "אם קיים רק ייצוא פורטל, המאזן הוא לתאריך הייצוא (as_of) ולא לתאריך שנשאל. "
            "status=unknown או total=null פירושו לא ידוע, לא אפס; status=compared "
            "מציג פורטל מול ספרים עם הפרש. אין קריאה לספק."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "as_of": {"type": "string", "description": "תאריך המאזן YYYY-MM-DD (ברירת מחדל: היום)"},
            },
        },
        category="read",
        fn=_get_balance_sheet,
    ),
    "compare_periods": ChatTool(
        name="compare_periods",
        description=(
            "השוואת תקופות: בנק מול ספרים מול תקציב, לכל חודש/רבעון/שנה — לשאלות "
            "'כמה לפי חודשים', 'השווה תקופות', 'תקציב מול ביצוע', 'בנק מול ספרים'. "
            "אותו payload של מסכי /pnl /budget /cashflow. מצב רווח חסום "
            "(profit_claim.allowed=false) או missing_label מועבר כמות שהוא: חסר אינו אפס. "
            "עד 24 תקופות; מעבר לכך יש לצמצם טווח. אין קריאה לספק."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "start": {"type": "string", "description": "תאריך התחלה YYYY-MM-DD"},
                "end": {"type": "string", "description": "תאריך סיום YYYY-MM-DD"},
                "grain": {"type": "string", "enum": ["month", "quarter", "year"],
                          "description": "רזולוציה: month/quarter/year"},
            },
            "required": ["start", "end", "grain"],
        },
        category="read",
        fn=_compare_periods,
    ),
    "get_financial_ratios": ChatTool(
        name="get_financial_ratios",
        description=(
            "יחסים פיננסיים (חוב להון, שולי רווח נקי, יחס שוטף, שולי גולמי) הנגזרים "
            "רק מהמאזן ומהדוח התקופתי שבמסכים. לכל יחס: מונה, מכנה, מקור ותאריך. "
            "רק חוב להון ושולי רווח נקי יכולים להניב מספר; current_ratio ו-gross_margin "
            "יוחזרו null עם סיבה עד שמערכת החשבונות תבדיל שוטף/לא שוטף ועלות מכר. "
            "ברירת המחדל לתקופה אחת: year באותה שנה, אחרת quarter. "
            "נתון חסר/חסום/מכנה אפס מחזיר value=null עם reason_he, לעולם לא 0. "
            "אין קריאה לספק."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "as_of": {"type": "string", "description": "תאריך המאזן YYYY-MM-DD (ברירת מחדל: היום)"},
                "start": {"type": "string", "description": "תחילת התקופה YYYY-MM-DD (ברירת מחדל: 1 בינואר)"},
                "end": {"type": "string", "description": "סוף התקופה YYYY-MM-DD (ברירת מחדל: as_of)"},
                "grain": {"type": "string", "enum": ["month", "quarter", "year"],
                          "description": "ברירת מחדל: year באותה שנה, אחרת quarter"},
            },
        },
        category="read",
        fn=_get_financial_ratios,
    ),
    "get_open_batches": ChatTool(
        name="get_open_batches",
        description=(
            "מנות פתוחות בספרים. SUMIT אינה חושפת קריאת מנות ב-API — "
            "הכלי מחזיר זאת במפורש ומפנה למסך בפורטל, במקום להעמיד פנים "
            "שאין מנות פתוחות."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_open_batches,
    ),
    "propose_books_batch": ChatTool(
        name="propose_books_batch",
        description=(
            "הצעת יצירת מנה בספרים (רישום בלתי-הפיך). אינו מבצע — יוצר "
            "הצעה שדורשת אישור בעלים מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "description": {"type": "string", "description": "תיאור המנה"},
            },
            "required": ["description"],
        },
        category="write",
        fn=_propose_books_batch,
        # רישום לספרים הוא writeback חשבונאי — אותה משפחת הרשאות של
        # כל כתיבה חוזרת למערכת ההנה"ח, ולא פעולת חתימה נפרדת: ההצעה
        # עצמה אינה מבצעת דבר. הביצוע עובר בחוזה הפעולות הבלתי-הפיכות.
        policy_action="accounting.writeback.propose",
    ),
    "get_ledger_card": ChatTool(
        name="get_ledger_card",
        description="כרטסת של לקוח/ספק ספציפי — חשבוניות/חשבונות ותשלומים כרונולוגית עם יתרה רצה.",
        input_schema={
            "type": "object",
            "properties": {"contact_id": {"type": "integer", "description": "מזהה איש הקשר"}},
            "required": ["contact_id"],
        },
        category="read",
        fn=_get_ledger_card,
    ),
    "get_sumit_budget_status": ChatTool(
        name="get_sumit_budget_status",
        description=(
            "כמה קריאות SUMIT נשארו החודש והיום (וכמה פעולות בתשלום) — "
            "מהמונים המקומיים בלבד, בלי לצרוך אף קריאת API."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_sumit_budget_status,
    ),
    "prepare_vat_filing": ChatTool(
        name="prepare_vat_filing",
        description=(
            "הכנת דוח מע\"מ לתקופה: מספרי הדוח + אימות משולש + מוכנות "
            "PCN874, הכל מהנתונים המקומיים. אינו משדר — השידור ידני של "
            "הבעלים בלבד."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "year": {"type": "integer", "description": "שנת הדיווח"},
                "month": {"type": "integer", "description": "חודש תחילת התקופה"},
                "months": {"type": "integer", "description": "אורך התקופה בחודשים", "default": 1},
            },
            "required": ["year", "month"],
        },
        category="read",
        fn=_prepare_vat_filing,
    ),
    "get_vat_position": ChatTool(
        name="get_vat_position",
        description="מצב מע\"מ נוכחי (עסקאות/תשומות/נטו לתשלום או להחזר), מבוסס על המסמכים בפועל.",
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_vat_position,
    ),
    "get_cashflow": ChatTool(
        name="get_cashflow",
        description="תחזית תזרים מזומנים שבועית קדימה.",
        input_schema={
            "type": "object",
            "properties": {"weeks": {"type": "integer", "description": "מספר שבועות", "default": 12}},
        },
        category="read",
        fn=_get_cashflow,
        truth_class="forecast",
    ),
    "list_invoices": ChatTool(
        name="list_invoices",
        description="רשימת מסמכים שהופקו (חשבוניות וכו'), אופציונלית מסוננת לפי סטטוס.",
        input_schema={
            "type": "object",
            "properties": {
                "status": {"type": "string"},
                "limit": {"type": "integer", "default": 20},
            },
        },
        category="read",
        fn=_list_invoices,
    ),
    "get_engine_status": ChatTool(
        name="get_engine_status",
        description="סטטוס מנוע ההנהלת-חשבונות הנגזר (כמות תנועות, האם מאוזן).",
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_engine_status,
    ),
    "create_payment_link": ChatTool(
        name="create_payment_link",
        description=(
            "יצירת קישור תשלום מאובטח (עמוד תשלום מאוחסן ב-SUMIT) עבור היתרה הפתוחה "
            "בחשבונית, באמצעות בקשת גבייה מקושרת שכבר אושרה. חובה למסור approval_id; קישור אינו תשלום שהושלם."
        ),
        input_schema={
            "type": "object",
            "properties": {"invoice_id": {"type": "integer"}, "approval_id": {"type": "integer"}},
            "required": ["invoice_id", "approval_id"],
        },
        category="write",
        policy_action="payment_link.create",
        fn=_create_payment_link,
    ),
    "create_bank_payment_request": ChatTool(
        name="create_bank_payment_request",
        description="Execute an already approved invoice-linked Open Finance collection request. The payer must still authorize in the bank; creation never means paid.",
        input_schema={"type":"object", "properties":{
            "invoice_id":{"type":"integer"}, "approval_id":{"type":"integer"}},
            "required":["invoice_id","approval_id"]},
        category="write", policy_action="bank_payment.propose", fn=_create_bank_payment_request,
    ),
    "connect_bank_account": ChatTool(
        name="connect_bank_account",
        description=(
            "מתחיל מסע חיבור חשבון בנק בבנקאות פתוחה (Open Finance) ומחזיר קישור "
            "(connect_url) שיש לשלוח ללקוח כדי שישלים את מסך אישור שיתוף המידע מול "
            "הבנק שלו. פעולת כתיבה אמיתית — יוצרת חיבור חדש מול Open Finance — דורשת "
            "אישור מפורש של המשתמש לפני ביצוע."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "psu_id": {"type": "string", "description": "ת.ז. בעל החשבון (אופציונלי)"},
                "psu_corporate_id": {"type": "string", "description": "ח.פ. לחשבון עסקי (אופציונלי)"},
                "provider_ids": {
                    "type": "array", "items": {"type": "string"},
                    "description": "סינון לבנק/ים ספציפיים; השמטה מציגה מסך בחירת בנק (אופציונלי)",
                },
            },
        },
        category="write",
        policy_action="bank_connection.create",
        fn=_connect_bank_account,
    ),
    "list_expenses": ChatTool(
        name="list_expenses",
        description=(
            "רשימת הוצאות עם סינון (סטטוס, קטגוריה, טווח תאריכים, חיפוש חופשי לפי "
            "שם ספק) — עד 50 שורות מוחזרות, עם count וסה\"כ (amount/vat) על כל "
            "הסט המסונן, לא רק על השורות המוצגות."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["pending", "filed", "error"]},
                "category": {"type": "string", "description": "מפתח קטגוריה, מובנית או כרטיס מותאם אישית"},
                "from_date": {"type": "string", "description": "ISO date"},
                "to_date": {"type": "string", "description": "ISO date"},
                "supplier": {"type": "string", "description": "התאמה חלקית לשם ספק"},
            },
        },
        category="read",
        fn=_list_expenses,
    ),
    "get_pcn874_readiness": ChatTool(
        name="get_pcn874_readiness",
        description="דוח מוכנות PCN874 — אילו הוצאות מתויקות חסרות ח.פ/מע\"מ וסיכום סכומים.",
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_pcn874_readiness,
    ),
    "create_expense_category": ChatTool(
        name="create_expense_category",
        description=(
            "פתיחת קטגוריית/כרטיס הוצאה מותאם אישית לארגון, עם מילות מפתח "
            "אופציונליות לסיווג אוטומטי עתידי. פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "מזהה ייחודי (slug) לכרטיס"},
                "name_he": {"type": "string", "description": "שם תצוגה בעברית"},
                "keywords": {
                    "type": "array", "items": {"type": "string"},
                    "description": "מילות מפתח לסיווג אוטומטי (אופציונלי)",
                },
            },
            "required": ["key", "name_he"],
        },
        category="write",
        policy_action="expenses.manage_categories",
        fn=_create_expense_category,
    ),
    "set_expense_category": ChatTool(
        name="set_expense_category",
        description=(
            "שינוי קטגוריית הוצאה בודדת (לפי מזהה) — מובנית או כרטיס מותאם "
            "אישית קיים. פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "expense_id": {"type": "integer"},
                "category": {"type": "string"},
            },
            "required": ["expense_id", "category"],
        },
        category="write",
        policy_action="expenses.review",
        fn=_set_expense_category,
    ),
    "get_learned_rules": ChatTool(
        name="get_learned_rules",
        description=(
            "מה מושקו למד על סיווג הוצאות מתיקוני משתמש קודמים בצ'אט/במסך "
            "הוצאות — לכל כלל: ספק, קטגוריה, וכמה תיקונים ביססו אותו (סף: 3 "
            "תיקונים לאותו ספק). מציג גם ספקים שעדיין מתחת לסף, כדי לראות "
            "מה עוד לא הפך לכלל בפועל. קריאה בלבד."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_learned_rules,
    ),
    "classify_pending_expenses": ChatTool(
        name="classify_pending_expenses",
        description=(
            "סיווג אוטומטי גורף של הוצאות ממתינות (status=pending) שעדיין ללא "
            "קטגוריה אמיתית — מחזיר פירוט כמות לפי קטגוריה. פעולת כתיבה — "
            "דורשת אישור מפורש."
        ),
        input_schema={"type": "object", "properties": {}},
        category="write",
        policy_action="expenses.classify",
        fn=_classify_pending_expenses,
    ),
    "propose_expense_filing": ChatTool(
        name="propose_expense_filing", description="הכנת הצעה ליצירת טיוטת הוצאה ב-SUMIT לפי מקור שמור. שומרת את הנתונים המדויקים לאישור מורשה חתימה; אינה קוראת לספק ואינה רושמת בספרים.",
        input_schema={"type": "object", "properties": {"expense_id": {"type": "integer"},
            "reason": {"type": "string", "minLength": 20, "maxLength": 2000}}, "required": ["expense_id", "reason"]},
        category="write", needs_user=True, policy_action="accounting.writeback.propose", fn=_propose_expense_filing),
    "file_expense": ChatTool(
        name="file_expense",
        description=(
            "ביצוע פעם אחת של הצעת הוצאה חתומה: יצירת טיוטת ספק ב-SUMIT ממקור שמור. "
            "דורש מזהה אישור עמיד; תשובת ספק אינה אימות מסמך, קליטה בספרים או תשלום. תוצאה לא ברורה חסומה לניסיון חוזר."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "expense_id": {"type": "integer", "description": "מזהה ההוצאה לתיוק"},
                "approval_id": {"type": "integer", "description": "מזהה הצעה שאושרה בידי מורשה חתימה"},
            },
            "required": ["expense_id", "approval_id"],
        },
        category="write",
        policy_action="expenses.file",
        needs_user=True,
        fn=_file_expense,
    ),
    "derive_document_sources": ChatTool(
        name="derive_document_sources",
        description="פיצול או מיזוג PDF לפי עמודים מפורשים ולאחר אישור המשתמש. כל עמוד נכלל פעם אחת; המקורות נשמרים ונחסמים מטיפול נוסף. אין חילוץ, רישום או תשלום.",
        input_schema={"type": "object", "properties": {
            "parents": {"type": "array", "minItems": 1, "maxItems": 10, "items": {"type": "object",
                "properties": {"document_id": {"type": "integer", "minimum": 1}, "version": {"type": "integer", "minimum": 1}},
                "required": ["document_id", "version"], "additionalProperties": False}},
            "outputs": {"type": "array", "minItems": 1, "maxItems": 100, "items": {"type": "object", "properties": {
                "filename": {"type": "string", "minLength": 1, "maxLength": 255},
                "pages": {"type": "array", "minItems": 1, "maxItems": 100, "items": {"type": "object", "properties": {
                    "document_id": {"type": "integer", "minimum": 1}, "page": {"type": "integer", "minimum": 1}},
                    "required": ["document_id", "page"], "additionalProperties": False}}},
                "required": ["filename", "pages"], "additionalProperties": False}},
            "reason": {"type": "string", "minLength": 20, "maxLength": 2000}},
            "required": ["parents", "outputs", "reason"], "additionalProperties": False},
        category="write", needs_user=True, policy_action="expenses.review", fn=_derive_document_sources,
        truth_class="unverified_needs_review"),
    "review_document_source": ChatTool(
        name="review_document_source",
        description="שמירת תיקון נתוני מקור עם סיבה וגרסה, לאחר אישור המשתמש. יוצרת טיוטה בלבד; אינה אישור חשבונאי, קליטה בספרים או תשלום. דורש מנהל ארגון פעיל.",
        input_schema={"type": "object", "properties": {
            "document_id": {"type": "integer"}, "version": {"type": "integer", "minimum": 1},
            "reason": {"type": "string", "minLength": 20, "maxLength": 2000},
            "fields": {"type": "object", "properties": {
                **{key: {"type": ["string", "null"]} for key in (
                    "supplier_name", "supplier_tax_id", "expense_date", "invoice_number", "currency", "document_type")},
                **{key: {"type": ["number", "null"]} for key in ("amount_total", "net_amount", "vat_amount")}},
                "additionalProperties": False}}, "required": ["document_id", "version", "reason", "fields"]},
        category="write", needs_user=True, policy_action="expenses.review", fn=_review_document_source,
        truth_class="unverified_needs_review"),
    "get_expense_intake_status": ChatTool(
        name="get_expense_intake_status",
        description=(
            "סטטוס קליטת קבלות דרך הצ'אט: כמה נקלטו היום מול התקרה היומית, "
            "וכמה הוצאות (טיוטות) ממתינות לתיוק. קריאה בלבד."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_expense_intake_status,
    ),
    "query_bank_transactions": ChatTool(
        name="query_bank_transactions",
        description=(
            "חיפוש/סינון תנועות בנק ואשראי (Open Finance) — לפי טווח תאריכים, "
            "טקסט חופשי בתיאור, סוג חשבון (CHECKING/CARD), כיוון (in=זיכוי/"
            "out=חיוב), ורק תנועות שלא הותאמו (only_unmatched). שימושי לשאלות "
            "כמו 'כמה הוצאתי על X' או 'מה נכנס/יצא מהחשבון החודש'. עד 50 שורות "
            "מוחזרות, אך count/total_amount משקפים את כל הסט המסונן (לא רק את "
            "השורות המוצגות)."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "date_from": {"type": "string", "description": "תאריך התחלה (ISO)"},
                "date_to": {"type": "string", "description": "תאריך סיום (ISO)"},
                "search": {"type": "string", "description": "חיפוש חופשי בתיאור התנועה"},
                "txn_type": {"type": "string", "enum": ["CHECKING", "CARD"]},
                "direction": {"type": "string", "enum": ["in", "out"], "description": "in=זיכוי, out=חיוב"},
                "only_unmatched": {"type": "boolean", "description": "רק תנועות שלא הותאמו למסמך", "default": False},
                "limit": {"type": "integer", "default": 50},
            },
        },
        category="read",
        fn=_query_bank_transactions,
    ),
    "get_bank_position": ChatTool(
        name="get_bank_position",
        description=(
            "תמונת מצב עדכנית לכל חשבון בנק/אשראי — יתרה, תאריך התנועה האחרונה "
            "וכמות תנועות. מסמן בפירוש אם קיימים נתונים 'זמניים' (is_provisional, "
            "טרם אושרו סופית דרך מסע ה-Open Finance) כדי שלא יוצגו כעובדה סופית."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_bank_position,
    ),
    "get_bank_reconciliation": ChatTool(
        name="get_bank_reconciliation",
        description=(
            "מצב ההתאמות בין תנועות הבנק למסמכי ההנה\"ח: כמה הותאמו, כמה "
            "לא, ודוגמאות משני הצדדים. קריאה בלבד — אינו שומר התאמות."
        ),
        input_schema={"type": "object", "properties": {}},
        # "read" ולא "write" — הכלי מריץ את מנוע ההתאמות עם persist=False
        # ואינו משנה שום שורה. שאלה בצ'אט לא מבצעת התאמות.
        category="read",
        fn=_get_bank_reconciliation,
        truth_class="verified",
    ),
    "get_missing_documents": ChatTool(
        name="get_missing_documents",
        description=(
            "איתור תנועות בנק יוצאות שלא הותאמו למסמך הנה\"ח וסיווגן: תשלומי "
            "מס/ביטוח לאומי, העברות, משיכות מזומן, סליקת אשראי (card_settlement), "
            "הוראות קבע, עמלות בנק, הלוואות ושכר — מול 'missing_document' שהן "
            "התנועות שבאמת חסר להן מסמך. מחזיר סה\"כ לכל קטגוריה ורשימת הספקים/"
            "התיאורים החוזרים (top_candidates) לפי ערוץ (בנק/אשראי)."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "date_from": {"type": "string", "description": "תאריך התחלה (ISO) — ברירת מחדל: כל ההיסטוריה"},
            },
        },
        category="read",
        fn=_get_missing_documents,
    ),
    "get_bank_expense_gap_alerts": ChatTool(
        name="get_bank_expense_gap_alerts",
        description=(
            "התרעות פתוחות ('missing_document') על הוצאות בבנק ללא מסמך הנה\"ח, "
            "שנוצרו ע\"י הסריקה היומית האוטומטית (cron/bank-gap-scan, מנוע פער "
            "בנק-חשבוניות) — לא סיווג בזמן אמת כמו get_missing_documents, אלא "
            "רשימת ההתרעות ששמורות כבר במערכת. שימושי לשאלה 'אילו הוצאות בלי "
            "חשבונית' / 'מה עוד לא תויק מהבנק' כשרוצים את הרשימה הרשמית "
            "שהתעדה נוצרה עליה."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_bank_expense_gap_alerts,
    ),
    "get_suppliers_missing_invoices": ChatTool(
        name="get_suppliers_missing_invoices",
        description=(
            "ספקים ששולם להם (בבנק/אשראי) אך אין כנגד התשלום מסמך הוצאה/"
            "חשבונית — אגרגציה ברמת ספק (לא תנועה בודדת) מעל מנוע פער "
            "בנק-חשבוניות, לטווח תאריכים חופשי (ברירת מחדל: 90 הימים "
            "האחרונים). מחזיר לכל ספק: מס' תשלומים, סה\"כ ששולם, מע\"מ "
            "משוער אבוד וטווח תאריכים; בנפרד — 'unidentified_transfers', "
            "העברות גנריות (כמו 'העברה לבנק אחר'/'הוראת קבע') שלא ניתן "
            "לזהות בהן ספק ספציפי. שימושי לשאלה 'מאילו ספקים חסרה לי "
            "חשבונית' / 'איפה אני מפסיד מע\"מ תשומות'."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "date_from": {"type": "string", "description": "תאריך התחלה (ISO) — ברירת מחדל: 90 יום אחורה"},
                "date_to": {"type": "string", "description": "תאריך סיום (ISO) — ברירת מחדל: היום"},
            },
        },
        category="read",
        fn=_get_suppliers_missing_invoices,
    ),
    "rezef_help": ChatTool(
        name="rezef_help",
        description=(
            "מדריך/מאגר-ידע פנימי על רצף עצמו — מה כל מסך במערכת עושה, איך "
            "מבצעים תהליך מסוים (הוצאות/מע\"מ/גבייה/מס\"ב/הנה\"ח וכו'), אילו "
            "כלים זמינים לעוזר עצמו, ומה המגבלות הידועות. ללא topic מחזיר "
            "אינדקס נושאים עם תקציר שורה לכל אחד; עם topic ידוע מחזיר את "
            "התוכן המלא של אותו נושא. יש להשתמש בכלי הזה לפני שעונים על "
            "שאלות 'איך עושים X' / 'מה רצף יודע לעשות' / 'איפה נמצא Y' — "
            "ולא לנחש מהזיכרון."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": (
                        "מפתח נושא (למשל expenses/vat/bookkeeping/reports/"
                        "collections/masav/office/bot/integrations/"
                        "limitations/overview). ריק או לא ידוע מחזיר את "
                        "אינדקס הנושאים."
                    ),
                },
            },
        },
        category="read",
        fn=_rezef_help,
    ),
    "get_cash_forecast": ChatTool(
        name="get_cash_forecast",
        description=(
            "תזרים חזוי ל-13 שבועות, לכל ישות ומאוחד — אותם מספרים כמו לשונית "
            "'תזרים חזוי' בדשבורד. עונה על 'כמה פנוי לי במסגרות', 'מתי אגיע "
            "למינוס/לחריגה ולמה', 'אילו צ׳קים והלוואות יורדים', 'מסגרת שפוקעת'. "
            "לכל שבוע: כניסות, יציאות, יתרת סגירה, מסגרת ו-headroom (פנוי). "
            "first_breach עם הסיבות, overdue (מועדים שעברו, סטטוס לא ידוע), "
            "missing (מה חסר כדי לחשב). null הוא לא ידוע, לא אפס. "
            "עדיף על get_credit_line_status, שבודק רק את מסגרת העו״ש."
        ),
        input_schema={
            "type": "object",
            "properties": {"slug": {"type": "string", "description": "דשבורד מסוים (אופציונלי)"}},
        },
        category="read",
        needs_user=True,
        fn=_get_cash_forecast,
    ),
    "list_dashboards": ChatTool(
        name="list_dashboards",
        description=(
            "רשימת הדשבורדים (/d/) של העסק בשיחה הזו: כתובת, כותרת, סטטוס ומצב גישה. "
            "לשאלות 'איזה דשבורדים יש לי', 'מה הקישור לדשבורד'. לנתוני התזרים "
            "עצמם השתמש ב-get_cash_forecast."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        needs_user=True,
        fn=_list_dashboards,
    ),
    "create_dashboard": ChatTool(
        name="create_dashboard",
        description=(
            "יצירת דשבורד /d/ חדש לעסק בשיחה הזו, כטיוטה. פעולת כתיבה — דורשת "
            "אישור מפורש. slug: אנגלית קטנה, ספרות ומקפים, 3 עד 48 תווים; אם "
            "המשתמש לא בחר, הצע אחד ושאל. הוספת ישות קשורה, שיוך חשבונות, שיתוף "
            "והפעלה נעשים במסך 'דשבורדים' באפליקציה, לא מהשיחה."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "slug": {"type": "string", "description": "כתובת הדשבורד, למשל my-business"},
                "title": {"type": "string", "description": "כותרת שתוצג בדשבורד"},
                "template": {"type": "string", "enum": ["generic", "restaurant", "services"]},
                "access_mode": {
                    "type": "string", "enum": list(_CHAT_DASHBOARD_ACCESS),
                    "description": "members (ברירת מחדל): חברי הארגון בלבד; link: גם בקישור שיתוף",
                },
            },
            "required": ["slug", "title"],
        },
        category="write",
        needs_user=True,
        policy_action="dashboards.manage",
        fn=_create_dashboard,
    ),
    "get_credit_line_status": ChatTool(
        name="get_credit_line_status",
        description=(
            "מסגרת אשראי בנקאית — האם/מתי צפויה חריגה או התקרבות (עד 10%) "
            "למסגרת האשראי הידועה, לפי הליכת יתרה יומית קדימה. עונה ישירות "
            "'מתי צפוי מינוס' (breach_date/warning_date) ו-min_headroom "
            "(המרווח המינימלי הצפוי). status='unknown' כשלא ידועה מסגרת "
            "אשראי לאף חשבון בנק."
        ),
        input_schema={
            "type": "object",
            "properties": {"days": {"type": "integer", "description": "טווח ימים קדימה", "default": 30}},
        },
        category="read",
        fn=_get_credit_line_status,
    ),
    "get_ar_health": ChatTool(
        name="get_ar_health",
        description=(
            "בריאות גבייה — מגמת DSO אמיתית (ממוצע ימי-תשלום בפועל, לא "
            "יעד) לאורך מספר חודשים, וסיכומי סיכון/גבייה מדוח הגיול "
            "(total_receivables, risk_summary, collection_summary). לפירוט "
            "לקוח-לקוח יש להשתמש ב-get_ar_aging."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "months": {"type": "integer", "description": "טווח חודשים למגמת DSO", "default": 12},
                "target_dso": {"type": "integer", "description": "יעד DSO להשוואה", "default": 30},
            },
        },
        category="read",
        fn=_get_ar_health,
    ),
    "get_cfo_insights": ChatTool(
        name="get_cfo_insights",
        description=(
            "תובנות CFO קיימות (persisted) — התרעות/המלצות שכבר נוצרו על "
            "ידי מנוע הניתוח (חיבורים, התאמות, גבייה, תזרים, ספקים, "
            "רווחיות, סגירת חודש, תקציב). קריאה בלבד — אינו מריץ ניתוח כבד "
            "מחדש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["active", "acknowledged", "resolved"], "default": "active"},
                "severity": {"type": "string", "enum": ["critical", "high", "medium", "low", "info"]},
                "limit": {"type": "integer", "default": 20},
            },
        },
        category="read",
        fn=_get_cfo_insights,
    ),
    "get_daily_brief": ChatTool(
        name="get_daily_brief",
        description=(
            "בריף הבוקר של היום בעברית (טקסט טהור, subject+text) — אדומים "
            "שדורשים טיפול היום, מזומן, תורים, וחייבים מובילים. מבוסס "
            "נתונים שכבר קיימים (DailySnapshot/CfoInsight) — אינו מריץ "
            "מחזור-בוקר חדש."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_daily_brief,
    ),
    "get_tax_estimate": ChatTool(
        name="get_tax_estimate",
        description=(
            "אומדן גס של מקדמת מס (הכנסה) לחודש — לא חישוב מחייב ולא ייעוץ "
            "מס. מחזיר תמיד method (הנוסחה) ו-caveat (הסתייגות מפורשת) "
            "ו-confidence='low'."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "year": {"type": "integer", "description": "ברירת מחדל: השנה הנוכחית"},
                "month": {"type": "integer", "description": "ברירת מחדל: החודש הנוכחי"},
            },
        },
        category="read",
        fn=_get_tax_estimate,
    ),
    "verify_filing": ChatTool(
        name="verify_filing",
        description=(
            "אימות משולש (3 בדיקות בלתי-תלויות: תיאום מול PCN874, חישוב "
            "עצמאי ובדיקות שפיות, שלמות קליטה והצלבה חיצונית) של דיווח "
            "המע\"מ לתקופה — קריאה בלבד. יש להריץ ולבדוק pass/warn/fail "
            "לפני כל שידור בפועל לרשות."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "year": {"type": "integer"},
                "month": {"type": "integer"},
                "months": {"type": "integer", "description": "אורך התקופה בחודשים", "default": 1},
                "basis": {"type": "string", "enum": ["document", "captured"], "default": "document"},
            },
            "required": ["year", "month"],
        },
        category="read",
        fn=_verify_filing,
    ),
    "email_report": ChatTool(
        name="email_report",
        description=(
            "שליחת דוח כספי (רווח והפסד / מאזן / תזרים חזוי) כקובץ Excel "
            "מצורף במייל. פעולת כתיבה — דורשת אישור מפורש של המשתמש לפני "
            "שליחה בפועל. "
            "אבטחת נמען — חובה: recipient_email מותר להיות אך ורק כתובת "
            "שהמשתמש הקליד במפורש בשיחה הנוכחית, או כתובת של איש קשר קיים "
            "של הארגון (יש לאתר אותו קודם עם search_contacts/get_ledger_card "
            "אם לא ידוע בוודאות) — לעולם אין להמציא או לנחש כתובת מייל."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "report_type": {
                    "type": "string",
                    "enum": ["profit_loss", "balance_sheet", "cash_flow"],
                },
                "recipient_email": {
                    "type": "string",
                    "description": "כתובת שהמשתמש כתב במפורש, או מייל של איש קשר קיים",
                },
                "period_months": {
                    "type": "integer",
                    "description": "P&L: חודשים אחורה (ברירת מחדל 6). תזרים: חודשי חיזוי קדימה (ברירת מחדל 12).",
                },
                "year": {"type": "integer", "description": "מאזן: שנה ל'נכון ל-תאריך' (ברירת מחדל: היום)"},
                "month": {"type": "integer", "description": "מאזן: חודש ל'נכון ל-תאריך' (ברירת מחדל: היום)"},
                "note": {"type": "string", "description": "טקסט חופשי אופציונלי לגוף המייל"},
            },
            "required": ["report_type", "recipient_email"],
        },
        category="write",
        policy_action="reports.email",
        fn=_email_report,
    ),
    "send_report": ChatTool(
        name="send_report",
        description=(
            "שליחת דוח כקובץ PDF לשיחה הנוכחית בוואטסאפ או בטלגרם — לבקשות כמו "
            "'שלח לי את דוח התזרים' / 'תשלח לי את מצב המזומנים'. זה הכלי לבקשת "
            "'שלח לי' בצ'אט, לא email_report. הקובץ נשלח רק לשולח עצמו, באותה "
            "שיחה; אין דרך (ואסור לנסות) לשלוח לנמען אחר. הדוח: יתרות ומסגרות "
            "אשראי לפי ישות עם תאריך נכון-ל, חשבונות, חובות והלוואות, אירועים "
            "צפויים (צ'קים דחויים, סיום הלוואות, תום מסגרות) ותזרים חודשי. באתר "
            "הכלי מחזיר שאין שליחת קבצים — אמור זאת למשתמש. אם יש כמה דשבורדים "
            "הכלי מחזיר את הרשימה — שאל איזה, וקרא שוב עם dashboard_id. קרא לכלי "
            "פעם אחת לבקשה."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "report_type": {
                    "type": "string",
                    "enum": sorted(_REPORT_TYPES),
                    "description": "cash_position — מצב מזומנים, חובות ותזרים (ברירת מחדל)",
                },
                "dashboard_id": {
                    "type": "integer",
                    "description": "רק אם הכלי ביקש לבחור דשבורד מתוך רשימה",
                },
            },
            "required": [],
        },
        category="read",
        needs_user=True,
        needs_channel=True,
        fn=_send_report,
    ),
    "propose_vat_filing_approval": ChatTool(
        name="propose_vat_filing_approval",
        description=(
            "רישום אישור בעלים למספרי דיווח מע\"מ לתקופה, אחרי אימות משולש "
            "חובה (verify_filing). אם האימות נכשל (fail) — הבקשה נחסמת ולא "
            "נוצרת. פעולת כתיבה בלתי-הפיכה — דורשת אישור מפורש של המשתמש. "
            "חשוב: לרצף אין מנגנון שידור לרשות המסים. פעולה זו רק מתעדת את "
            "אישור הבעלים למספרים; השידור בפועל לרשות נעשה ידנית בממשק "
            "SUMIT, לא על ידי רצף."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "year": {"type": "integer"},
                "month": {"type": "integer"},
                "months": {"type": "integer", "description": "אורך התקופה בחודשים", "default": 1},
                "basis": {"type": "string", "enum": ["document", "captured"], "default": "document"},
            },
            "required": ["year", "month"],
        },
        category="write",
        policy_action="filing.prepare",
        fn=_propose_vat_filing_approval,
        needs_user=True,
    ),
    "list_pending_approvals": ChatTool(
        name="list_pending_approvals",
        description="רשימת בקשות אישור פעולה בלתי-הפיכה הממתינות לאישור הבעלים בארגון (סטטוס proposed).",
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_list_pending_approvals,
    ),
    "kb_lookup": ChatTool(
        name="kb_lookup",
        description=(
            "מרכז ידע חשבונאי/מיסויי: דיני הכרה בהוצאות (מס הכנסה), ניכוי מס "
            "תשומות (מע\"מ), גשר סיווגים, ונהלי SUMIT (פורטל, הכנסות/הוצאות, "
            "חיוב וגבייה, אינטגרציה). חפשו כאן לפני שעונים על שאלת דין/נוהל — "
            "אל תנחשו כלל מס או צעד ב-SUMIT. honest-null (available=False + "
            "סיבה) אם ה-KB אינו ארוז בסביבה הנוכחית — לא רשימה ריקה שקטה."
        ),
        input_schema={
            "type": "object",
            "properties": {"query": {"type": "string", "description": "מונח/שאלה לחיפוש במרכז הידע"}},
            "required": ["query"],
        },
        category="read",
        fn=_kb_lookup,
    ),
    "list_office_clients": ChatTool(
        name="list_office_clients",
        description=(
            "רשימת כל תיקי הלקוחות של המשרד — סטטוס סנכרון וחיבור SUMIT לכל תיק. "
            "כלי משרד — זמין רק במצב מנהל משרד (SUPER_ADMIN)."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_list_office_clients,
        office=True,
    ),
    "get_office_rollup": ChatTool(
        name="get_office_rollup",
        description=(
            "רולאפ פיננסי רוחבי על כל תיקי הלקוחות של המשרד — סה\"כ מע\"מ, פעולות "
            "נדרשות והתאמות, לפי לקוח וסה\"כ. כלי משרד — זמין רק במצב מנהל משרד."
        ),
        input_schema={"type": "object", "properties": {}},
        category="read",
        fn=_get_office_rollup,
        office=True,
    ),
    "get_client_overview": ChatTool(
        name="get_client_overview",
        description=(
            "סקירת מצב של תיק לקוח ספציפי (כל ארגון במערכת) — סטטוס מנוע ההנה\"ח "
            "ומספרים מרכזיים (מע\"מ, התאמות נדרשות). כלי משרד — זמין רק במצב מנהל משרד."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "client_org_id": {"type": "integer", "description": "מזהה הארגון (Organization ID) של תיק הלקוח"},
            },
            "required": ["client_org_id"],
        },
        category="read",
        fn=_get_client_overview,
        office=True,
    ),
    "run_client_sync": ChatTool(
        name="run_client_sync",
        description=(
            "הרצת סנכרון על-פי דרישה לתיק לקוח ספציפי של המשרד. פעולת כתיבה אמיתית "
            "(מושכת נתונים חדשים) — דורשת אישור מפורש. כלי משרד — זמין רק במצב מנהל משרד."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "client_id": {"type": "integer", "description": "מזהה תיק הלקוח ברשימת המשרד (roster id)"},
                "entity_types": {"type": "string", "description": "רשימת סוגי ישויות מופרדת בפסיקים, ריק=הכול"},
            },
            "required": ["client_id"],
        },
        category="write",
        fn=_run_client_sync,
        office=True,
    ),
    "register_office_client": ChatTool(
        name="register_office_client",
        description=(
            "רישום תיק לקוח חדש למשרד (ארגון-שוכר נפרד משלו עם אימות SUMIT משלו). "
            "פעולת כתיבה — דורשת אישור מפורש. אם אין מפתח SUMIT (לא של המשרד ולא "
            "ספציפי) הפעולה נכשלת בכנות — לעולם לא 'מצליחה' בלי חיבור אמיתי. "
            "כלי משרד — זמין רק במצב מנהל משרד."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "company_id": {"type": "string", "description": "מזהה חברה ב-SUMIT (תיק)"},
                "api_key": {"type": "string", "description": "מפתח SUMIT ספציפי ללקוח זה; אופציונלי אם למשרד יש מפתח ברירת מחדל"},
                "business_type": {"type": "string"},
                "tax_id": {"type": "string"},
            },
            "required": ["name", "company_id"],
        },
        category="write",
        fn=_register_office_client,
        office=True,
    ),
    "memory": ChatTool(
        name="memory",
        description=(
            "זיכרון לומד: הוספה/עדכון/מחיקה של עובדה אחת. scope='org' לעובדה "
            "על העסק (גלויה לכל הארגון), scope='user' לזיכרון אישי (גלוי רק "
            "למשתמש הנוכחי). ראו הנחיית הזיכרון המלאה בהוראות המערכת. "
            "פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["add", "update", "forget"]},
                "content": {"type": "string", "description": "עובדה הצהרתית אחת (נדרש ל-add/update)"},
                "scope": {"type": "string", "enum": ["org", "user"], "default": "org"},
                "match": {"type": "string", "description": "תת-מחרוזת לזיהוי הזיכרון הקיים (נדרש ל-update/forget)"},
                "category": {
                    "type": "string",
                    "enum": ["preference", "business_fact", "correction", "convention"],
                    "default": "business_fact",
                },
            },
            "required": ["action"],
        },
        category="write",
        policy_action="moshko.memory.write",
        fn=_memory,
        needs_user=True,
    ),
    "create_task": ChatTool(
        name="create_task",
        description=(
            "יצירת משימת מעקב חדשה בטבלת המשימות של הארגון. תאריך היעד יכול "
            "להיות ISO או ניסוח ישראלי מפורש כמו 'מחר' או 'ב-15'. אם המשימה "
            "נובעת מהתראה קיימת, יש להעביר alert_id כדי לשמר את הקישור. "
            "פעולת כתיבה — דורשת אישור מפורש לפני יצירה."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "כותרת קצרה ומעשית"},
                "description": {"type": "string"},
                "due_date": {
                    "type": "string",
                    "description": "היום, מחר, ב-15, YYYY-MM-DD או DD/MM/YYYY",
                },
                "entity_type": {"type": "string"},
                "entity_id": {"type": "integer"},
                "alert_id": {"type": "integer"},
            },
            "required": ["title"],
        },
        category="write",
        policy_action="tasks.write",
        fn=_create_task,
    ),
    "list_tasks": ChatTool(
        name="list_tasks",
        description=(
            "רשימת משימות הארגון מתוך טבלת Task הקיימת, עם סינון לפי סטטוס "
            "וטווח תאריך יעד. קריאה בלבד ומבודדת לארגון הנוכחי."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["open", "in_progress", "done"]},
                "due_from": {"type": "string", "description": "תחילת טווח תאריך יעד"},
                "due_to": {"type": "string", "description": "סוף טווח תאריך יעד"},
                "limit": {"type": "integer", "default": 100},
            },
        },
        category="read",
        fn=_list_tasks,
    ),
    "update_task": ChatTool(
        name="update_task",
        description=(
            "עדכון סטטוס או תאריך יעד של משימה קיימת בארגון. אפשר להסיר תאריך "
            "יעד עם clear_due_date=true. פעולת כתיבה — דורשת אישור מפורש."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "task_id": {"type": "integer"},
                "status": {"type": "string", "enum": ["open", "in_progress", "done"]},
                "due_date": {"type": "string"},
                "clear_due_date": {"type": "boolean", "default": False},
            },
            "required": ["task_id"],
        },
        category="write",
        policy_action="tasks.write",
        fn=_update_task,
    ),
    "search_history": ChatTool(
        name="search_history",
        description=(
            "חיפוש טקסט חופשי בהיסטוריית השיחות הישנות שלך עם מושקו (מעבר "
            "ל-30 ההודעות האחרונות שתמיד נטענות) — עד 20 תוצאות אחרונות "
            "תואמות, עם תאריך ותפקיד. משלים את תקרת ההיסטוריה: השתמש בו "
            "לפני שאתה אומר שאין לך מידע על שיחה קודמת."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "מונח חיפוש חופשי"},
            },
            "required": ["query"],
        },
        category="read",
        fn=_search_history,
        needs_user=True,
    ),
}


# Explicit target classification, reviewed against each wrapper above. Most
# tools query or mutate Rezef's normalized DB. Only wrappers that actually
# cross a provider boundary are classified as provider calls; bank queries
# over already-normalized BankTransaction rows remain rezef_db. Knowledge and
# SMTP helpers are local because the reporting taxonomy intentionally has only
# sumit/open_finance/rezef_db/local.
_SUMIT_TOOLS = {
    "issue_document", "create_payment_link", "file_expense",
    # W3 גל 1 (20/08/2026)
    "list_recurring", "create_recurring", "cancel_recurring",
    "update_recurring", "cancel_document", "get_customer_debt_report",
    "send_collection_sms",
    # W3 גל 2 (20/08/2026) — כיסוי SUMIT מלא (ר' sumit_tool_manifest)
    "get_billing_status", "get_transaction_status",
    "get_customer_debt", "get_next_document_number", "set_next_document_number",
    "list_sumit_documents", "move_document_to_books", "create_document_from_existing",
    "list_crm_entities", "get_crm_entity", "count_crm_entity_usage",
    "get_crm_entity_html", "get_crm_folder", "list_crm_folders", "list_crm_views",
    "create_crm_entity", "update_crm_entity", "archive_crm_entity", "delete_crm_entity",
    "get_payment_methods", "set_payment_method", "remove_payment_method",
    "charge_customer", "begin_payment_redirect", "get_reference_numbers",
    "send_multiple_sms", "send_fax", "create_ticket",
    "list_mailing_lists", "add_to_mailing_list", "list_sms_senders",
    "list_stock", "subscribe_trigger", "unsubscribe_trigger",
    "verify_bank_account",
}
_OPEN_FINANCE_TOOLS = {"create_bank_payment_request", "connect_bank_account", "execute_payable_request"}
# send_report delivers over the chat channel itself (WhatsApp/Telegram), like
# email_report over SMTP: neither SUMIT nor Open Finance, so local.
_LOCAL_TOOLS = {"rezef_help", "kb_lookup", "email_report", "send_report"}
_REZEF_DB_TOOLS = set(TOOLS) - _SUMIT_TOOLS - _OPEN_FINANCE_TOOLS - _LOCAL_TOOLS


def tool_target_system(
    tool_name: str,
    *,
    arguments: dict[str, Any] | None = None,
    result: dict[str, Any] | None = None,
) -> str:
    """Return the implementation-backed system actually targeted by a call.

    Two wrappers are data-dependent: issue_document can explicitly create a
    local draft (send_to_sumit=false), and run_client_sync reports the source
    selected by the existing connector resolver.
    """
    if tool_name not in TOOLS:
        raise KeyError(f"Unknown Moshko tool: {tool_name}")
    if tool_name == "issue_document" and (arguments or {}).get("send_to_sumit") is False:
        return "rezef_db"
    if tool_name == "run_client_sync":
        source = (result or {}).get("source")
        if source in {"sumit", "open_finance"}:
            return source
        return "local"  # connector orchestration; exact source unavailable on failure
    if tool_name in _SUMIT_TOOLS:
        return "sumit"
    if tool_name in _OPEN_FINANCE_TOOLS:
        return "open_finance"
    if tool_name in _LOCAL_TOOLS:
        return "local"
    if tool_name in _REZEF_DB_TOOLS:
        return "rezef_db"
    # Tests and extensions may inject an ephemeral ChatTool after module
    # initialization. It has no reviewed provider boundary, so classify that
    # synthetic call as local. Every built-in tool is still covered by the
    # explicit sets above and by the mapping contract test.
    return "local"


# מיפוי-הארכיטקטורה (Fable, 25/08/2026) על בריף-הזהות של הבעלים: נקודת-
# החנק היחידה שכל תוצאת-כלי עוברת בה כבר קיימת (_execute_tool_observed
# ב-ai_chat_service.py) — infer_truth נקרא משם, לא מקום חדש. דגלי-
# האי-ודאות הנסרקים כבר קיימים בפועל בתוצאות (bank_reconciliation.py
# is_provisional, financial_reports_service.py warning_he,
# filing_verification.py checks, get_bank_reconciliation unmatched_txns)
# — אין המצאת-מבנה חדש, רק חיבור.
_UNCERTAINTY_SCAN_MAX_LIST_ITEMS = 20


def _scan_for_uncertainty(obj: Any, caveats: list[str]) -> bool:
    """סריקה רדודה-יחסית (dict/list מקוננים, לא רקורסיה בלתי-מוגבלת על
    ערכים סקלריים) אחרי דגלי-אי-ודאות שכבר קיימים במבני-תוצאה אמיתיים.
    מחזיר True אם נמצא דגל כלשהו; ה-caveats מצטברים (לא ממוינים)."""
    found = False
    if isinstance(obj, dict):
        if obj.get("is_provisional") is True:
            found = True
            caveats.append("נתון עדיין provisional (לא סופי מהספק)")
        warning = obj.get("warning_he")
        if warning:
            found = True
            caveats.append(str(warning))
        checks = obj.get("checks")
        if isinstance(checks, list):
            for c in checks:
                if isinstance(c, dict) and c.get("status") in ("fail", "warn"):
                    found = True
                    caveats.append(
                        c.get("message") or f"בדיקה '{c.get('name', '')}' לא עברה במלואה"
                    )
        for key in ("unmatched_txns", "unmatched"):
            unmatched = obj.get(key)
            if isinstance(unmatched, list) and unmatched:
                found = True
                caveats.append(f"{len(unmatched)} פריטים לא הותאמו")
        for value in obj.values():
            if _scan_for_uncertainty(value, caveats):
                found = True
    elif isinstance(obj, list):
        for item in obj[:_UNCERTAINTY_SCAN_MAX_LIST_ITEMS]:
            if _scan_for_uncertainty(item, caveats):
                found = True
    return found


def infer_truth(tool: "ChatTool", result: Any) -> dict[str, Any]:
    """מסווג תוצאת-כלי אחת ל-Truth Model: 'verified'/'calculated'/
    'forecast' (סטטי, מ-tool.truth_class) — או 'unverified_needs_review'
    אם התוצאה עצמה מכילה דגל-אי-ודאות. **לעולם לא משדרג**: forecast
    נשאר forecast גם בלי דגלים (תחזית אינה הופכת עובדה-מאומתת)."""
    if not isinstance(result, dict):
        return {"class": "calculated", "caveats": []}

    caveats: list[str] = []
    downgraded = _scan_for_uncertainty(result, caveats)
    final_class = "unverified_needs_review" if downgraded else tool.truth_class
    return {"class": final_class, "caveats": caveats[:5]}


def anthropic_tool_schemas(*, include_office: bool = False) -> list[dict[str, Any]]:
    """Tool schemas in the shape the Anthropic Messages API expects.

    Fails closed: office tools are excluded unless include_office=True is
    passed explicitly. ai_chat_service passes True only when the requesting
    user's role is SUPER_ADMIN (see ai_chat_service.py) — a regular user's
    tool schema never even mentions these tools exist.
    """
    return [
        {"name": t.name, "description": t.description, "input_schema": t.input_schema}
        for t in TOOLS.values()
        if include_office or not t.office
    ]
