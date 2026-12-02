"""Create and authorize client dashboards. No provider calls."""
from __future__ import annotations

import hashlib
import json
import re
import secrets
from datetime import datetime, timedelta, timezone

from ...models import (
    AuditLog, ClientDashboard, DashboardEntity, DashboardMember, DashboardPlan,
    DashboardPlanRevision, DashboardShareLink, Organization, User,
    UserRole,
)
from ..membership_service import active_organization_ids, grant, role_in
from ..office_access import office_manages
from ..secret_compare import constant_time_equal

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,47}$")
PLAN_LIMIT_BYTES = 1_048_576
READ_ROLES = {"owner", "accountant", "client_editor", "client_viewer"}
PLAN_ROLES = {"owner", "accountant", "client_editor"}


class DashboardError(Exception):
    def __init__(self, status: int, code: str, message_he: str):
        self.status = status
        self.code = code
        self.message_he = message_he
        super().__init__(message_he)


def not_found() -> DashboardError:
    return DashboardError(404, "not_found", "הדשבורד לא נמצא")


def create_dashboard(db, user: User, *, organization_id: int, slug: str, title: str,
                     template: str = "generic", access_mode: str = "link",
                     office_organization_id: int | None = None) -> ClientDashboard:
    if not SLUG_RE.fullmatch(slug or ""):
        raise DashboardError(422, "invalid_slug", "הכתובת חייבת להיות באנגלית, 3 עד 48 תווים")
    if template not in {"generic", "restaurant", "services"}:
        raise DashboardError(422, "invalid_template", "תבנית הדשבורד אינה מוכרת")
    if access_mode not in {"members", "link", "public"}:
        raise DashboardError(422, "invalid_access", "מצב הגישה אינו מוכר")
    org = db.get(Organization, organization_id)
    if org is None or not org.is_active or not _can_access_org(
        db, user, organization_id, office_organization_id,
    ):
        raise not_found()
    if db.query(ClientDashboard).filter_by(slug=slug).first():
        raise DashboardError(409, "slug_taken", "הכתובת כבר בשימוש")
    row = ClientDashboard(
        slug=slug, title=title.strip(), primary_organization_id=organization_id,
        office_organization_id=office_organization_id, template=template,
        access_mode=access_mode, status="draft", created_by=user.id,
    )
    db.add(row)
    db.flush()
    db.add(DashboardEntity(
        dashboard_id=row.id, organization_id=organization_id,
        label=org.name, role="primary",
    ))
    db.add(DashboardMember(
        dashboard_id=row.id, user_id=user.id, role="owner", status="active",
    ))
    db.add(AuditLog(
        user_id=user.id, organization_id=organization_id, action="CREATE_DASHBOARD",
        entity_type="ClientDashboard", entity_id=row.id,
        details={"slug": slug, "provider_calls": 0},
    ))
    db.commit()
    db.refresh(row)
    return row


def list_dashboards(db, user: User) -> list[dict]:
    rows = db.query(ClientDashboard).order_by(ClientDashboard.id).all()
    visible = [row for row in rows if role_for(db, user, row) is not None]
    return [_summary(row) for row in visible]


def get_dashboard(db, user: User, dashboard_id: int, *, allowed: set[str]) -> ClientDashboard:
    row = db.get(ClientDashboard, dashboard_id)
    if row is None or role_for(db, user, row) not in allowed:
        raise not_found()
    return row


def update_dashboard(db, user: User, dashboard_id: int, changes: dict) -> ClientDashboard:
    row = get_dashboard(db, user, dashboard_id, allowed={"owner"})
    if "title" in changes and changes["title"]:
        row.title = str(changes["title"]).strip()[:255]
    if "access_mode" in changes:
        if changes["access_mode"] not in {"members", "link", "public"}:
            raise DashboardError(422, "invalid_access", "מצב הגישה אינו מוכר")
        row.access_mode = changes["access_mode"]
    if "status" in changes:
        if changes["status"] not in {"draft", "active", "paused", "archived"}:
            raise DashboardError(422, "invalid_status", "סטטוס הדשבורד אינו מוכר")
        row.status = changes["status"]
    row.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(row)
    return row


def role_for(db, user: User | None, row: ClientDashboard) -> str | None:
    if user is None or row is None:
        return None
    if _can_access_org(db, user, row.primary_organization_id, row.office_organization_id) and all(
        _can_access_org(db, user, org_id, None if org_id == row.office_organization_id else row.office_organization_id)
        for org_id in _related_org_ids(db, row)
    ):
        return "owner"
    member = (
        db.query(DashboardMember)
        .filter_by(dashboard_id=row.id, user_id=user.id, status="active")
        .first()
    )
    if member is not None and not (member.expires_at and member.expires_at < datetime.utcnow()):
        if member.role in READ_ROLES:
            return member.role
    return _membership_role_for_dashboard(db, user, row)


def _related_org_ids(db, row: ClientDashboard) -> list[int]:
    """Entity organizations other than the primary. Admin of the primary alone does
    not own a dashboard that also reads another entity's books."""
    org_ids = []
    for entity in db.query(DashboardEntity).filter_by(dashboard_id=row.id):
        if entity.organization_id != row.primary_organization_id and entity.organization_id not in org_ids:
            org_ids.append(entity.organization_id)
    return org_ids


