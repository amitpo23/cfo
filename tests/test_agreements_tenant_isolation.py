"""Tenant isolation for /api/financial/agreements and the cash-flow service.

Regression: every handler built AgreementCashFlowService(db) with a default
organization_id=1, so any org read/overwrote org 1's agreements. Also the
SUMIT invoice sync used the global key instead of the org's own credentials.
"""
import asyncio
from datetime import date

import pytest

from cfo.config import settings
from cfo.database import SessionLocal
from cfo.services.agreement_cashflow_service import AgreementCashFlowService
from cfo.services.data_sync_service import SumitNotConfiguredError

BODY = {
    "customer_id": "C1", "customer_name": "לקוח", "agreement_type": "retainer",
    "title": "T", "total_value": 12000, "billing_cycle": "monthly",
    "start_date": "2026-01-01", "end_date": "2026-12-31",
}


def _create(client, headers, title):
    r = client.post("/api/financial/agreements", json={**BODY, "title": title}, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def _ids(client, headers):
    r = client.get("/api/financial/agreements", headers=headers)
    assert r.status_code == 200, r.text
    return {a["agreement_id"]: a for a in r.json()}


def test_agreements_isolated_between_orgs(client, fresh_org):
    a, b = fresh_org(), fresh_org()
    ag_a = _create(client, a["headers"], "A-agreement")["agreement_id"]
    ag_b = _create(client, b["headers"], "B-agreement")["agreement_id"]

    # Each org sees only its own; B's write did not wipe A's.
    assert set(_ids(client, a["headers"])) == {ag_a}
    assert set(_ids(client, b["headers"])) == {ag_b}

    # Cross-org update/cancel cannot reach the other org's agreement.
    r = client.put(f"/api/financial/agreements/{ag_a}", json={"title": "HIJACK"}, headers=b["headers"])
    assert r.status_code == 404
    r = client.delete(f"/api/financial/agreements/{ag_a}", headers=b["headers"])
    assert r.status_code == 404
    got = _ids(client, a["headers"])[ag_a]
    assert got["title"] == "A-agreement"
    assert got["status"] == "active"

    # Own-org update works and does not leak.
    r = client.put(f"/api/financial/agreements/{ag_b}", json={"title": "B2"}, headers=b["headers"])
    assert r.status_code == 200, r.text
    assert _ids(client, b["headers"])[ag_b]["title"] == "B2"
    assert _ids(client, a["headers"])[ag_a]["title"] == "A-agreement"


def test_org1_data_not_visible_to_new_org(client, fresh_org):
    a, b = fresh_org(), fresh_org()
    # Write straight into the DB for org a; org b must not see it via the API.
    async def go():
        svc = AgreementCashFlowService(SessionLocal(), organization_id=a["org_id"])
        from cfo.services.agreement_cashflow_service import AgreementType, BillingCycle
        await svc.create_agreement(
            customer_id="X", customer_name="X", agreement_type=AgreementType.RETAINER,
            title="private", total_value=1000, billing_cycle=BillingCycle.MONTHLY,
            start_date=date(2026, 1, 1), end_date=date(2026, 6, 30))
    asyncio.run(go())
    assert _ids(client, b["headers"]) == {}


@pytest.mark.parametrize("method,path", [
    ("get", "/api/financial/agreements"),
    ("post", "/api/financial/agreements"),
    ("get", "/api/financial/agreements/revenue-summary"),
    ("post", "/api/financial/cashflow/sync-invoices"),
    ("get", "/api/financial/cashflow/projection"),
])
def test_unauthenticated_rejected(client, method, path):
    r = getattr(client, method)(path, **({"json": BODY} if method == "post" else {}))
    assert r.status_code in (401, 403)


def test_service_requires_org():
    with pytest.raises(TypeError):
        AgreementCashFlowService(SessionLocal())  # type: ignore[call-arg]
    with pytest.raises(ValueError):
        AgreementCashFlowService(SessionLocal(), organization_id=None)  # type: ignore[arg-type]


def test_sync_refuses_without_org_credentials_and_ignores_global_key(client, fresh_org, monkeypatch):
    org = fresh_org()
    monkeypatch.setattr(settings, "sumit_api_key", "GLOBAL-KEY-MUST-NOT-BE-USED", raising=False)
    monkeypatch.setattr(settings, "sumit_env_credential_org_ids", "", raising=False)

    import cfo.services.agreement_cashflow_service as mod
    built = []

    class Boom:
        def __init__(self, *a, **k):
            built.append(k)
            raise AssertionError("SumitIntegration must not be constructed")

    monkeypatch.setattr(mod, "SumitIntegration", Boom)

    svc = AgreementCashFlowService(SessionLocal(), organization_id=org["org_id"])
    with pytest.raises(SumitNotConfiguredError):
        asyncio.run(svc.sync_outstanding_invoices())
    assert built == []

    r = client.post("/api/financial/cashflow/sync-invoices", headers=org["headers"])
    assert r.status_code == 400
    assert built == []


def test_sync_uses_org_own_key_with_limiter(fresh_org, monkeypatch):
    org = fresh_org()
    monkeypatch.setattr(settings, "sumit_api_key", "GLOBAL-KEY-MUST-NOT-BE-USED", raising=False)
    import cfo.services.agreement_cashflow_service as mod
    monkeypatch.setattr(
        "cfo.services.sumit_credentials.resolve_sumit_credentials",
        lambda db, oid: {"api_key": f"org-{oid}-key", "company_id": "42"},
    )
    seen = {}

    class Fake:
        def __init__(self, **k):
            seen.update(k)
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def list_documents(self, **k): return []

    monkeypatch.setattr(mod, "SumitIntegration", Fake)
    monkeypatch.setattr("cfo.services.sumit_request_budget.claim_daily_sync_run", lambda *a, **k: None)
    monkeypatch.setattr("cfo.api.routes.cron._daily_budget_gate", lambda *a, **k: None)
    svc = AgreementCashFlowService(SessionLocal(), organization_id=org["org_id"])
    asyncio.run(svc.sync_outstanding_invoices())
    assert seen["api_key"] == f"org-{org['org_id']}-key"
    assert seen["request_limiter"] is not None


# ---------------- update hardening (mass assignment / poisoned rows) ----------------

def _one(client, headers, title="T"):
    return _create(client, headers, title)["agreement_id"]


def test_update_rejects_unknown_field(client, fresh_org):
    o = fresh_org()
    ag = _one(client, o["headers"])
    r = client.put(f"/api/financial/agreements/{ag}", json={"bogus": 1}, headers=o["headers"])
    assert r.status_code == 422


@pytest.mark.parametrize("field,value", [
    ("agreement_id", "AGR-HACKED"), ("created_at", "2000-01-01"),
    ("invoiced_total", 999999), ("paid_total", 999999), ("status", "cancelled"),
    ("billing_amount", 1), ("customer_id", "OTHER"),
])
def test_update_rejects_protected_fields(client, fresh_org, field, value):
    o = fresh_org()
    ag = _one(client, o["headers"])
    before = _ids(client, o["headers"])[ag]
    r = client.put(f"/api/financial/agreements/{ag}", json={field: value}, headers=o["headers"])
    assert r.status_code == 422
    assert _ids(client, o["headers"])[ag] == before


def test_update_invalid_enum_and_values_rejected_nothing_persisted(client, fresh_org):
    o = fresh_org()
    ag = _one(client, o["headers"])
    before = _ids(client, o["headers"])[ag]
    for bad in ({"billing_cycle": "fortnightly"}, {"total_value": -5},
                {"end_date": "not-a-date"}, {"payment_terms_days": -1}):
        r = client.put(f"/api/financial/agreements/{ag}", json=bad, headers=o["headers"])
        assert r.status_code == 422, bad
    assert _ids(client, o["headers"])[ag] == before


def test_update_valid_fields_and_recompute(client, fresh_org):
    o = fresh_org()
    ag = _one(client, o["headers"])
    r = client.put(f"/api/financial/agreements/{ag}",
                   json={"title": "New", "billing_cycle": "quarterly", "total_value": 24000,
                         "auto_renew": True}, headers=o["headers"])
    assert r.status_code == 200, r.text
    got = _ids(client, o["headers"])[ag]
    assert got["title"] == "New" and got["billing_cycle"] == "quarterly"
    assert got["agreement_id"] == ag


def test_service_allowlist_defence_in_depth(fresh_org):
    org = fresh_org()
    from cfo.services.agreement_cashflow_service import AgreementType, BillingCycle

    async def go():
        svc = AgreementCashFlowService(SessionLocal(), organization_id=org["org_id"])
        ag = await svc.create_agreement(
            customer_id="X", customer_name="X", agreement_type=AgreementType.RETAINER,
            title="t", total_value=1000, billing_cycle=BillingCycle.MONTHLY,
            start_date=date(2026, 1, 1), end_date=date(2026, 6, 30))
        for bad in ({"customer_id": "Z"}, {"paid_total": 5}, {"status": "cancelled"},
                    {"created_at": "x"}, {"nope": 1}):
            with pytest.raises(ValueError):
                await svc.update_agreement(ag.agreement_id, **bad)
        with pytest.raises(ValueError):
            await svc.update_agreement(ag.agreement_id, billing_cycle="garbage")
        assert svc._agreements[ag.agreement_id].agreement_id == ag.agreement_id
    asyncio.run(go())


def test_corrupt_stored_row_does_not_break_others(client, fresh_org):
    from cfo.models import CashflowAgreement
    o = fresh_org()
    good = _one(client, o["headers"], "good")
    with SessionLocal() as db:
        db.add(CashflowAgreement(organization_id=o["org_id"], agreement_id="AGR-BAD",
                                 data={"agreement_id": "AGR-BAD", "billing_cycle": "garbage"}))
        db.commit()
    ids = _ids(client, o["headers"])
    assert good in ids and "AGR-BAD" not in ids


def test_corrupt_rows_survive_subsequent_saves(client, fresh_org):
    from cfo.models import CashflowAgreement, CashflowEntry
    o, other = fresh_org(), fresh_org()
    bad_ag = {"agreement_id": "AGR-BAD", "billing_cycle": "garbage"}
    bad_en = {"entry_id": "CF-BAD", "flow_type": "garbage"}
    _one(client, other["headers"], "other")
    with SessionLocal() as db:
        db.add(CashflowAgreement(organization_id=o["org_id"], agreement_id="AGR-BAD", data=bad_ag))
        db.add(CashflowEntry(organization_id=o["org_id"], entry_id="CF-BAD", data=bad_en))
        db.commit()
    good = _one(client, o["headers"], "good")
    r = client.put(f"/api/financial/agreements/{good}", json={"title": "good2"}, headers=o["headers"])
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        ag = db.query(CashflowAgreement).filter_by(organization_id=o["org_id"], agreement_id="AGR-BAD").one()
        en = db.query(CashflowEntry).filter_by(organization_id=o["org_id"], entry_id="CF-BAD").one()
        assert ag.data == bad_ag and en.data == bad_en
        assert db.query(CashflowAgreement).filter_by(organization_id=o["org_id"], agreement_id=good).count() == 1
        assert db.query(CashflowAgreement).filter_by(organization_id=other["org_id"]).count() == 1
    assert _ids(client, o["headers"])[good]["title"] == "good2"


# ---------------- sync gates, error handling, dedupe, null/404 semantics ----------------

class _Doc:
    def __init__(self, i):
        self.document_id = f"D{i}"; self.document_number = str(i)
        self.customer_name = "c"; self.date = date.today().isoformat()
        self.total = 100.0; self.balance = 100.0; self.currency = "ILS"


def _patch_sumit(monkeypatch, docs=(), built=None, fail=None):
    import cfo.services.agreement_cashflow_service as mod
    monkeypatch.setattr("cfo.services.sumit_credentials.resolve_sumit_credentials",
                        lambda db, oid: {"api_key": "k", "company_id": "1"})

    class Fake:
        def __init__(self, **k):
            if built is not None:
                built.append(k)
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def list_documents(self, **k):
            if fail:
                raise fail
            return list(docs)
    monkeypatch.setattr(mod, "SumitIntegration", Fake)
    # neutralise the durable gates unless a test overrides them
    monkeypatch.setattr("cfo.services.sumit_request_budget.claim_daily_sync_run",
                        lambda *a, **k: None)
    monkeypatch.setattr("cfo.api.routes.cron._daily_budget_gate", lambda *a, **k: None)


def _import_only(org_id):
    from cfo.models import Organization
    with SessionLocal() as db:
        o = db.get(Organization, org_id)
        o.settings = {"mode": "import_only", "provider_calls_allowed": False}
        db.commit()


def test_sync_refused_for_import_only_org_before_credentials(client, fresh_org, monkeypatch):
    org = fresh_org(); _import_only(org["org_id"])
    looked = []
    built = []
    _patch_sumit(monkeypatch, built=built)
    monkeypatch.setattr("cfo.services.sumit_credentials.resolve_sumit_credentials",
                        lambda db, oid: looked.append(oid) or {"api_key": "k"})
    r = client.post("/api/financial/cashflow/sync-invoices", headers=org["headers"])
    assert r.status_code == 403
    assert looked == [] and built == []


def test_sync_second_call_refused_by_daily_gate(client, fresh_org, monkeypatch):
    org = fresh_org()
    built = []
    _patch_sumit(monkeypatch, docs=[_Doc(1)], built=built)
    from cfo.services.sumit_request_budget import SumitRequestBudgetExceeded
    calls = {"n": 0}

    def claim(*a, **k):
        calls["n"] += 1
        if calls["n"] > 1:
            raise SumitRequestBudgetExceeded("daily")
    monkeypatch.setattr("cfo.services.sumit_request_budget.claim_daily_sync_run", claim)
    assert client.post("/api/financial/cashflow/sync-invoices", headers=org["headers"]).status_code == 200
    r = client.post("/api/financial/cashflow/sync-invoices", headers=org["headers"])
    assert r.status_code == 429
    assert len(built) == 1


def test_sync_refused_by_checkpoint_gate(client, fresh_org, monkeypatch):
    org = fresh_org(); built = []
    _patch_sumit(monkeypatch, built=built)
    monkeypatch.setattr("cfo.api.routes.cron._daily_budget_gate",
                        lambda *a, **k: {"skipped": "daily_budget"})
    r = client.post("/api/financial/cashflow/sync-invoices", headers=org["headers"])
    assert r.status_code == 429 and built == []


def test_sync_unexpected_error_not_swallowed(client, fresh_org, monkeypatch):
    org = fresh_org()
    _patch_sumit(monkeypatch, fail=RuntimeError("boom"))
    r = client.post("/api/financial/cashflow/sync-invoices", headers=org["headers"])
    assert r.status_code == 502


def test_sync_budget_error_propagates_as_429(client, fresh_org, monkeypatch):
    org = fresh_org()
    from cfo.services.sumit_request_budget import SumitRequestBudgetExceeded
    _patch_sumit(monkeypatch, fail=SumitRequestBudgetExceeded("limiter"))
    r = client.post("/api/financial/cashflow/sync-invoices", headers=org["headers"])
    assert r.status_code == 429


def test_sync_dedupes_by_document_id(fresh_org, monkeypatch):
    org = fresh_org()
    _patch_sumit(monkeypatch, docs=[_Doc(1), _Doc(2)])
    svc = AgreementCashFlowService(SessionLocal(), organization_id=org["org_id"])
    asyncio.run(svc.sync_outstanding_invoices())
    svc2 = AgreementCashFlowService(SessionLocal(), organization_id=org["org_id"])
    asyncio.run(svc2.sync_outstanding_invoices())
    svc3 = AgreementCashFlowService(SessionLocal(), organization_id=org["org_id"])
    inv = [e for e in svc3._cash_flow_entries if e.source == "sumit_invoice"]
    assert sorted(e.source_id for e in inv) == ["D1", "D2"]


@pytest.mark.parametrize("field", ["title", "total_value", "billing_cycle", "auto_renew",
                                   "payment_terms_days", "description"])
def test_update_rejects_null_for_non_nullable(client, fresh_org, field):
    o = fresh_org(); ag = _one(client, o["headers"])
    r = client.put(f"/api/financial/agreements/{ag}", json={field: None}, headers=o["headers"])
    assert r.status_code == 422


def test_update_not_found_404_validation_422(client, fresh_org):
    o = fresh_org(); ag = _one(client, o["headers"])
    assert client.put("/api/financial/agreements/AGR-NOPE", json={"title": "x"},
                      headers=o["headers"]).status_code == 404
    assert client.delete("/api/financial/agreements/AGR-NOPE", headers=o["headers"]).status_code == 404
    # end_date before start_date is a validation error, not a 404
    r = client.put(f"/api/financial/agreements/{ag}", json={"end_date": "2020-01-01"},
                   headers=o["headers"])
    assert r.status_code == 422


def test_service_raises_distinct_not_found(fresh_org):
    from cfo.services.agreement_cashflow_service import AgreementNotFoundError
    org = fresh_org()
    svc = AgreementCashFlowService(SessionLocal(), organization_id=org["org_id"])
    with pytest.raises(AgreementNotFoundError):
        asyncio.run(svc.update_agreement("AGR-X", title="t"))
    with pytest.raises(AgreementNotFoundError):
        asyncio.run(svc.cancel_agreement("AGR-X"))


# ---------------- sync route: admin only, claim taken last ----------------

def _demote(org_id):
    from cfo.models import User, UserRole
    from cfo.services import membership_service
    with SessionLocal() as db:
        u = db.query(User).filter(User.organization_id == org_id).first()
        membership_service.grant(db, organization_id=org_id, user_id=u.id,
                                 role=UserRole.USER, granted_by_user_id=u.id)
        u.role = UserRole.USER
        db.commit()


def test_sync_requires_admin_and_takes_no_claim(client, fresh_org, monkeypatch):
    org = fresh_org()
    built, claims = [], []
    _patch_sumit(monkeypatch, docs=[_Doc(1)], built=built)
    monkeypatch.setattr("cfo.services.sumit_request_budget.claim_daily_sync_run",
                        lambda *a, **k: claims.append(1))
    _demote(org["org_id"])
    r = client.post("/api/financial/cashflow/sync-invoices", headers=org["headers"])
    assert r.status_code == 403
    assert claims == [] and built == []


def test_sync_admin_allowed_and_claim_only_after_cheap_refusals(client, fresh_org, monkeypatch):
    claims = []
    # Admin, no credentials -> refused (400) without burning the daily claim.
    org = fresh_org()
    monkeypatch.setattr("cfo.services.sumit_request_budget.claim_daily_sync_run",
                        lambda *a, **k: claims.append(1))
    assert client.post("/api/financial/cashflow/sync-invoices", headers=org["headers"]).status_code == 400
    # Import-only -> refused without a claim.
    imp = fresh_org(); _import_only(imp["org_id"])
    assert client.post("/api/financial/cashflow/sync-invoices", headers=imp["headers"]).status_code == 403
    assert claims == []
    # Admin with credentials -> allowed, exactly one claim.
    ok = fresh_org()
    _patch_sumit(monkeypatch, docs=[_Doc(1)])
    monkeypatch.setattr("cfo.services.sumit_request_budget.claim_daily_sync_run",
                        lambda *a, **k: claims.append(1))
    assert client.post("/api/financial/cashflow/sync-invoices", headers=ok["headers"]).status_code == 200
    assert claims == [1]
