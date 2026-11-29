"""
Sync engine: orchestrates data ingestion from accounting connectors.
- Tracks each run in SyncRun table
- Idempotent upserts by external_id + source
- Payload hash for change detection
- Cursor-based resumption
- Reconciliation checks
"""
import asyncio
import hashlib
import json
import logging
import random
import re
import zlib
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import func, text
from sqlalchemy.orm import Session

from ..config import settings
from ..models import (
    Account,
    AccountType,
    Alert,
    AlertSeverity,
    BankTransaction,
    Bill,
    BillStatus,
    Contact,
    ContactType,
    IntegrationConnection,
    Invoice,
    InvoiceStatus,
    JournalEntry,
    Payment,
    SyncCheckpoint,
    SyncRun,
    SyncStatus,
)
from .connector_base import (
    AccountingConnector,
    FetchResult,
    NormalizedAccount,
    NormalizedBankTransaction,
    NormalizedBill,
    NormalizedContact,
    NormalizedInvoice,
    NormalizedJournalEntry,
    NormalizedPayment,
)

from .credentials_vault import decrypt_credentials

logger = logging.getLogger(__name__)

# Sentinel entity_type for source-level (not per-entity) SyncCheckpoint state:
# the manual-refresh cooldown and the Open-Finance daily-full-sync budget gate.
SOURCE_CHECKPOINT_ENTITY = "__source__"

# Error classification for the call-protection circuit breaker (RSF-026/027).
# Matches connector error strings like "SUMIT API error 403: ..." or
# "Open Finance API error 401: ..." (see sumit_integration.py / open_finance_client.py),
# plus generic auth/quota/IP-block keywords. Anchored to "api error <code>" (not a
# bare \b403\b) so a 403 appearing inside payload text/IDs can't false-positive.
_API_ERROR_CODE_RE = re.compile(r"api error\s+(\d{3})", re.IGNORECASE)
_BREAKING_KEYWORDS_RE = re.compile(
    r"\bunauthorized\b|\bforbidden\b|\bquota\b|\bobligo\b|ip[-_ ]?block",
    re.IGNORECASE,
)
_TRANSIENT_KEYWORDS_RE = re.compile(
    r"\btimeout\b|\btimed out\b|connection reset",
    re.IGNORECASE,
)


def _classify_error(exc: Optional[BaseException], message: str) -> str:
    """Classify a fetch failure as "breaking" (auth/quota/IP-block -- never
    retry, open the circuit), "transient" (5xx -- retry with backoff), or
    "other" (leave to the existing per-run error aggregation, no special
    handling)."""
    status_code = getattr(exc, "status_code", None)
    if status_code is None:
        m = _API_ERROR_CODE_RE.search(message or "")
        if m:
            status_code = int(m.group(1))

    if status_code in (401, 403):
        return "breaking"
    if status_code is not None and 500 <= status_code < 600:
        return "transient"

    if _BREAKING_KEYWORDS_RE.search(message or ""):
        return "breaking"
    if _TRANSIENT_KEYWORDS_RE.search(message or ""):
        return "transient"
    return "other"


def _hash_payload(data: dict) -> str:
    """SHA-256 hash of JSON-serialized payload for change detection."""
    serialized = json.dumps(data, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode()).hexdigest()


class SyncSkipped:
    """Lightweight stand-in for a SyncRun, returned by run_full_sync when the
    cross-run advisory lock is held by another process. Deliberately NOT a
    SyncRun row (no id, no persisted status) so it can't be mistaken for a
    real completed/failed/partial run by /api/integration/status or anything
    else that reads the latest SyncRun for health signals."""

    def __init__(self, reason: str):
        self.id = None
        self.status = None
        self.counts = {}
        self.error_summary = f"skipped: {reason}"
        self.error_details = None
        self.started_at = None
        self.finished_at = None
        self.locked = True
        self.reason = reason