def _membership_role_for_dashboard(db, user: User, row: ClientDashboard) -> str | None:
    """Active membership on the dashboard's organization can read it.

    Edit stays with admin and accountant. A viewer is ``client_viewer``.
    """
    org_ids = [row.primary_organization_id]
    for entity in db.query(DashboardEntity).filter_by(dashboard_id=row.id):
        if entity.organization_id not in org_ids:
            org_ids.append(entity.organization_id)
    roles = [role_in(db, user.id, org_id) for org_id in org_ids]
    # A dashboard reads every one of its entities, so a membership in only some of
    # them does not open it: the other entities' books are not that user's to see.
    if any(role is None for role in roles):
        return None
    if all(role in (UserRole.ADMIN, UserRole.SUPER_ADMIN) for role in roles):
        return "owner"
    if all(role in (UserRole.ADMIN, UserRole.SUPER_ADMIN, UserRole.ACCOUNTANT) for role in roles):
        return "accountant"
    return "client_viewer"


def create_share_link(db, user: User, dashboard_id: int, *, label: str | None = None,
                      expires_at: datetime | None = None) -> dict:
    row = get_dashboard(db, user, dashboard_id, allowed={"owner"})
    token = secrets.token_urlsafe(32)
    link = DashboardShareLink(
        dashboard_id=row.id,
        token_sha256=hashlib.sha256(token.encode()).hexdigest(),
        label=label,
        created_by=user.id,
        expires_at=expires_at,
    )
    db.add(link)
    db.flush()
    db.add(AuditLog(
        user_id=user.id, organization_id=row.primary_organization_id,
        action="CREATE_DASHBOARD_SHARE_LINK", entity_type="DashboardShareLink",
        entity_id=link.id, details={"provider_calls": 0},
    ))
    db.commit()
    return {"id": link.id, "token": token, "label": link.label}


def list_share_links(db, user: User, dashboard_id: int) -> list[dict]:
    row = get_dashboard(db, user, dashboard_id, allowed={"owner"})
    links = db.query(DashboardShareLink).filter_by(dashboard_id=row.id).order_by(DashboardShareLink.id).all()
    return [{
        "id": link.id, "label": link.label, "revoked_at": _iso(link.revoked_at),
        "expires_at": _iso(link.expires_at), "use_count": link.use_count,
    } for link in links]


def revoke_share_link(db, user: User, dashboard_id: int, link_id: int) -> None:
    row = get_dashboard(db, user, dashboard_id, allowed={"owner"})
    link = db.get(DashboardShareLink, link_id)
    if link is None or link.dashboard_id != row.id:
        raise not_found()
    link.revoked_at = datetime.utcnow()
    db.add(AuditLog(
        user_id=user.id, organization_id=row.primary_organization_id,
        action="REVOKE_DASHBOARD_SHARE_LINK", entity_type="DashboardShareLink",
        entity_id=link.id, details={"provider_calls": 0},
    ))
    db.commit()


def resolve_share_token(db, slug: str, token: str) -> tuple[ClientDashboard, DashboardShareLink]:
    row = _public_dashboard(db, slug)
    digest = hashlib.sha256(str(token or "").encode()).hexdigest()
    link = (
        db.query(DashboardShareLink)
        .filter_by(dashboard_id=row.id, token_sha256=digest)
        .first()
    )
    # Compare even when the row is missing so the branch is not a pure lookup miss.
    if not constant_time_equal(digest, link.token_sha256 if link else digest + "x"):
        raise not_found()
    if link is None or link.revoked_at is not None:
        raise not_found()
    if link.expires_at and link.expires_at < datetime.utcnow():
        raise not_found()
    return row, link


def mark_link_used(db, link: DashboardShareLink) -> None:
    link.use_count = (link.use_count or 0) + 1
    link.last_used_at = datetime.utcnow()
    db.commit()


def public_dashboard(db, slug: str) -> ClientDashboard:
    return _public_dashboard(db, slug)


MAX_DECISIONS = 1000
MAX_RULES = 200
MAX_PLAN_AMOUNT = 1e9
_RULE_FIELDS = {"description", "counterparty", "any"}
_RULE_DIRECTIONS = {"in", "out", "both"}


def _validate_cashflow_settings(value) -> None:
    from .cashflow_truth import CashflowSettingsError, validate_settings
    try:
        validate_settings(value)
    except CashflowSettingsError as exc:
        raise _invalid_plan(exc.message_he)


def _validate_shared_allocation(value) -> None:
    from .books_pnl import validate_shared_cost_allocation
    try:
        validate_shared_cost_allocation(value)
    except ValueError as exc:
        raise _invalid_plan(str(exc))


def _invalid_plan(message_he: str) -> DashboardError:
    return DashboardError(422, "invalid_plan", message_he)


