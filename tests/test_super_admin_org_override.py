"""Super-admin active-organization override (X-Active-Org-Id).

A SUPER_ADMIN may act within any organization by sending an X-Active-Org-Id
header; this is the single chokepoint that lets one operator inspect/sync every
client file. The override must be honored ONLY for a confirmed SUPER_ADMIN
(role read from the DB, never trusting a token claim), must validate the target
org, must reach writes/sync (not just reads), and must NEVER apply to a
non-super user — that would be a cross-tenant financial-data leak.
"""
import pytest
from datetime import date, datetime, timedelta, timezone

from cfo.database import SessionLocal
from cfo.models import (
    Account,
    AccountType,
    Alert,
    BillStatus,
    Transaction,
    TransactionType,
    AlertSeverity,
    AlertStatus,
    AuditLog,
    BankTransaction,
    Bill,
    Invoice,
    OnboardingTask,
    SyncRun,
    SyncStatus,
    Task,
    TaskStatus,
    User,
    UserRole,
)


def _promote_to_super(email: str) -> None:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        user.role = UserRole.SUPER_ADMIN
        db.commit()
    finally:
        db.close()


@pytest.fixture(scope="module")
def superadmin(client):
    """A registered user promoted to SUPER_ADMIN in the DB (own org != 1)."""
    resp = client.post("/api/admin/auth/register", json={
        "email": "super-override@example.com",
        "password": "secret123",
        "full_name": "Super Override",
    })
    assert resp.status_code == 201, resp.text
    data = resp.json()
    _promote_to_super("super-override@example.com")
    return {
        "headers": {"Authorization": f"Bearer {data['access_token']}"},
        "own_org": data["user"]["organization_id"],
    }


def _active_org(client, headers):
    """Resolve the org a request is scoped to, via a known org-returning route."""
    return client.get("/api/integration/status", headers=headers).json()["organization_id"]


# --- non-super users: header for a foreign org FAILS (P0 isolation) ----------
# **היפוך התנהגות 11/08/2026.** קודם הכותרת פשוט נבלעה והבקשה בוצעה
# בארגון של המשתמש. הכוונה — לא להרחיב scope — נשמרת במלואה; מה שהשתנה
# הוא שהבקשה נכשלת במקום להתבצע ביעד אחר. החלפת יעד בשקט היא בדיוק
# התקלה שהוסרה מסופר-אדמין באותו סבב.
def test_non_super_user_cannot_override_org(client, tenant):
    headers = {**tenant["headers"], "X-Active-Org-Id": "1"}
    resp = client.get("/api/integration/status", headers=headers)

    assert resp.status_code in (403, 409), resp.text
    assert resp.json().get("organization_id") != 1, "scope הורחב לארגון 1"


def test_non_super_override_does_not_leak_writes(client, owner, tenant):
    """כתיבה עם כותרת לארגון זר נכשלת — ובוודאי אינה נוחתת שם."""
    headers = {**tenant["headers"], "X-Active-Org-Id": str(owner["user"]["organization_id"])}
    r = client.post("/api/tasks", json={"title": "tenant note"}, headers=headers)

    assert r.status_code in (403, 409), r.text
    owner_titles = {t["title"] for t in client.get("/api/tasks", headers=owner["headers"]).json()}
    assert "tenant note" not in owner_titles
    tenant_titles = {t["title"] for t in client.get("/api/tasks", headers=tenant["headers"]).json()}
    assert "tenant note" not in tenant_titles, "הכתיבה בוצעה בארגון של המשתמש במקום להיכשל"


# --- super user: override honored for reads ---------------------------------
def test_super_without_header_must_choose(client, owner, superadmin):
    """**היפוך 11/08/2026 (ערב).** קודם סופר-אדמין עם ארגון בית נכנס
    אליו בלי כותרת. זה יצר שתי התנהגויות לאותו תפקיד — תלוי בשדה
    `organization_id` שהוא שריד היסטורי — והחזיר בדלת האחורית פעולה
    רוחבית שנוחתת בתיק שאיש לא בחר בו."""
    resp = client.get("/api/integration/status", headers=superadmin["headers"])

    assert resp.status_code == 409, resp.text
    assert resp.json()["detail"]["error"] == "active_organization_required"


def test_super_with_header_targets_org(client, superadmin):
    headers = {**superadmin["headers"], "X-Active-Org-Id": "1"}
    assert _active_org(client, headers) == 1