class SyncEngine:
    """
    Orchestrates sync from an AccountingConnector into the local DB.
    Each run is logged in the SyncRun table.
    """

    def __init__(
        self,
        db: Session,
        connector: AccountingConnector,
        organization_id: int,
        source: str,
        connection_id: Optional[int] = None,
    ):
        self.db = db
        self.connector = connector
        self.org_id = organization_id
        self.source = source
        self.connection_id = connection_id

    # ---- Cross-run advisory lock (RSF-024) ----
    # Prevents two overlapping sync runs for the same (org, source) -- e.g. a
    # slow cron invocation still running when the next hourly tick fires, or a
    # manual "Refresh" click racing the scheduler. Postgres-only (session-level
    # pg_try_advisory_lock, explicitly released in a finally); on SQLite (all
    # tests, and any deploy without Postgres) there's no cross-process lock
    # primitive available, so we always proceed -- this must never block a
    # single-process/test environment.
    #
    # Deliberately NOT pg_advisory_xact_lock: that releases at transaction end,
    # and run_full_sync commits multiple times per run (SyncRun creation, each
    # page) -- an xact-scoped lock would let a second run in immediately after
    # the first commit. Also non-blocking (pg_try_, not pg_) so a serverless
    # cron invocation skips instantly instead of hanging behind another run.
    def _dialect_name(self) -> str:
        bind = self.db.get_bind() if hasattr(self.db, "get_bind") else getattr(self.db, "bind", None)
        return getattr(getattr(bind, "dialect", None), "name", "sqlite")

    def _lock_keys(self) -> tuple:
        source_hash = zlib.crc32(self.source.encode("utf-8")) & 0x7FFFFFFF
        return self.org_id, source_hash

    def _acquire_lock(self) -> bool:
        if self._dialect_name() != "postgresql":
            return True
        k1, k2 = self._lock_keys()
        acquired = self.db.execute(
            text("SELECT pg_try_advisory_lock(:k1, :k2)"), {"k1": k1, "k2": k2}
        ).scalar()
        return bool(acquired)

    def _release_lock(self) -> None:
        if self._dialect_name() != "postgresql":
            return
        k1, k2 = self._lock_keys()
        try:
            self.db.execute(text("SELECT pg_advisory_unlock(:k1, :k2)"), {"k1": k1, "k2": k2})
        except Exception as e:
            logger.warning("Failed to release sync advisory lock for org %s source %s: %s",
                            self.org_id, self.source, e)

    async def run_full_sync(
        self,
        entity_types: Optional[list] = None,
        updated_since: Optional[datetime] = None,
    ):
        """
        Execute a full or partial sync.
        entity_types: list of types to sync, e.g. ["accounts","customers","invoices"]
                      None = sync all.
        updated_since: if given, used as the watermark for every entity type in
                       this run (overrides the per-entity SyncCheckpoint watermark --
                       e.g. a webhook-triggered delta-sync for a known changed window).
                       If None (the common case), each entity type computes its own
                       watermark from SyncCheckpoint.last_success_at minus the
                       configured overlap window.

        Returns a SyncRun row, or a SyncSkipped stand-in if another run currently
        holds the cross-run lock for this (org, source).
        """
        if not self._acquire_lock():
            logger.info("Sync skipped for org %s source %s: lock held by another run",
                        self.org_id, self.source)
            return SyncSkipped("locked")

        try:
            # סדר-עדיפות (ממצא 25/08/2026, בדיקה חיה על אליהב כהן): המסמכים
            # הפיננסיים קודמים ל-accounts/vendors. כשמכסת-הדקה נגמרת
            # באמצע ריצה (מסלול-בדיקות, 10/דקה), מה שנופל מחוץ למכסה
            # הוא accounts/vendors — מידע איטי-שינוי — ולא invoices/
            # bills/payments/customers שכל שאר רצף תלוי בהם.
            # _upsert_invoice/_upsert_bill סובלים contact_id=None בחן
            # (contact_backfill למטה מתקן זאת בסוף בכל מקרה) — אין תלות
            # אמיתית שדורשת customers/vendors קודם.
            all_types = [
                "invoices", "bills", "payments", "customers",
                "vendors", "accounts",
                "bank_transactions", "journal_entries",
            ]
            entity_types = ensure_open_finance_accounts(self.source, entity_types)
            types_to_sync = entity_types or all_types

            # Create SyncRun record
            sync_run = SyncRun(
                organization_id=self.org_id,
                connection_id=self.connection_id,
                source=self.source,
                sync_type="full" if not entity_types else "partial",
                entity_types=",".join(types_to_sync),
                status=SyncStatus.RUNNING,
                started_at=datetime.now(timezone.utc),
                counts={},
            )
            self.db.add(sync_run)
            self.db.commit()
            self.db.refresh(sync_run)

            counts = {}
            errors = []
            any_partial = False

            for entity_type in types_to_sync:
                try:
                    result = await self._sync_entity_type(entity_type, updated_since=updated_since)
                    counts[entity_type] = result
                    if isinstance(result, dict) and result.get("status") == "PARTIAL":
                        any_partial = True
                except Exception as e:
                    logger.error("Sync failed for %s: %s", entity_type, e)
                    errors.append({
                        "entity_type": entity_type,
                        "error": str(e),
                    })
                    counts[entity_type] = {"error": str(e)}

            # Self-heal any invoice/bill left with a null contact_id/vendor_id from
            # before fetch_customers() was fixed to derive real customers from
            # documents instead of SUMIT's incomplete get_debt_report() (2026-07-04).
            # Cheap (indexed WHERE ... IS NULL scan) and safe to run every sync.
            try:
                counts["contact_backfill"] = {
                    **self.backfill_invoice_contacts(),
                    **self.backfill_bill_vendors(),
                }
            except Exception as e:
                logger.error("Contact backfill failed: %s", e)

            # Update SyncRun
            has_errors = len(errors) > 0
            sync_run.status = SyncStatus.PARTIAL if (has_errors or any_partial) else SyncStatus.COMPLETED
            if all(isinstance(c, dict) and "error" in c for c in counts.values()):
                sync_run.status = SyncStatus.FAILED
            sync_run.finished_at = datetime.now(timezone.utc)
            sync_run.counts = counts
            if errors:
                sync_run.error_summary = f"{len(errors)} entity types had errors"
                sync_run.error_details = errors

            # Update last_synced_at on connection
            if self.connection_id:
                conn = self.db.get(IntegrationConnection, self.connection_id)
                if conn:
                    conn.last_synced_at = datetime.now(timezone.utc)

            self.db.commit()
            self.db.refresh(sync_run)

            # Mark the source-level checkpoint's watermark only for a genuinely
            # successful, unfiltered full sync -- used by the Open Finance daily
            # budget gate (cron.py) to allow at most one such sync per interval.
            # A PARTIAL/FAILED run, or an explicit entity_types/updated_since
            # subset, must not count against (or reset) that budget.
            if not entity_types and updated_since is None and sync_run.status == SyncStatus.COMPLETED:
                self._touch_source_checkpoint()

            return sync_run
        finally:
            self._release_lock()

    def backfill_invoice_contacts(self) -> dict:
        """Re-resolve contact_id for existing invoices left null because their
        real customer wasn't in the Contact table yet when the invoice was
        synced (root cause: fetch_customers() used to derive customers from
        SUMIT's incomplete get_debt_report() instead of real documents --
        fixed 2026-07-04, see sumit_connector.py). A normal re-sync doesn't
        self-heal this: _upsert_invoice's payload_hash short-circuit skips an
        invoice whose underlying SUMIT document hasn't changed, so it never
        reaches the contact_id assignment even after the Contact row exists.
        Pure local-DB repair — no SUMIT calls, safe to run repeatedly.
        """
        fixed = 0
        created = 0
        candidates = self.db.query(Invoice).filter(
            Invoice.organization_id == self.org_id,
            Invoice.source == self.source,
            Invoice.contact_id.is_(None),
        ).all()
        for inv in candidates:
            raw = inv.raw_data or {}
            cust_id = raw.get("customer_id")
            if not cust_id:
                continue
            contact = self.db.query(Contact).filter(
                Contact.organization_id == self.org_id,
                Contact.external_id == str(cust_id),
                Contact.source == self.source,
            ).first()

            # הקישור לבדו לא מספיק: כשה-Contact מעולם לא נוצר, החשבונית
            # נשארת יתומה לנצח והדוח מחזיר 0. בפרוד (05/08/2026) כך נתקעו
            # 8 מ-23 החשבוניות של org 5 — כולן נושאות customer_id **וגם**
            # customer_name, כלומר את זהות הלקוח במלואה. יוצרים את איש
            # הקשר מהמטען של החשבונית עצמה; זה נתון של SUMIT, לא ניחוש.
            # בלי שם אין מה ליצור — honest-null, לא ממציאים לקוח ממזהה.
            if not contact:
                name = (raw.get("customer_name") or "").strip()
                if not name:
                    continue
                contact = Contact(
                    organization_id=self.org_id,
                    source=self.source,
                    external_id=str(cust_id),
                    name=name,
                    contact_type="CUSTOMER",
                    raw_data={"backfilled_from_invoice_id": inv.id},
                )
                self.db.add(contact)
                self.db.flush()  # assign id
                created += 1

            inv.contact_id = contact.id
            fixed += 1
        if fixed or created:
            self.db.commit()
        return {"invoices_fixed": fixed, "contacts_created": created}

    def backfill_bill_vendors(self) -> dict:
        """Same repair as backfill_invoice_contacts, for Bill.vendor_id."""
        fixed = 0
        candidates = self.db.query(Bill).filter(
            Bill.organization_id == self.org_id,
            Bill.source == self.source,
            Bill.vendor_id.is_(None),
        ).all()
        for bill in candidates:
            vendor_id_raw = (bill.raw_data or {}).get("vendor_id") or (bill.raw_data or {}).get("customer_id")
            if not vendor_id_raw:
                continue
            vendor = self.db.query(Contact).filter(
                Contact.organization_id == self.org_id,
                Contact.external_id == str(vendor_id_raw),
                Contact.source == self.source,
            ).first()
            if vendor:
                bill.vendor_id = vendor.id
                fixed += 1
        if fixed:
            self.db.commit()
        return {"bills_fixed": fixed}

    # ---- SyncCheckpoint helpers (watermark / cursor / circuit breaker) ----

    def _get_or_create_checkpoint(self, entity_type: str) -> SyncCheckpoint:
        cp = self.db.query(SyncCheckpoint).filter(
            SyncCheckpoint.organization_id == self.org_id,
            SyncCheckpoint.source == self.source,
            SyncCheckpoint.entity_type == entity_type,
        ).first()
        if not cp:
            cp = SyncCheckpoint(
                organization_id=self.org_id, source=self.source, entity_type=entity_type,
            )
            self.db.add(cp)
            self.db.commit()
            self.db.refresh(cp)
        return cp

    def _touch_source_checkpoint(self) -> None:
        cp = self._get_or_create_checkpoint(SOURCE_CHECKPOINT_ENTITY)
        cp.last_success_at = datetime.utcnow()
        self.db.commit()

    @staticmethod
    def _circuit_is_open(cp: SyncCheckpoint) -> bool:
        return bool(cp.circuit_open_until and cp.circuit_open_until > datetime.utcnow())

    @staticmethod
    def _compute_watermark(cp: SyncCheckpoint) -> Optional[datetime]:
        if not cp.last_success_at:
            return None
        return cp.last_success_at - timedelta(days=settings.sync_overlap_days)

    def _record_entity_failure(self, cp: SyncCheckpoint, exc: BaseException) -> None:
        classification = _classify_error(exc, str(exc))
        if classification == "breaking":
            cp.consecutive_failures = (cp.consecutive_failures or 0) + 1
            cp.circuit_open_until = datetime.utcnow() + timedelta(hours=settings.sync_circuit_open_hours)
            logger.warning(
                "Circuit opened for org %s source %s entity %s until %s (failure #%s): %s",
                self.org_id, self.source, cp.entity_type, cp.circuit_open_until,
                cp.consecutive_failures, exc,
            )
        self.db.commit()

    async def _fetch_with_retry(self, fetch_method, updated_since, cursor) -> FetchResult:
        """Call a connector fetch_* method, retrying transient 5xx failures at
        most twice with jittered backoff (RSF-026). Auth/quota/IP-block ("breaking")
        and any other failure are surfaced immediately with zero retries -- SUMIT's
        hard 403 rate-limit must never be hammered (RSF-027)."""
        attempt = 0
        while True:
            try:
                result: FetchResult = await fetch_method(updated_since=updated_since, cursor=cursor)
            except Exception as exc:
                classification = _classify_error(exc, str(exc))
                if classification == "transient" and attempt < 2:
                    await self._retry_sleep(attempt, getattr(exc, "retry_after", None))
                    attempt += 1
                    continue
                raise

            if result.error:
                classification = _classify_error(None, result.error)
                if classification == "transient" and attempt < 2:
                    await self._retry_sleep(attempt, getattr(result, "retry_after", None))
                    attempt += 1
                    continue

            return result

    @staticmethod
    async def _retry_sleep(attempt: int, retry_after: Optional[float]) -> None:
        if retry_after:
            delay = float(retry_after)
        else:
            base = settings.sync_retry_base_delay_seconds
            delay = base * (2 ** attempt) + random.uniform(0, base)
        await asyncio.sleep(delay)

    async def _sync_entity_type(
        self,
        entity_type: str,
        updated_since: Optional[datetime] = None,
    ) -> dict:
        """Sync a single entity type with pagination, watermarking, a page cap,
        and circuit-breaker protection (RSF-022/023/025/026)."""
        fetch_method = {
            "accounts": self.connector.fetch_accounts,
            "customers": self.connector.fetch_customers,
            "vendors": self.connector.fetch_vendors,
            "invoices": self.connector.fetch_invoices,
            "bills": self.connector.fetch_bills,
            "payments": self.connector.fetch_payments,
            "bank_transactions": self.connector.fetch_bank_transactions,
            "journal_entries": self.connector.fetch_journal_entries,
        }.get(entity_type)

        if not fetch_method:
            return {"error": f"Unknown entity type: {entity_type}"}

        upsert_method = {
            "accounts": self._upsert_account,
            "customers": self._upsert_customer,
            "vendors": self._upsert_vendor,
            "invoices": self._upsert_invoice,
            "bills": self._upsert_bill,
            "payments": self._upsert_payment,
            "bank_transactions": self._upsert_bank_transaction,
            "journal_entries": self._upsert_journal_entry,
        }[entity_type]

        cp = self._get_or_create_checkpoint(entity_type)

        if self._circuit_is_open(cp):
            return {
                "skipped_circuit_open": True,
                "circuit_open_until": cp.circuit_open_until.isoformat(),
                "consecutive_failures": cp.consecutive_failures,
            }

        effective_since = updated_since if updated_since is not None else self._compute_watermark(cp)

        created = 0
        updated = 0
        skipped = 0
        rejected: list = []
        cursor = cp.cursor  # resume from a previous page-capped run, if any
        seen_cursors = {cursor} if cursor is not None else set()
        pages = 0
        page_capped = False
        max_pages = settings.sync_max_pages_per_entity

        try:
            while True:
                pages += 1
                if pages > max_pages:
                    page_capped = True
                    break

                result = await self._fetch_with_retry(fetch_method, effective_since, cursor)
                if result.error:
                    # The connector already logged the underlying exception; raising
                    # here routes it into run_full_sync's existing error aggregation
                    # (errors list / error_summary / SyncStatus.PARTIAL) instead of
                    # silently reporting 0 created/updated/skipped as if it succeeded.
                    raise RuntimeError(result.error)

                if result.has_more:
                    if not result.next_cursor or result.next_cursor in seen_cursors:
                        raise ValueError('Provider pagination cursor is missing or repeated; completeness review required')
                    seen_cursors.add(result.next_cursor)

                rejected.extend(getattr(result, "rejected", None) or [])
                for item in result.items:
                    action = upsert_method(item)
                    if action == "created":
                        created += 1
                    elif action == "updated":
                        updated += 1
                    else:
                        skipped += 1

                # Pair coverage overlap once per committed page, not per row.
                if entity_type == "bank_transactions":
                    from .bank_coverage import link_coverage_overlap
                    link_coverage_overlap(self.db, self.org_id)
                if entity_type in {"bank_transactions", "accounts"}:
                    from .bank_coverage import record_unattached_coverage_alert
                    record_unattached_coverage_alert(self.db, self.org_id)

                # Commit a complete page with its continuation cursor. A later
                # failure must neither lose that checkpoint nor keep half a page.
                cp.cursor = result.next_cursor if result.has_more else None
                self.db.commit()

                if not result.has_more:
                    break
                cursor = result.next_cursor
        except Exception as exc:
            self.db.rollback()
            self._record_entity_failure(cp, exc)
            raise

        # Success (a page-capped stop is not a failure -- it's an intentional,
        # resumable early exit so one entity type can't loop unbounded against a
        # live API for an entire hour).
        cp.consecutive_failures = 0
        cp.circuit_open_until = None
        if page_capped:
            cp.cursor = cursor
        else:
            cp.cursor = None
            # Rows the connector could not read are refetched next time: the
            # watermark stays where it was until a run reads every row.
            if not rejected:
                cp.last_success_at = datetime.utcnow()
        self.db.commit()

        out = {"created": created, "updated": updated, "skipped": skipped}
        if rejected:
            out["rejected"] = len(rejected)
            out["rejected_sample"] = rejected[:5]
        if page_capped:
            out["status"] = "PARTIAL"
            out["reason"] = "page_cap_exceeded"
        return out

    # ---- Upsert methods ----

    def _upsert_account(self, item: NormalizedAccount) -> str:
        existing = self.db.query(Account).filter(
            Account.organization_id == self.org_id,
            Account.external_id == item.external_id,
            Account.source == self.source,
        ).first()

        account_type_map = {
            "asset": AccountType.ASSET,
            "liability": AccountType.LIABILITY,
            "equity": AccountType.EQUITY,
            "revenue": AccountType.REVENUE,
            "expense": AccountType.EXPENSE,
            "bank": AccountType.BANK,
            "accounts_receivable": AccountType.ACCOUNTS_RECEIVABLE,
            "accounts_payable": AccountType.ACCOUNTS_PAYABLE,
        }
        acct_type = account_type_map.get(item.account_type, AccountType.ASSET)

        if existing:
            existing.name = item.name
            existing.account_type = acct_type
            # An available-only payload has no booked balance. Do not replace
            # closingBooked with None, and do not write the available figure here.
            if item.balance is not None:
                existing.balance = item.balance
            existing.currency = item.currency
            existing.balance_as_of = item.balance_as_of
            existing.raw_account_type = item.raw_account_type
            # רק דורסים כשיש ערך חדש — payload שלא כולל creditLimit (הספק לא
            # תמיד מחזיר אותו) לא אמור לאפס מסגרת ידועה שכבר נשמרה.
            if item.credit_limit is not None:
                existing.credit_limit = item.credit_limit
            if item.available_limit is not None:
                existing.available_limit = item.available_limit
            # אותו עיקרון לבעלות (חבילה H): ownerInfo לא מובטח בכל עמוד/פולינג
            # — אין לאפס מזהה בעלים ידוע כשהפעימה הנוכחית פשוט לא כללה אותו.
            if item.owner_national_id is not None:
                existing.owner_national_id = item.owner_national_id
            if item.owner_name is not None:
                existing.owner_name = item.owner_name
            if item.open_finance_connection_id is not None:
                existing.open_finance_connection_id = item.open_finance_connection_id
            if item.provider_account_number is not None:
                existing.provider_account_number = item.provider_account_number
            existing.updated_at = datetime.now(timezone.utc)
            from .bank_coverage import attach_provider_account
            attach_provider_account(self.db, existing)
            return "updated"

        account = Account(
            organization_id=self.org_id,
            external_id=item.external_id,
            source=self.source,
            name=item.name,
            account_type=acct_type,
            balance=item.balance,
            currency=item.currency,
            balance_as_of=item.balance_as_of,
            raw_account_type=item.raw_account_type,
            credit_limit=item.credit_limit,
            available_limit=item.available_limit,
            owner_national_id=item.owner_national_id,
            owner_name=item.owner_name,
            open_finance_connection_id=item.open_finance_connection_id,
            provider_account_number=item.provider_account_number,
        )
        self.db.add(account)
        from .bank_coverage import attach_provider_account
        attach_provider_account(self.db, account)
        return "created"

    def _upsert_customer(self, item: NormalizedContact) -> str:
        return self._upsert_contact(item, ContactType.CUSTOMER)

    def _upsert_vendor(self, item: NormalizedContact) -> str:
        return self._upsert_contact(item, ContactType.VENDOR)

    def _upsert_contact(self, item: NormalizedContact, default_type: ContactType) -> str:
        payload_hash = _hash_payload(item.raw_data) if item.raw_data else None

        existing = self.db.query(Contact).filter(
            Contact.organization_id == self.org_id,
            Contact.external_id == item.external_id,
            Contact.source == self.source,
        ).first()

        if existing:
            if payload_hash and existing.payload_hash == payload_hash:
                return "skipped"
            existing.name = item.name
            existing.email = item.email
            existing.phone = item.phone
            existing.tax_id = item.tax_id
            existing.address = item.address
            existing.currency = item.currency
            existing.is_active = item.is_active
            existing.raw_data = item.raw_data
            existing.payload_hash = payload_hash
            existing.updated_at = datetime.now(timezone.utc)
            return "updated"

        contact_type_map = {
            "customer": ContactType.CUSTOMER,
            "vendor": ContactType.VENDOR,
            "both": ContactType.BOTH,
        }

        contact = Contact(
            organization_id=self.org_id,
            external_id=item.external_id,
            source=self.source,
            contact_type=contact_type_map.get(item.contact_type, default_type),
            name=item.name,
            email=item.email,
            phone=item.phone,
            tax_id=item.tax_id,
            address=item.address,
            currency=item.currency,
            is_active=item.is_active,
            raw_data=item.raw_data,
            payload_hash=payload_hash,
        )
        self.db.add(contact)
        return "created"

    def _upsert_invoice(self, item: NormalizedInvoice) -> str:
        payload_hash = _hash_payload(item.raw_data) if item.raw_data else None

        existing = self.db.query(Invoice).filter(
            Invoice.organization_id == self.org_id,
            Invoice.external_id == item.external_id,
            Invoice.source == self.source,
        ).with_for_update().first()

        # Resolve contact
        contact_id = None
        if item.contact_external_id:
            contact = self.db.query(Contact).filter(
                Contact.organization_id == self.org_id,
                Contact.external_id == item.contact_external_id,
                Contact.source == self.source,
            ).first()
            if contact:
                contact_id = contact.id

        status_map = {
            "draft": InvoiceStatus.DRAFT,
            "sent": InvoiceStatus.SENT,
            "paid": InvoiceStatus.PAID,
            "partially_paid": InvoiceStatus.PARTIALLY_PAID,
            "overdue": InvoiceStatus.OVERDUE,
            "void": InvoiceStatus.VOID,
            "cancelled": InvoiceStatus.CANCELLED,
        }
        status = status_map.get(item.status, InvoiceStatus.DRAFT)

        if existing:
            from ..models import CollectionPaymentAllocation, CollectionAllocationReversal
            reviewed_paid = self.db.query(func.sum(CollectionPaymentAllocation.amount)).filter_by(
                organization_id=self.org_id, invoice_id=existing.id, status='active').scalar() or Decimal(0)
            reversed_decision = self.db.query(CollectionAllocationReversal).join(
                CollectionPaymentAllocation, CollectionPaymentAllocation.id == CollectionAllocationReversal.allocation_id).filter(
                    CollectionAllocationReversal.organization_id == self.org_id,
                    CollectionPaymentAllocation.invoice_id == existing.id).first()
            if reversed_decision and (item.paid_amount != existing.paid_amount or item.total != existing.total or item.currency != existing.currency):
                raise ValueError('Source invoice conflicts with a reviewed reversal; parity review required')
            if reviewed_paid and (item.currency != existing.currency or item.total != existing.total or
                    item.paid_amount > item.total or status in {InvoiceStatus.CANCELLED, InvoiceStatus.VOID, InvoiceStatus.DRAFT} or
                    (item.raw_data or {}).get('document_type') != 'invoice' or
                    (item.contact_external_id and contact_id != existing.contact_id)):
                raise ValueError('Source invoice conflicts with reviewed settlement; reversal review required')
            if payload_hash and existing.payload_hash == payload_hash:
                return "skipped"
            # A reviewed allocation may include receipts linked before this
            # workflow existed. Preserve the whole reviewed paid total, not
            # just the new allocation rows, until explicit reversal review.
            prior_reviewed_paid = max(existing.paid_amount or Decimal(0), reviewed_paid)
            existing.contact_id = contact_id or existing.contact_id
            existing.invoice_number = item.invoice_number or existing.invoice_number
            existing.allocation_number = item.allocation_number or existing.allocation_number
            existing.issue_date = item.issue_date
            existing.due_date = item.due_date
            existing.status = status
            existing.currency = item.currency
            existing.subtotal = item.subtotal
            existing.tax = item.tax
            existing.total = item.total
            existing.paid_amount = item.paid_amount
            existing.balance = item.balance
            if reviewed_paid:
                existing.paid_amount = max(item.paid_amount, prior_reviewed_paid)
                existing.balance = item.total - existing.paid_amount
                existing.status = InvoiceStatus.PAID if existing.balance == 0 else InvoiceStatus.PARTIALLY_PAID
            existing.line_items = item.line_items
            existing.raw_data = item.raw_data
            existing.payload_hash = payload_hash
            existing.updated_at = datetime.now(timezone.utc)
            return "updated"

        invoice = Invoice(
            organization_id=self.org_id,
            external_id=item.external_id,
            source=self.source,
            contact_id=contact_id,
            invoice_number=item.invoice_number,
            allocation_number=item.allocation_number,
            issue_date=item.issue_date,
            due_date=item.due_date,
            status=status,
            currency=item.currency,
            subtotal=item.subtotal,
            tax=item.tax,
            total=item.total,
            paid_amount=item.paid_amount,
            balance=item.balance,
            line_items=item.line_items,
            raw_data=item.raw_data,
            payload_hash=payload_hash,
        )
        self.db.add(invoice)
        return "created"

    def _upsert_bill(self, item: NormalizedBill) -> str:
        payload_hash = _hash_payload(item.raw_data) if item.raw_data else None

        existing = self.db.query(Bill).filter(
            Bill.organization_id == self.org_id,
            Bill.external_id == item.external_id,
            Bill.source == self.source,
        ).with_for_update().first()

        # Resolve vendor
        vendor_id = None
        if item.vendor_external_id:
            vendor = self.db.query(Contact).filter(
                Contact.organization_id == self.org_id,
                Contact.external_id == item.vendor_external_id,
                Contact.source == self.source,
            ).first()
            if vendor:
                vendor_id = vendor.id

        status_map = {
            "draft": BillStatus.DRAFT,
            "received": BillStatus.RECEIVED,
            "approved": BillStatus.APPROVED,
            "paid": BillStatus.PAID,
            "partially_paid": BillStatus.PARTIALLY_PAID,
            "overdue": BillStatus.OVERDUE,
            "void": BillStatus.VOID,
        }
        status = status_map.get(item.status, BillStatus.RECEIVED)

        if existing:
            reviewed = [p for p in self.db.query(Payment).filter_by(
                organization_id=self.org_id, bill_id=existing.id)
                if (p.raw_data or {}).get('source_entity_type') == 'reviewed_payable_settlement']
            if reviewed and (item.total != existing.total or item.currency != existing.currency or
                    item.paid_amount != existing.paid_amount or item.balance != existing.balance or
                    vendor_id != existing.vendor_id or status != existing.status):
                raise ValueError('Bill source changed after reviewed supplier settlement; parity review required')
            if payload_hash and existing.payload_hash == payload_hash:
                return "skipped"
            existing.vendor_id = vendor_id or existing.vendor_id
            existing.bill_number = item.bill_number or existing.bill_number
            existing.issue_date = item.issue_date
            existing.due_date = item.due_date
            existing.status = status
            existing.currency = item.currency
            existing.subtotal = item.subtotal
            existing.tax = item.tax
            existing.total = item.total
            existing.paid_amount = item.paid_amount
            existing.balance = item.balance
            existing.line_items = item.line_items
            existing.raw_data = item.raw_data
            existing.payload_hash = payload_hash
            existing.updated_at = datetime.now(timezone.utc)
            return "updated"

        bill = Bill(
            organization_id=self.org_id,
            external_id=item.external_id,
            source=self.source,
            vendor_id=vendor_id,
            bill_number=item.bill_number,
            issue_date=item.issue_date,
            due_date=item.due_date,
            status=status,
            currency=item.currency,
            subtotal=item.subtotal,
            tax=item.tax,
            total=item.total,
            paid_amount=item.paid_amount,
            balance=item.balance,
            line_items=item.line_items,
            raw_data=item.raw_data,
            payload_hash=payload_hash,
        )
        self.db.add(bill)
        return "created"

    def _upsert_payment(self, item: NormalizedPayment) -> str:
        payload_hash = _hash_payload(item.raw_data) if item.raw_data else None

        existing = self.db.query(Payment).filter(
            Payment.organization_id == self.org_id,
            Payment.external_id == item.external_id,
            Payment.source == self.source,
        ).with_for_update().first()

        # Resolve invoice/bill references
        invoice_id = None
        bill_id = None
        contact_id = None
        if item.invoice_external_id and item.bill_external_id:
            raise ValueError('A payment cannot assert both invoice and bill source identities; allocation review required')

        if item.invoice_external_id:
            inv = self.db.query(Invoice).filter(
                Invoice.organization_id == self.org_id,
                Invoice.external_id == item.invoice_external_id,
                Invoice.source == self.source,
            ).first()
            if inv:
                invoice_id = inv.id

        if item.bill_external_id:
            bill = self.db.query(Bill).filter_by(organization_id=self.org_id,
                external_id=item.bill_external_id, source=self.source).first()
            if bill:
                bill_id = bill.id

        if bill_id and self.source == 'sumit':
            reviewed = [p for p in self.db.query(Payment).filter_by(
                organization_id=self.org_id, bill_id=bill_id, source='open_finance')
                if (p.raw_data or {}).get('source_entity_type') == 'reviewed_payable_settlement']
            if reviewed and (existing is None or existing.bill_id != bill_id or item.amount != existing.amount):
                raise ValueError('Official supplier payment arrived after local settlement; explicit source parity review required')

        if item.contact_external_id:
            c = self.db.query(Contact).filter(
                Contact.organization_id == self.org_id,
                Contact.external_id == item.contact_external_id,
                Contact.source == self.source,
            ).first()
            if c:
                contact_id = c.id

        # Upgrade only an unambiguously typed legacy ID. Never merge billing
        # and document namespaces merely because their numeric IDs coincide.
        if existing is None and self.source == 'sumit' and ':' in item.external_id:
            kind, legacy_id = item.external_id.split(':', 1)
            legacy = self.db.query(Payment).filter_by(organization_id=self.org_id, source=self.source, external_id=legacy_id).first()
            if legacy and ((kind == 'receipt' and legacy.method == 'receipt') or
                           (kind == 'billing' and legacy.method != 'receipt' and (legacy.raw_data or {}).get('payment_id'))):
                existing = legacy
                existing.external_id = item.external_id
        if existing:
            from ..models import CollectionPaymentAllocation
            allocation = self.db.query(CollectionPaymentAllocation).filter_by(
                organization_id=self.org_id, payment_id=existing.id).first()
            if allocation and (item.amount != existing.amount or item.currency != allocation.currency or
                               item.method != 'receipt' or str((item.raw_data or {}).get('document_id') or '') != allocation.document_external_id or
                               (item.raw_data or {}).get('document_type') != 'receipt' or
                               (item.raw_data or {}).get('status') not in {'open', 'closed', 'paid'} or
                               (item.contact_external_id and contact_id != existing.contact_id)):
                raise ValueError('Payment source changed after reviewed allocation; reversal review required')
            if invoice_id and existing.invoice_id not in {None, invoice_id}:
                raise ValueError('Provider invoice link conflicts with an existing allocation')
            if bill_id and (existing.invoice_id or existing.bill_id not in {None, bill_id} or allocation):
                raise ValueError('Provider bill link conflicts with an existing allocation')
            if invoice_id and existing.bill_id:
                raise ValueError('Provider invoice link conflicts with an existing bill allocation')
            if invoice_id and allocation:
                if self.db.query(CollectionPaymentAllocation).filter(
                    CollectionPaymentAllocation.organization_id == self.org_id,
                    CollectionPaymentAllocation.payment_id == existing.id,
                    CollectionPaymentAllocation.status == 'active',
                    CollectionPaymentAllocation.invoice_id != invoice_id).first():
                    raise ValueError('Provider invoice link conflicts with reviewed split allocations')
            if invoice_id:
                existing.invoice_id = invoice_id
            if bill_id:
                existing.bill_id = bill_id
            if contact_id:
                existing.contact_id = contact_id
            if payload_hash and existing.payload_hash == payload_hash:
                return "skipped"
            existing.payment_date = item.payment_date or existing.payment_date
            existing.amount = item.amount
            existing.currency = item.currency
            existing.method = item.method
            existing.reference = item.reference
            existing.raw_data = item.raw_data
            existing.payload_hash = payload_hash
            return "updated"

        payment = Payment(
            organization_id=self.org_id,
            external_id=item.external_id,
            source=self.source,
            invoice_id=invoice_id,
            bill_id=bill_id,
            contact_id=contact_id,
            payment_date=item.payment_date,
            amount=item.amount,
            currency=item.currency,
            method=item.method,
            reference=item.reference,
            raw_data=item.raw_data,
            payload_hash=payload_hash,
        )
        self.db.add(payment)
        return "created"

    def _upsert_bank_transaction(self, item: NormalizedBankTransaction) -> str:
        payload_hash = _hash_payload(item.raw_data) if item.raw_data else None

        existing = self.db.query(BankTransaction).filter(
            BankTransaction.organization_id == self.org_id,
            BankTransaction.external_id == item.external_id,
            BankTransaction.source == self.source,
        ).with_for_update().first()

        account_id = None
        if item.account_external_id:
            acct = self.db.query(Account).filter_by(organization_id=self.org_id,
                external_id=item.account_external_id, source=self.source).first()
            if acct:
                account_id = acct.id

        if existing:
            from ..models import CollectionPaymentAllocation
            allocation = self.db.query(CollectionPaymentAllocation).filter_by(
                organization_id=self.org_id, bank_transaction_id=existing.id).first()
            reviewed_payable = any(any(e.get('bank_transaction_id') == existing.id
                for e in (p.raw_data or {}).get('settlements', [])) for p in
                self.db.query(Payment).filter_by(organization_id=self.org_id, source='open_finance'))
            if reviewed_payable and (item.amount != existing.amount or item.currency != existing.currency or
                    item.transaction_date != existing.transaction_date or (item.raw_data or {}).get('status') != 'BOOKED'):
                raise ValueError('Bank source changed after reviewed supplier settlement; parity review required')
            if allocation and (item.amount != existing.amount or item.currency != allocation.currency or
                               (item.raw_data or {}).get('status') != 'BOOKED'):
                raise ValueError('Bank source changed after reviewed allocation; reversal review required')
            if item.account_external_id and existing.account_id and existing.account_id != account_id:
                raise ValueError('Bank source account changed; explicit relationship review required')
            if account_id:
                existing.account_id = account_id
            if payload_hash and existing.payload_hash == payload_hash:
                return "skipped"
            existing.transaction_date = item.transaction_date or existing.transaction_date
            existing.description = item.description
            existing.amount = item.amount
            existing.currency = item.currency
            existing.raw_data = item.raw_data
            existing.payload_hash = payload_hash
            from .bank_coverage import content_fingerprint
            if existing.transaction_date is not None:
                existing.content_fingerprint = content_fingerprint(
                    existing.transaction_date, existing.amount, existing.description,
                )
            self._supersede_pending_twins(existing)
            return "updated"

        from .bank_coverage import content_fingerprint
        fingerprint = None
        if item.transaction_date is not None:
            fingerprint = content_fingerprint(item.transaction_date, item.amount, item.description)
        bank_tx = BankTransaction(
            organization_id=self.org_id,
            external_id=item.external_id,
            source=self.source,
            account_id=account_id,
            transaction_date=item.transaction_date,
            description=item.description,
            amount=item.amount,
            currency=item.currency,
            raw_data=item.raw_data,
            payload_hash=payload_hash,
            content_fingerprint=fingerprint,
            is_provisional=(self.source == "open_finance"),
        )
        self.db.add(bank_tx)
        self._supersede_pending_twins(bank_tx)
        return "created"

    def _supersede_pending_twins(self, row: BankTransaction) -> None:
        """BOOKED supersedes its PENDING twin (same entryReference and amount).

        Only rows this sync wrote are touched. Existing PENDING rows that no
        sync revisits stay as they are until a reviewed cleanup.
        """
        if self.source != "open_finance":
            return
        from .bank_status import (
            BOOKED, PENDING, bank_status, supersede_by_booked_twin, supersede_pending,
        )
        status = bank_status(row)
        if status not in (BOOKED, PENDING):
            return
        self.db.flush()
        if status == BOOKED:
            supersede_pending(self.db, row)
        else:
            supersede_by_booked_twin(self.db, row)

    def _upsert_journal_entry(self, item: NormalizedJournalEntry) -> str:
        payload_hash = _hash_payload(item.raw_data) if item.raw_data else None

        existing = self.db.query(JournalEntry).filter(
            JournalEntry.organization_id == self.org_id,
            JournalEntry.external_id == item.external_id,
            JournalEntry.source == self.source,
        ).first()

        if existing:
            if payload_hash and existing.payload_hash == payload_hash:
                return "skipped"
            existing.entry_date = item.entry_date or existing.entry_date
            existing.memo = item.memo
            existing.lines = item.lines
            existing.raw_data = item.raw_data
            existing.payload_hash = payload_hash
            return "updated"

        entry = JournalEntry(
            organization_id=self.org_id,
            external_id=item.external_id,
            source=self.source,
            entry_date=item.entry_date,
            memo=item.memo,
            lines=item.lines,
            raw_data=item.raw_data,
            payload_hash=payload_hash,
        )
        self.db.add(entry)
        return "created"