def validate_filing_payload(payload: dict) -> None:
    """Check the filing parts of a plan: statusDecisions, statusRules, booksClosedMonths.

    Same limits as the Eliav tool's validatePlanData. Other keys are kept as sent.
    """
    from .filing import DECISION_CATEGORIES

    decisions = payload.get("statusDecisions")
    if decisions is not None:
        if not isinstance(decisions, dict):
            raise _invalid_plan("החלטות הסיווג חייבות להיות אובייקט")
        if len(decisions) > MAX_DECISIONS:
            raise _invalid_plan(f"אפשר לשמור עד {MAX_DECISIONS} החלטות סיווג")
        for key, item in decisions.items():
            if not str(key).isdigit() or not isinstance(item, dict):
                raise _invalid_plan("החלטת סיווג לא תקינה")
            if item.get("category") not in DECISION_CATEGORIES:
                raise _invalid_plan("קטגוריית ההחלטה אינה מוכרת")
            amount = item.get("amount")
            if isinstance(amount, bool) or not isinstance(amount, (int, float)) or abs(amount) > MAX_PLAN_AMOUNT:
                raise _invalid_plan("סכום ההחלטה לא תקין")
            if not isinstance(item.get("organizationId"), int) or not isinstance(item.get("date"), str):
                raise _invalid_plan("להחלטה חסרים ארגון או תאריך")
    rules = payload.get("statusRules")
    if rules is not None:
        if not isinstance(rules, list):
            raise _invalid_plan("כללי התיוק חייבים להיות רשימה")
        if len(rules) > MAX_RULES:
            raise _invalid_plan(f"אפשר לשמור עד {MAX_RULES} כללי תיוק")
        for rule in rules:
            if not isinstance(rule, dict):
                raise _invalid_plan("כלל תיוק לא תקין")
            contains = rule.get("contains")
            if not isinstance(contains, str) or not contains.strip() or len(contains) > 120:
                raise _invalid_plan("לכלל תיוק חסר טקסט לחיפוש")
            if rule.get("category") not in DECISION_CATEGORIES:
                raise _invalid_plan("קטגוריית הכלל אינה מוכרת")
            if rule.get("field", "description") not in _RULE_FIELDS:
                raise _invalid_plan("שדה הכלל אינו מוכר")
            if rule.get("direction", "both") not in _RULE_DIRECTIONS:
                raise _invalid_plan("כיוון הכלל אינו מוכר")
    _validate_parameters(payload.get("statusParameters"))
    _validate_evidence(payload.get("liquidityEvidence"))
    _validate_builtin_pin(payload.get("filingRulesBuiltin"))
    _validate_journal_map(payload.get("journalAccountMap"))
    _validate_intercompany(payload.get("intercompany"))
    _validate_z_reports(payload.get("zReports"))
    _validate_shared_allocation(payload.get("sharedCostAllocation"))
    _validate_cashflow_settings(payload.get("cashflowSettings"))
    closed = payload.get("booksClosedMonths")
    if closed is not None:
        if not isinstance(closed, list) or not all(
            isinstance(m, str) and re.fullmatch(r"20\d{2}-(0[1-9]|1[0-2])", m) for m in closed
        ):
            raise _invalid_plan("רשימת החודשים הסגורים לא תקינה")


_DATE_RE = re.compile(r"^20\d{2}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")
_PARAMETER_KEYS = {
    "scenario", "horizonMonths", "revenueGrowthPct", "costGrowthPct", "vatRate",
    # older import names, kept as sent
    "horizon", "growth", "vat",
}
EVIDENCE_LIMIT = 200
_EVIDENCE_KINDS = {"facilities", "loans", "checks", "events", "openingBalances"}
_FACILITY_KINDS = {"cheque_discounting", "check_discounting", "credit_line", "overdraft"}
_LOAN_KINDS = {"bridge", "cheque_discounting", "check_discounting", "term"}
# Only the dashboard owner (an admin of the organization) may enter an opening balance.
OPENING_BALANCE_ROLES = {"owner"}
# Facilities, loans, checks and events too: the liquidity form is the owner's (G-11).
EVIDENCE_ROLES = {"owner"}


def _number(value, *, low: float, high: float) -> bool:
    return (not isinstance(value, bool) and isinstance(value, (int, float))
            and low <= value <= high)


def _validate_parameters(parameters) -> None:
    """The tool's budget parameters: scenario, horizon 1–12, growth %, VAT 0–0.3."""
    if parameters is None:
        return
    if not isinstance(parameters, dict) or set(parameters) - _PARAMETER_KEYS:
        raise _invalid_plan("פרמטרי התקציב לא תקינים")
    scenario = parameters.get("scenario")
    if scenario is not None and (not isinstance(scenario, str) or not scenario.strip() or len(scenario) > 80):
        raise _invalid_plan("שם התרחיש לא תקין")
    if "horizonMonths" in parameters and not (
        _number(parameters["horizonMonths"], low=1, high=12) and float(parameters["horizonMonths"]).is_integer()
    ):
        raise _invalid_plan("אופק התחזית חייב להיות 1 עד 12 חודשים")
    for key in ("revenueGrowthPct", "costGrowthPct"):
        if key in parameters and not _number(parameters[key], low=-50, high=50):
            raise _invalid_plan("אחוז הצמיחה החודשי חייב להיות בין ‎-50 ל-50")
    if "vatRate" in parameters and not _number(parameters["vatRate"], low=0, high=0.3):
        raise _invalid_plan("שיעור המע״מ חייב להיות בין 0 ל-0.3")


def _optional_amount(value, *, allow_negative: bool = False) -> bool:
    if value is None:
        return True
    return _number(value, low=-MAX_PLAN_AMOUNT if allow_negative else 0, high=MAX_PLAN_AMOUNT)


def _optional_date(value) -> bool:
    return value is None or (isinstance(value, str) and bool(_DATE_RE.fullmatch(value)))


def _short_text(value, *, required: bool = False, limit: int = 120) -> bool:
    if value is None:
        return not required
    return isinstance(value, str) and (bool(value.strip()) or not required) and len(value) <= limit