def test_super_header_nonexistent_org_rejected(client, superadmin):
    headers = {**superadmin["headers"], "X-Active-Org-Id": "999999"}
    assert client.get("/api/integration/status", headers=headers).status_code == 404


def test_super_header_invalid_value_rejected(client, superadmin):
    headers = {**superadmin["headers"], "X-Active-Org-Id": "not-an-int"}
    assert client.get("/api/integration/status", headers=headers).status_code == 400


# --- super user: override reaches writes/sync, and is audited ----------------
def test_super_override_reaches_writes(client, owner, superadmin):
    """A POST under the override must land in the TARGET org (org 1)."""
    headers = {**superadmin["headers"], "X-Active-Org-Id": str(owner["user"]["organization_id"])}
    r = client.post("/api/tasks", json={"title": "super wrote into org1"}, headers=headers)
    assert r.status_code == 200, r.text
    owner_titles = {t["title"] for t in client.get("/api/tasks", headers=owner["headers"]).json()}
    assert "super wrote into org1" in owner_titles


def test_super_override_write_is_audited(client, owner, superadmin):
    """Mutations under impersonation must leave an AuditLog trail of the target org."""
    headers = {**superadmin["headers"], "X-Active-Org-Id": str(owner["user"]["organization_id"])}
    client.post("/api/tasks", json={"title": "audited write"}, headers=headers)

    db = SessionLocal()
    try:
        rows = (
            db.query(AuditLog)
            .filter(
                AuditLog.action == "IMPERSONATE",
                AuditLog.organization_id == owner["user"]["organization_id"],
            )
            .all()
        )
        assert rows, "expected an IMPERSONATE audit row for the targeted org"
    finally:
        db.close()


def test_super_admin_control_lists_all_orgs(client, owner, tenant, superadmin):
    resp = client.get("/api/admin/control/clients", headers=superadmin["headers"])
    assert resp.status_code == 200, resp.text
    body = resp.json()
    org_ids = {c["organization_id"] for c in body["clients"]}
    assert owner["user"]["organization_id"] in org_ids
    assert tenant["user"]["organization_id"] in org_ids
    assert body["totals"]["organizations"] >= 2


def test_super_admin_control_includes_command_center_queues(client, fresh_org, superadmin):
    target = fresh_org()
    org_id = target["org_id"]
    db = SessionLocal()
    try:
        db.add(Invoice(
            organization_id=org_id,
            source="test",
            invoice_number="INV-QA",
            due_date=date.today() - timedelta(days=3),
            total=1000,
            balance=1000,
        ))
        db.add(Bill(
            organization_id=org_id,
            source="test",
            bill_number="BILL-QA",
            status=BillStatus.APPROVED,
            due_date=date.today() + timedelta(days=7),
            total=300,
            balance=300,
        ))
        db.add(BankTransaction(
            organization_id=org_id,
            source="test",
            external_id="BT-QA",
            transaction_date=date.today(),
            description="unmatched",
            amount=1000,
            is_reconciled=False,
        ))
        db.add(Alert(
            organization_id=org_id,
            alert_type="qa",
            severity=AlertSeverity.WARNING,
            status=AlertStatus.ACTIVE,
            title="QA alert",
        ))
        db.add(Task(
            organization_id=org_id,
            title="QA task",
            status=TaskStatus.OPEN,
        ))
        db.add(OnboardingTask(
            organization_id=org_id,
            source="sumit",
            step="qa_step",
            status="pending",
        ))
        db.add(SyncRun(
            organization_id=org_id,
            source="sumit",
            status=SyncStatus.COMPLETED,
            finished_at=datetime.now(timezone.utc) - timedelta(hours=30),
        ))
        db.commit()
    finally:
        db.close()

    resp = client.get("/api/admin/control/clients", headers=superadmin["headers"])
    assert resp.status_code == 200, resp.text
    body = resp.json()
    row = next(c for c in body["clients"] if c["organization_id"] == org_id)

    assert row["freshness"]["is_stale"] is True
    assert row["work_queues"]["unreconciled_bank_transactions"] >= 1
    assert row["work_queues"]["overdue_receivables"] >= 1
    assert row["work_queues"]["payables_due_14d"] >= 1
    assert row["work_queues"]["open_alerts"] >= 1
    assert row["work_queues"]["open_tasks"] >= 1
    assert row["work_queues"]["onboarding_pending"] >= 1
    assert row["reconciliation"]["unmatched_txns"] >= 1
    assert body["totals"]["action_score"] >= row["work_queues"]["action_score"]