def _assert_provider_access(db: Session, org, preferred_source: Optional[str]) -> None:
    """Import-only tenants stay dark. Hybrid tenants may sync one Open Finance feed.

    SUMIT and every other provider stay blocked while provider_calls_allowed
    is false. The nightly Open Finance job passes preferred_source explicitly,
    so this is the gate it has to clear — the 20h interval and the two-attempt
    budget still run before a connector is built.
    """
    settings = org.settings or {}
    if settings.get("provider_calls_allowed") is not False:
        return
    if settings.get("mode") == "hybrid" and preferred_source in (None, "open_finance"):
        active = db.query(IntegrationConnection).filter_by(
            organization_id=org.id, status="active",
        ).all()
        if len(active) == 1 and active[0].source == "open_finance":
            return
        raise ValueError("Hybrid organizations require exactly one active Open Finance connection")
    raise ValueError("Provider access is disabled for this import-only organization")


def get_connection_configuration(db: Session, organization_id: int, preferred_source: Optional[str] = None):
    """Resolve saved org connection configuration without opening a provider client.

    Credentials are for internal services only; never serialize them in actions.
    """
    from ..models import Organization

    org = db.get(Organization, organization_id)
    if not org:
        raise ValueError(f"Organization {organization_id} not found")
    _assert_provider_access(db, org, preferred_source)

    # Check IntegrationConnection first
    conn_query = db.query(IntegrationConnection).filter(
        IntegrationConnection.organization_id == organization_id,
        IntegrationConnection.status == "active",
    )
    if preferred_source:
        conn_query = conn_query.filter(IntegrationConnection.source == preferred_source)
    # Deterministic pick when several sources are active and no preference
    # was given: oldest connection wins instead of arbitrary DB order.
    conn = conn_query.order_by(IntegrationConnection.id).first()

    if conn:
        source = conn.source
        creds = decrypt_credentials(conn.credentials_encrypted)
    else:
        # Fall back to org-level credentials
        source = preferred_source or (org.integration_type.value if org.integration_type else "manual")
        explicit = db.query(IntegrationConnection).filter_by(organization_id=organization_id, source=source).first()
        if explicit is not None and explicit.status != 'active':
            raise ValueError('Integration connection is inactive; explicit owner configuration is required')
        creds = org.api_credentials or {}

    return conn, source, creds