def _validate_evidence(evidence) -> None:
    """Dated liquidity evidence the bank feed does not carry (the tool's
    liquidity-evidence.json): credit facilities, loans, post-dated checks, events,
    and opening balances (the tool's ``openingBalance``: a closing balance of one
    day with its source, for an imported account without a balance column).
    An unknown amount is ``null``, never 0."""
    if evidence is None:
        return
    if not isinstance(evidence, dict) or set(evidence) - (_EVIDENCE_KINDS | {"observedAt", "source"}):
        raise _invalid_plan("ראיות הנזילות לא תקינות")
    if not _short_text(evidence.get("source"), limit=300) or not _short_text(evidence.get("observedAt"), limit=40):
        raise _invalid_plan("ראיות הנזילות לא תקינות")
    for kind in _EVIDENCE_KINDS:
        items = evidence.get(kind)
        if items is None:
            continue
        if not isinstance(items, list) or len(items) > EVIDENCE_LIMIT:
            raise _invalid_plan(f"אפשר לשמור עד {EVIDENCE_LIMIT} פריטים בכל סוג ראיה")
        for item in items:
            if not isinstance(item, dict):
                raise _invalid_plan("פריט ראיה לא תקין")
            org = item.get("organizationId")
            if org is not None and (isinstance(org, bool) or not isinstance(org, int)):
                raise _invalid_plan("לפריט ראיה ארגון לא תקין")
            ok = _short_text(item.get("note"), limit=300) and _short_text(item.get("source"), limit=300)
            if kind == "facilities":
                facility_kind = item.get("kind")
                ok = ok and _short_text(item.get("label"), required=True) and _optional_amount(item.get("limit")) \
                    and _optional_date(item.get("validFrom")) and _optional_date(item.get("validTo")) \
                    and _optional_date(item.get("asOf")) \
                    and (facility_kind is None or facility_kind in _FACILITY_KINDS)
            elif kind == "loans":
                loan_kind = item.get("kind")
                approximate = item.get("approximate")
                ok = ok and _short_text(item.get("label"), required=True) and _optional_amount(item.get("balance")) \
                    and _optional_date(item.get("asOf")) and _optional_date(item.get("maturity")) \
                    and _optional_amount(item.get("paymentAmount")) and _optional_date(item.get("paymentDate")) \
                    and (loan_kind is None or loan_kind in _LOAN_KINDS) \
                    and (approximate is None or isinstance(approximate, bool))
            elif kind == "openingBalances":
                account = item.get("accountId")
                ok = ok and isinstance(org, int) and not isinstance(org, bool) \
                    and (account is None or (isinstance(account, int) and not isinstance(account, bool))) \
                    and item.get("date") is not None and _optional_date(item.get("date")) \
                    and _number(item.get("amount"), low=-MAX_PLAN_AMOUNT, high=MAX_PLAN_AMOUNT) \
                    and _short_text(item.get("source"), required=True, limit=300) \
                    and (item.get("override") is None or isinstance(item.get("override"), bool))
            elif kind == "checks":
                discounted = item.get("discounted")
                ok = ok and _short_text(item.get("check"), required=True, limit=40) \
                    and _optional_date(item.get("date")) and item.get("date") is not None \
                    and _number(item.get("amount"), low=0.01, high=MAX_PLAN_AMOUNT) \
                    and _short_text(item.get("payee")) \
                    and (discounted is None or isinstance(discounted, bool))
            else:
                ok = ok and _short_text(item.get("label"), required=True) and item.get("date") is not None \
                    and _optional_date(item.get("date")) and _optional_amount(item.get("amount"), allow_negative=True) \
                    and _short_text(item.get("kind"), limit=40)
            if not ok:
                raise _invalid_plan("פריט ראיה לא תקין")


def _evidence(payload):
    """``liquidityEvidence`` as stored; an absent key and an empty object are the same."""
    evidence = payload.get("liquidityEvidence") if isinstance(payload, dict) else None
    return evidence or None


def _opening_balances(payload) -> list:
    evidence = payload.get("liquidityEvidence") if isinstance(payload, dict) else None
    items = evidence.get("openingBalances") if isinstance(evidence, dict) else None
    return items if isinstance(items, list) else []


def _validate_intercompany(value) -> None:
    """``plan.intercompany``: the netting window (0–10 days) and the counterparty accounts."""
    if value is None:
        return
    from .multi_entity import IC_MAX_WINDOW_DAYS
    ok = isinstance(value, dict) and not set(value) - {"windowDays", "accountIds", "note"}
    window = value.get("windowDays") if ok else None
    if ok and window is not None:
        ok = not isinstance(window, bool) and isinstance(window, int) and 0 <= window <= IC_MAX_WINDOW_DAYS
    accounts = value.get("accountIds") if ok else None
    if ok and accounts is not None:
        ok = isinstance(accounts, list) and len(accounts) <= 50 and all(
            isinstance(item, int) and not isinstance(item, bool) for item in accounts)
    if ok:
        ok = _short_text(value.get("note"), limit=300)
    if not ok:
        raise _invalid_plan("הגדרות הקיזוז הבין-חברתי לא תקינות")


def _validate_z_reports(value) -> None:
    from .z_reports import ZReportError, validate_z_reports
    try:
        validate_z_reports(value)
    except ZReportError:
        raise _invalid_plan("דוחות ה-Z לא תקינים: ארגון, חודש YYYY-MM, הכנסה ללא מע״מ ומקור לכל חודש")