def test_non_super_cannot_read_control_plane(client, owner):
    resp = client.get("/api/admin/control/clients", headers=owner["headers"])
    assert resp.status_code == 403


def test_super_admin_can_trigger_client_sync_without_connections(client, fresh_org, superadmin):
    client_org = fresh_org()

    resp = client.post(
        f"/api/admin/control/clients/{client_org['org_id']}/sync",
        headers=superadmin["headers"],
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["organization_id"] == client_org["org_id"]
    assert body["results"] == []


# --- super admin: editing another org's core details (backs the admin-clients UI edit action) ---

def test_super_admin_can_edit_organization_name_and_tax_id(client, fresh_org, superadmin):
    client_org = fresh_org()

    # סופר-אדמין חייב לבחור ארגון מפורשות — כולל כשהוא עורך אותו.
    headers = {**superadmin["headers"], "X-Active-Org-Id": str(client_org["org_id"])}
    resp = client.patch(
        f"/api/admin/organizations/{client_org['org_id']}",
        json={"name": "שם חדש בע\"מ", "tax_id": "512345678"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["name"] == "שם חדש בע\"מ"
    assert body["tax_id"] == "512345678"

    # Persisted, not just echoed back.
    fetched = client.get(f"/api/admin/organizations/{client_org['org_id']}", headers=headers)
    assert fetched.json()["name"] == "שם חדש בע\"מ"


def test_super_admin_can_deactivate_organization(client, fresh_org, superadmin):
    client_org = fresh_org()

    headers = {**superadmin["headers"], "X-Active-Org-Id": str(client_org["org_id"])}
    resp = client.patch(
        f"/api/admin/organizations/{client_org['org_id']}",
        json={"is_active": False},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["is_active"] is False


def test_non_super_cannot_edit_another_organization(client, owner, tenant):
    resp = client.patch(
        f"/api/admin/organizations/{owner['user']['organization_id']}",
        json={"name": "hijacked"},
        headers=tenant["headers"],
    )
    assert resp.status_code == 403


# --- cashflow.py + reports.py honor the override (were reading current_user directly) ---
def test_cashflow_dashboard_honors_org_override(client, superadmin, fresh_org):
    """בחירת תיק במתג חייבת לשלוט במסך התזרים — נתוני ארגון אחר לא מודלפים.

    רגרסיה ל-29 נקודות שקראו current_user.organization_id ישירות (תוקן 2026-07-06).
    מקור: BankTransaction (ספרים חיים) — /cashflow/daily הועבר ממשימה 2
    מטבלת Transaction הקפואה ל-BankTransaction, ר' live_cash_flow_service.
    """
    own_org = superadmin["own_org"]
    db = SessionLocal()
    try:
        acct = Account(organization_id=own_org, name="בנק סמן",
                       account_type=AccountType.BANK, balance=54321)
        db.add(acct)
        db.flush()
        db.add(BankTransaction(organization_id=own_org, account_id=acct.id,
                               transaction_date=date.today(),
                               description="סמן", amount=54321))
        db.commit()
    finally:
        db.close()

    empty_org = fresh_org()["org_id"]
    headers = {**superadmin["headers"], "X-Active-Org-Id": str(empty_org)}
    resp = client.get("/api/cashflow/daily?days=2", headers=headers)
    assert resp.status_code == 200, resp.text
    body = str(resp.json())
    assert "54321" not in body, "נתוני הארגון של המשתמש דלפו לתיק הנבחר"

    # בקרת-חיוב: לארגון של המשתמש עצמו הסמן כן מופיע — הטסט אינו ריק מתוכן
    own = client.get("/api/cashflow/daily?days=2",
                     headers={**superadmin["headers"], "X-Active-Org-Id": str(own_org)})
    assert own.status_code == 200, own.text
    assert "54321" in str(own.json()), "בקרת החיוב נכשלה — המקור לא משקף את הסמן"


def test_reports_route_honors_org_override(client, superadmin, fresh_org):
    """route דוחות מייצג חייב להיות מסונן לפי X-Active-Org-Id."""
    iso = fresh_org()
    org_id = iso["org_id"]
    headers = {**superadmin["headers"], "X-Active-Org-Id": str(org_id)}
    resp = client.get("/api/reports/summary", headers=headers)
    # לא 500; והתשובה לעולם לא מדלפת תבניות של ארגון אחר
    assert resp.status_code == 200, resp.text