def ensure_open_finance_accounts(source: str, entity_types: list[str] | None) -> list[str] | None:
    """A cash-position refresh must write balances, not only transactions.

    ``checking_snapshot`` reads ``Account.balance`` and ``balance_as_of``, which
    ``_upsert_account`` sets from ``fetch_accounts``. A run that asks only for
    ``bank_transactions`` leaves the stored balance unchanged. For Open Finance,
    ``accounts`` is inserted before ``bank_transactions``. SUMIT is unchanged.
    ``None`` still means a full sync.
    """
    if source != "open_finance" or not entity_types:
        return entity_types
    types = [item.strip() for item in entity_types if item and item.strip()]
    if "bank_transactions" in types and "accounts" not in types:
        types.insert(types.index("bank_transactions"), "accounts")
    return types


def _sumit_connector(db: Session, organization_id: int):
    """This org's SUMIT client. Env credentials only when the org is allowlisted."""
    from ..models import IntegrationConnection
    from .data_sync_service import SumitNotConfiguredError
    from .sumit_connector import SumitConnector
    from .sumit_credentials import MISSING_HE, resolve_sumit_credentials

    resolved = resolve_sumit_credentials(db, organization_id)
    if resolved is None or not resolved.get("api_key"):
        raise SumitNotConfiguredError(MISSING_HE)
    conn = (
        db.query(IntegrationConnection)
        .filter_by(organization_id=organization_id, source="sumit")
        .order_by(IntegrationConnection.id)
        .first()
    )
    connector = SumitConnector(
        api_key=resolved["api_key"],
        company_id=resolved.get("company_id"),
        organization_id=organization_id,
    )
    return connector, conn.id if conn else None, "sumit"