def _validate_journal_map(value) -> None:
    from .source_journal import JournalMapError, validate_account_map
    try:
        validate_account_map(value)
    except JournalMapError:
        raise _invalid_plan("מיפוי כרטיסי היומן לא תקין")


def _validate_builtin_pin(pin) -> None:
    if pin is None:
        return
    from .filing import CATEGORIES
    if not isinstance(pin, dict) or not re.fullmatch(r"[0-9a-f]{64}", str(pin.get("sha256") or "")):
        raise _invalid_plan("קיבוע הכללים המובנים לא תקין")
    rules = pin.get("rules")
    if not isinstance(rules, list) or len(rules) > 50 or any(
        not isinstance(rule, dict) or rule.get("category") not in CATEGORIES for rule in rules
    ):
        raise _invalid_plan("קיבוע הכללים המובנים לא תקין")


def save_plan(db, user: User, dashboard_id: int, payload: dict, if_match: str | None) -> dict:
    if if_match is None:
        raise DashboardError(412, "if_match_required", "חסרה כותרת If-Match")
    if not isinstance(payload, dict):
        raise DashboardError(415, "invalid_plan", "התוכנית חייבת להיות אובייקט JSON")
    _validate_managed_plan(payload)
    encoded = json.dumps(payload, ensure_ascii=False)
    if len(encoded.encode()) > PLAN_LIMIT_BYTES:
        raise DashboardError(413, "plan_too_large", "התוכנית גדולה ממגבלת המגה-בייט")
    validate_filing_payload(payload)
    row = get_dashboard(db, user, dashboard_id, allowed=PLAN_ROLES)
    current = db.get(DashboardPlan, row.id)
    stored = current.payload if current is not None else None
    if _opening_balances(payload) != _opening_balances(stored) \
            and role_for(db, user, row) not in OPENING_BALANCE_ROLES:
        raise DashboardError(403, "opening_balance_forbidden", "רק בעלי הדשבורד או מנהל יכולים להזין יתרת פתיחה")
    if _evidence(payload) != _evidence(stored) and role_for(db, user, row) not in EVIDENCE_ROLES:
        raise DashboardError(403, "liquidity_evidence_forbidden", "רק בעלי הדשבורד או מנהל יכולים לשנות ראיות נזילות")
    if (payload.get("zReports") or None) != ((stored or {}).get("zReports") or None) \
            and role_for(db, user, row) not in EVIDENCE_ROLES:
        raise DashboardError(403, "z_reports_forbidden", "רק בעלי הדשבורד או מנהל יכולים להזין דוחות Z")
    if (payload.get("cashForecastItems") or None) != ((stored or {}).get("cashForecastItems") or None) \
            and role_for(db, user, row) not in EVIDENCE_ROLES:
        raise DashboardError(403, "cash_forecast_items_forbidden",
                             "רק בעלי הדשבורד או מנהל יכולים לשנות פריטי תזרים")
    expected = if_match.strip().strip('"')
    if current is None:
        if expected not in {"null", "*"}:
            raise DashboardError(409, "plan_conflict", "התוכנית השתנתה")
        version = secrets.token_hex(16)
        current = DashboardPlan(
            dashboard_id=row.id, version=version, schema_version=2,
            payload=payload, updated_at=datetime.utcnow(), updated_by=user.id,
        )
        db.add(current)
        db.add(DashboardPlanRevision(
            version=version, dashboard_id=row.id, previous_version=None,
            payload=payload, changed_at=datetime.utcnow(), changed_by=user.id,
        ))
    else:
        if not constant_time_equal(expected, current.version):
            raise DashboardError(409, "plan_conflict", "התוכנית השתנתה")
        version = secrets.token_hex(16)
        previous = current.version
        current.version = version
        current.payload = payload
        current.updated_at = datetime.utcnow()
        current.updated_by = user.id
        db.add(DashboardPlanRevision(
            version=version, dashboard_id=row.id, previous_version=previous,
            payload=payload, changed_at=datetime.utcnow(), changed_by=user.id,
        ))
    projected = _project_plan_budget(db, row.primary_organization_id, current.version, payload)
    db.add(AuditLog(
        user_id=user.id, organization_id=row.primary_organization_id,
        action="SAVE_DASHBOARD_PLAN", entity_type="DashboardPlan", entity_id=row.id,
        details={
            "version": current.version,
            "projected_budget_rows": projected,
            "provider_calls": 0,
        },
    ))
    db.commit()
    db.refresh(current)
    return {"version": current.version, "payload": current.payload, "updated_at": _iso(current.updated_at)}


def _validate_managed_plan(payload: dict) -> None:
    from .cash_forecast import validate_items
    from .plan_budget import PlanBudgetError, validate_budget_lines
    try:
        validate_budget_lines(payload)
    except PlanBudgetError as exc:
        raise DashboardError(422, "invalid_plan", exc.message_he)
    error = validate_items(payload)
    if error:
        raise DashboardError(422, "invalid_plan", error)


def _project_plan_budget(db, organization_id: int, version: str, payload: dict) -> int:
    from .plan_budget import PlanBudgetError, project_budget_lines, validate_budget_lines
    try:
        lines = validate_budget_lines(payload)
        if lines is None:
            return 0
        return project_budget_lines(db, organization_id, version, lines)
    except PlanBudgetError as exc:
        db.rollback()
        raise DashboardError(422, "invalid_plan", exc.message_he)