def get_connector_for_org(
    db: Session,
    organization_id: int,
    preferred_source: Optional[str] = None,
) -> tuple:
    """
    Factory: returns (connector, connection_id, source) for the org's active integration.
    """
    if preferred_source == "sumit":
        # Provider-access gate BEFORE any credential lookup: an import-only org
        # must get the import-only refusal, not a credentials error.
        from ..models import Organization
        gate_org = db.get(Organization, organization_id)
        if not gate_org:
            raise ValueError(f"Organization {organization_id} not found")
        _assert_provider_access(db, gate_org, preferred_source)
        return _sumit_connector(db, organization_id)
    conn, source, creds = get_connection_configuration(db, organization_id, preferred_source)

    # Open Finance user_id still falls back to env only for organization 1.
    # SUMIT env credentials are resolved in _sumit_connector (allowlist only).
    of_user_env = organization_id == 1

    if source == "sumit":
        return _sumit_connector(db, organization_id)

    if source == "open_finance":
        from .open_finance_connector import OpenFinanceConnector
        from ..config import settings

        # Platform client_id/client_secret are shared across every org and may
        # fall back to env for ANY org; user_id is per-org and only falls back
        # to env for org 1 (the original pilot) — see open_finance_onboarding.py.
        client_id = creds.get("client_id") or settings.open_finance_client_id
        client_secret = creds.get("client_secret") or settings.open_finance_client_secret
        user_id = creds.get("user_id") or (settings.open_finance_user_id if of_user_env else None)
        api_base_url = creds.get("api_base_url") or settings.open_finance_api_base_url
        oauth_url = creds.get("oauth_url") or settings.open_finance_oauth_url

        missing = [
            name for name, value in {
                "OPEN_FINANCE_CLIENT_ID": client_id,
                "OPEN_FINANCE_CLIENT_SECRET": client_secret,
                "OPEN_FINANCE_USER_ID": user_id,
            }.items()
            if not value
        ]
        if missing:
            raise ValueError(f"Open Finance credentials not configured: {', '.join(missing)}")

        from ..api.routes.open_finance import _has_shared_of_identity
        if not creds.get('connection_id') and _has_shared_of_identity(db, organization_id):
            raise ValueError('Shared provider identity requires an explicit bank connection scope before sync')
        connector = OpenFinanceConnector(
            client_id=client_id,
            client_secret=client_secret,
            user_id=user_id,
            api_base_url=api_base_url,
            oauth_url=oauth_url,
            # Optional per-org bank-connection scope: several orgs can share one
            # Financy user; without this, one org's sync ingests another's bank.
            connection_id=creds.get("connection_id"),
            provider_product=(conn.config or {}).get('provider_product', 'unverified') if conn else 'unverified',
            provider_plan=(conn.config or {}).get('provider_plan') if conn else None,
        )
        return connector, conn.id if conn else None, source

    raise ValueError(f"No connector available for source: {source}")