def dashboard_by_slug(db, user: User, slug: str) -> dict:
    row = db.query(ClientDashboard).filter_by(slug=slug).first()
    role = role_for(db, user, row) if row is not None else None
    if role not in READ_ROLES:
        raise not_found()
    return {
        "id": row.id, "slug": row.slug, "title": row.title, "status": row.status,
        "role": role, "can_edit": role in PLAN_ROLES, "provider_calls": 0,
    }


def read_filing(db, user: User, dashboard_id: int, *, page: int, page_size: int) -> dict:
    if page < 1 or page_size < 1 or page_size > 200:
        raise DashboardError(422, "invalid_page", "עמוד או גודל עמוד לא תקינים")
    row = get_dashboard(db, user, dashboard_id, allowed=READ_ROLES)
    from ...models import BankTransaction, Invoice
    from ..bank_status import card_account_ids, counts_in_cash_flow
    from .filing_report import build_filing_report
    from .plan_budget import budget_catalog
    from .multi_entity import assert_same_office
    current = db.get(DashboardPlan, row.id)
    payload = current.payload if current is not None and isinstance(current.payload, dict) else {}
    # Every entity of the dashboard: the tool files the chef and Food Group together.
    entities = (
        db.query(DashboardEntity).filter_by(dashboard_id=row.id).order_by(DashboardEntity.id).all()
    )
    if len(entities) > 1:
        assert_same_office(db, row, entities)
    labels = {entity.organization_id: entity.label for entity in entities}
    org_ids = sorted(labels) or [row.primary_organization_id]
    card_ids: set[int] = set()
    for org_id in org_ids:
        card_ids |= card_account_ids(db, org_id)
    bank_rows = (
        db.query(BankTransaction)
        .filter(
            BankTransaction.organization_id.in_(org_ids),
            BankTransaction.superseded_by_id.is_(None),
        )
        .order_by(BankTransaction.transaction_date.desc(), BankTransaction.id.desc())
        .all()
    )
    visible = [bank for bank in bank_rows if counts_in_cash_flow(bank, card_ids)]
    invoices = [
        {
            "organization_id": invoice.organization_id,
            "number": invoice.invoice_number,
            "date": invoice.issue_date.isoformat(),
            "total": float(invoice.total or 0),
        }
        for invoice in db.query(Invoice).filter(Invoice.organization_id.in_(org_ids)).all()
        if invoice.issue_date is not None
    ]
    report = build_filing_report(
        visible, payload, page=page, page_size=page_size, invoices=invoices,
    )
    for item in report["review"]["items"]:
        item["entity"] = labels.get(item["organization_id"])
    report["entities"] = [
        {"organization_id": org_id, "label": labels.get(org_id)} for org_id in org_ids
    ]
    role = role_for(db, user, row)
    report["role"] = role
    report["can_edit"] = role in PLAN_ROLES
    report["budget_categories"] = budget_catalog()
    report["provider_calls"] = 0
    return report


def read_plan(db, user: User, dashboard_id: int) -> dict:
    row = get_dashboard(db, user, dashboard_id, allowed=READ_ROLES)
    current = db.get(DashboardPlan, row.id)
    if current is None:
        return {"version": None, "payload": None, "updated_at": None}
    return {"version": current.version, "payload": current.payload, "updated_at": _iso(current.updated_at)}


def _public_dashboard(db, slug: str) -> ClientDashboard:
    row = db.query(ClientDashboard).filter_by(slug=slug).first()
    if row is None or row.status != "active":
        raise not_found()
    if row.access_mode == "members":
        raise not_found()
    return row


def _can_access_org(db, user: User, organization_id: int, office_organization_id: int | None) -> bool:
    """Active ADMIN membership, or platform SUPER_ADMIN.

    ``User.role`` and ``User.organization_id`` are not an authorization
    source. An office id is accepted only when that office manages the
    primary organization and the user is an active admin of the office.
    """
    if office_organization_id is not None and not _office_manages(
        db, office_organization_id, organization_id,
    ):
        return False
    if user.role == UserRole.SUPER_ADMIN:
        return True
    if role_in(db, user.id, organization_id) == UserRole.ADMIN:
        if office_organization_id is None:
            return True
        return role_in(db, user.id, office_organization_id) == UserRole.ADMIN
    if office_organization_id is None:
        return False
    return role_in(db, user.id, office_organization_id) == UserRole.ADMIN


def _office_manages(db, office_organization_id: int, organization_id: int) -> bool:
    return office_manages(db, office_organization_id, organization_id)


def _summary(row: ClientDashboard) -> dict:
    return {
        "id": row.id, "slug": row.slug, "title": row.title, "status": row.status,
        "access_mode": row.access_mode, "template": row.template,
        "primary_organization_id": row.primary_organization_id,
        "current_snapshot_id": row.current_snapshot_id,
    }


def _iso(value):
    return value.isoformat() if value else None


def failure_window_start(now: datetime | None = None) -> datetime:
    now = now or datetime.now(timezone.utc)
    minute = (now.minute // 15) * 15
    return now.replace(minute=minute, second=0, microsecond=0)


def link_cookie_lifetime() -> timedelta:
    return timedelta(days=30)


MAX_ENTITY_ACCOUNTS = 50


def _entity_out(db, entity: DashboardEntity) -> dict:
    from ...models import DashboardEntityAccount
    accounts = db.query(DashboardEntityAccount).filter_by(entity_id=entity.id).all()
    return {
        "id": entity.id, "organization_id": entity.organization_id, "label": entity.label,
        "role": entity.role,
        "accounts": [
            {"account_id": row.account_id, "display_label": row.display_label}
            for row in sorted(accounts, key=lambda row: row.account_id)
        ],
    }


def list_entities(db, user: User, dashboard_id: int) -> list[dict]:
    row = get_dashboard(db, user, dashboard_id, allowed={"owner"})
    entities = db.query(DashboardEntity).filter_by(dashboard_id=row.id).order_by(DashboardEntity.id).all()
    return [_entity_out(db, entity) for entity in entities]


def add_entity(db, user: User, dashboard_id: int, *, organization_id: int, label: str) -> dict:
    """Add a related organization (Food Group next to the chef). Same office only."""
    from .multi_entity import assert_same_office
    row = get_dashboard(db, user, dashboard_id, allowed={"owner"})
    org = db.get(Organization, organization_id)
    if org is None or not org.is_active or not _can_access_org(
        db, user, organization_id, row.office_organization_id,
    ):
        raise not_found()
    if db.query(DashboardEntity).filter_by(dashboard_id=row.id, organization_id=organization_id).first():
        raise DashboardError(409, "entity_exists", "הישות כבר מחוברת לדשבורד")
    entity = DashboardEntity(
        dashboard_id=row.id, organization_id=organization_id,
        label=(label or org.name).strip()[:255], role="related",
    )
    existing = db.query(DashboardEntity).filter_by(dashboard_id=row.id).all()
    try:
        assert_same_office(db, row, [*existing, entity])
    except DashboardError:
        db.rollback()
        raise
    db.add(entity)
    db.flush()
    db.add(AuditLog(
        user_id=user.id, organization_id=row.primary_organization_id,
        action="ADD_DASHBOARD_ENTITY", entity_type="DashboardEntity", entity_id=entity.id,
        details={"dashboard_id": row.id, "organization_id": organization_id, "provider_calls": 0},
    ))
    db.commit()
    return _entity_out(db, entity)


def set_entity_accounts(db, user: User, dashboard_id: int, entity_id: int, accounts: list[dict]) -> dict:
    """Bind bank and card accounts to an entity. The set replaces the previous one.

    A bound entity reads liquidity from these accounts only. Every account must
    belong to the entity's organization.
    """
    from ...models import Account, DashboardEntityAccount
    row = get_dashboard(db, user, dashboard_id, allowed={"owner"})
    entity = db.get(DashboardEntity, entity_id)
    if entity is None or entity.dashboard_id != row.id:
        raise not_found()
    if len(accounts) > MAX_ENTITY_ACCOUNTS:
        raise DashboardError(422, "too_many_accounts", f"אפשר לחבר עד {MAX_ENTITY_ACCOUNTS} חשבונות")
    wanted: dict[int, str | None] = {}
    for item in accounts:
        account = db.get(Account, item["account_id"])
        if account is None or account.organization_id != entity.organization_id:
            raise DashboardError(422, "account_not_in_entity", "החשבון אינו שייך לישות")
        label = item.get("display_label")
        wanted[account.id] = label.strip()[:255] if isinstance(label, str) and label.strip() else account.name
    current = {r.account_id: r for r in db.query(DashboardEntityAccount).filter_by(entity_id=entity.id).all()}
    for account_id, binding in current.items():
        if account_id not in wanted:
            db.delete(binding)
    for account_id, label in wanted.items():
        if account_id in current:
            current[account_id].display_label = label
        else:
            db.add(DashboardEntityAccount(entity_id=entity.id, account_id=account_id, display_label=label))
    db.add(AuditLog(
        user_id=user.id, organization_id=row.primary_organization_id,
        action="BIND_DASHBOARD_ACCOUNTS", entity_type="DashboardEntity", entity_id=entity.id,
        details={"account_ids": sorted(wanted), "provider_calls": 0},
    ))
    db.commit()
    return _entity_out(db, entity)


MAX_WORKSPACE_ENTITIES = 12


def can_create_workspace(db, user: User) -> bool:
    """Platform SUPER_ADMIN, or an active ADMIN membership. User.role is not enough."""
    if user.role == UserRole.SUPER_ADMIN:
        return True
    return any(
        role_in(db, user.id, org_id) == UserRole.ADMIN
        for org_id in active_organization_ids(db, user.id)
    )


def create_workspace(
    db, user: User, *, name: str, slug: str, title: str | None = None,
    template: str = "generic", access_mode: str = "members",
    entities: list[dict] | None = None,
) -> dict:
    """A new organization and a draft dashboard. Closed unless the caller asks for link.

    Public is refused. No provider credentials are copied and no provider is called.
    """
    from ...models import IntegrationType
    from .multi_entity import assert_same_office

    cleaned = (name or "").strip()
    if not cleaned or len(cleaned) > 255:
        raise DashboardError(422, "invalid_name", "שם העסק חסר או ארוך מדי")
    if not can_create_workspace(db, user):
        raise DashboardError(403, "forbidden", "יצירת ארגון ודשבורד שמורה למנהל")
    if not SLUG_RE.fullmatch(slug or ""):
        raise DashboardError(422, "invalid_slug", "הכתובת חייבת להיות באנגלית, 3 עד 48 תווים")
    if template not in {"generic", "restaurant", "services"}:
        raise DashboardError(422, "invalid_template", "תבנית הדשבורד אינה מוכרת")
    if access_mode == "public":
        raise DashboardError(422, "invalid_access", "דשבורד חדש אינו נוצר כציבורי")
    if access_mode not in {"members", "link"}:
        raise DashboardError(422, "invalid_access", "מצב הגישה אינו מוכר")
    related = list(entities or [])
    if len(related) > MAX_WORKSPACE_ENTITIES:
        raise DashboardError(422, "too_many_entities", f"אפשר לחבר עד {MAX_WORKSPACE_ENTITIES} ישויות")
    if db.query(ClientDashboard).filter_by(slug=slug).first():
        raise DashboardError(409, "slug_taken", "הכתובת כבר בשימוש")
    heading = (title or cleaned).strip()[:255] or cleaned
    try:
        org = Organization(
            name=cleaned, integration_type=IntegrationType.MANUAL, is_active=True,
            api_credentials=None,
        )
        db.add(org)
        db.flush()
        grant(
            db, organization_id=org.id, user_id=user.id, role=UserRole.ADMIN,
            granted_by_user_id=user.id, status="active",
        )
        row = ClientDashboard(
            slug=slug, title=heading, primary_organization_id=org.id,
            office_organization_id=None, template=template,
            access_mode=access_mode, status="draft", created_by=user.id,
        )
        db.add(row)
        db.flush()
        primary = DashboardEntity(
            dashboard_id=row.id, organization_id=org.id, label=cleaned, role="primary",
        )
        db.add(primary)
        db.flush()
        attached = [primary]
        seen = {org.id}
        for item in related:
            organization_id = int(item["organization_id"])
            if organization_id in seen:
                raise DashboardError(409, "entity_exists", "הישות כבר מחוברת לדשבורד")
            other = db.get(Organization, organization_id)
            if other is None or not other.is_active or not _can_access_org(
                db, user, organization_id, None,
            ):
                raise not_found()
            label = str(item.get("label") or other.name).strip()[:255] or other.name
            entity = DashboardEntity(
                dashboard_id=row.id, organization_id=organization_id, label=label, role="related",
            )
            db.add(entity)
            db.flush()
            attached.append(entity)
            seen.add(organization_id)
            assert_same_office(db, row, attached)
        db.add(DashboardMember(
            dashboard_id=row.id, user_id=user.id, role="owner", status="active",
        ))
        db.add(AuditLog(
            user_id=user.id, organization_id=org.id, action="CREATE",
            entity_type="Organization", entity_id=org.id,
            details={"name": cleaned, "source": "dashboard_workspace", "provider_calls": 0},
        ))
        db.add(AuditLog(
            user_id=user.id, organization_id=org.id, action="CREATE_DASHBOARD",
            entity_type="ClientDashboard", entity_id=row.id,
            details={"slug": slug, "access_mode": access_mode, "provider_calls": 0},
        ))
        db.commit()
        db.refresh(row)
        db.refresh(org)
    except DashboardError:
        db.rollback()
        raise
    return {
        "organization": {"id": org.id, "name": org.name},
        "dashboard": {
            "id": row.id, "slug": row.slug, "title": row.title, "status": row.status,
            "access_mode": row.access_mode, "template": row.template,
            "primary_organization_id": row.primary_organization_id,
        },
        "entities": [_entity_out(db, entity) for entity in attached],
        "provider_calls": 0,
    }


def manageable_organizations(db, user: User) -> list[dict]:
    """The organizations the caller may build a dashboard for: the same rule as
    create_dashboard (active ADMIN membership, or platform SUPER_ADMIN)."""
    from ..membership_service import active_organization_ids
    query = db.query(Organization).filter(Organization.is_active.is_(True))
    if user.role != UserRole.SUPER_ADMIN:
        ids = [org_id for org_id in active_organization_ids(db, user.id)
               if role_in(db, user.id, org_id) == UserRole.ADMIN]
        query = query.filter(Organization.id.in_(ids or [-1]))
    return [{"id": org.id, "name": org.name} for org in query.order_by(Organization.name).all()]


def available_accounts(db, user: User, dashboard_id: int, entity_id: int) -> list[dict]:
    """Bank and card accounts of the entity's organization, to choose from when binding.

    A SUMIT chart of accounts holds hundreds of ledger accounts that liquidity
    never reads, so only Open Finance and bank accounts are offered, plus any
    account already bound."""
    from ...models import Account, AccountType, DashboardEntityAccount
    from .liquidity import _account_kind
    row = get_dashboard(db, user, dashboard_id, allowed={"owner"})
    entity = db.get(DashboardEntity, entity_id)
    if entity is None or entity.dashboard_id != row.id:
        raise not_found()
    bound = {r.account_id for r in db.query(DashboardEntityAccount).filter_by(entity_id=entity.id).all()}
    accounts = db.query(Account).filter(Account.organization_id == entity.organization_id).order_by(Account.id).all()
    return [
        {"id": account.id, "name": account.name, "kind": _account_kind(account),
         "source": account.source, "bound": account.id in bound}
        for account in accounts
        if account.id in bound or account.source == "open_finance" or account.account_type == AccountType.BANK
    ]
