# Rezef data-ingestion and connector architecture: from "sync everything" to "query source + cache + orchestrate"

Scope and method: read-only review of the `main` checkout (HEAD `e961c65`, PR #102) at
`/private/tmp/claude-501/-Users-mymac--claude-spares-spare-YPd37R/12e2bcbe-b8c3-4cb5-945a-55c97f65740d/scratchpad/rezef-main`.
All `path:line` citations are relative to that root. Nothing was executed against SUMIT, Open Finance or production; the test suite was not run. "Verified" below means "read in the code"; it does not mean "observed in production". Client names and figures are deliberately omitted.

---

## 1. What sync paths exist today, which are live / retired / disabled, and which tables do they fill?

### Takeaway
There is one canonical ingestion engine (`SyncEngine`) that copies provider data into normalized local tables, plus one retired legacy path (`DataSyncService`) and three file-import paths that never call a provider. Scheduled SUMIT sync is already switched off in code and config; what still runs is manual/admin-triggered sync, an allowlist-only Open Finance nightly refresh, and DB-only crons. In practice the system is already "pull on explicit request, read from local DB", not "continuous sync".

### Cited Findings
- `SyncEngine` is the canonical path: tracks runs in `SyncRun`, idempotent upserts by `external_id + source`, payload hash, per-entity checkpoints — `src/cfo/services/sync_engine.py:1-8`, `:127-131`.
- Entity order and set: invoices, bills, payments, customers, vendors, accounts, bank_transactions, journal_entries — `src/cfo/services/sync_engine.py:217-221`. Upsert targets: `Account` (`:596`), `Contact` (`:674`), `Invoice` (`:722`), `Bill` (`:819`), `Payment` (`:899`), `BankTransaction` (`:1013`), `JournalEntry` (`:1104`).
- Triggers of `SyncEngine`:
  - Manual: `POST /api/sync/run` with a 15-minute cooldown — `src/cfo/api/routes/cfo_sync.py:339-375`, `:303-335`; floor in `src/cfo/config.py:308`, `:452-453`.
  - Office: `POST /api/office/clients/{client_id}/sync` and `/office/sync-all` — `src/cfo/api/routes/office.py:142`, `:156`; implementation `src/cfo/services/office_service.py:267-324`.
  - Super-admin: `POST /api/admin/control/clients/{org_id}/sync` — `src/cfo/api/routes/admin.py:1378`; docs warn it syncs every active source including SUMIT — `docs/MASTER_EXECUTION_PLAN.md` (27.10.2026 update, "אסור לרענון Open Finance בלבד").
  - Moshko tool `run_client_sync` — `src/cfo/services/ai_chat_tools.py:2287-2291`, `:4724-4739`.
  - Cron and webhooks (below).
- `vercel.json` schedules six crons: `sync-open-finance` (02:00 UTC daily), `bank-gap-scan`, `bookkeeper-morning`, `cashflow-watch`, `roster-health`, `sumit-weekly-pull` (Sunday 03:00 UTC) — `vercel.json:66-91`.
- `/api/cron/sync-open-finance`: refuses unless `OPEN_FINANCE_SCHEDULED_SYNC_ENABLED` is set or an org allowlist exists; with an allowlist only those orgs run, each behind consent gate, 20h budget gate and a 2-attempts/day claim — `src/cfo/api/routes/cron.py:865-918`, `:60-61`; defaults `src/cfo/config.py:270-280` (flag `False`, 20h floor enforced at `:366-369`).
- `/api/cron/sumit-weekly-pull`: scheduled, but default off (`sumit_weekly_pull_enabled=False`); when on: one claim per ISO week, quota check with a reserve of at least 10 calls, per-org and per-key daily gates, read-only guard, and no pending-expense pull — `src/cfo/api/routes/cron.py:764-862`; `src/cfo/config.py:108-115`.
- `/api/cron/sync-sumit` and the alias `/api/cron/sync` are no longer scheduled; they answer only a platform SUPER_ADMIN and still refuse unless `SUMIT_AUTOMATIC_CALLS_ENABLED` (default `False`) — `src/cfo/api/routes/cron.py:597-660`, `:921-926`; `src/cfo/config.py:102`.
- The same "admin on demand" treatment applies to `refresh-sumit-quota`, `enrich-expenses`, `process-ocr`, `collection-reminders` — `src/cfo/api/routes/cron.py:663`, `:929`, `:997`, `:1089`.
- SUMIT webhook: `POST /api/sumit/webhooks` (shared secret) → `handle_sumit_trigger_event`, which does nothing outbound unless `sumit_automatic_calls_enabled`; durable budget of 6 webhook-driven syncs per org/source/day — `src/cfo/api/routes/sumit_webhooks.py:30-55`; `src/cfo/services/webhook_delta_sync.py:46`, `:221-263`. Open Finance webhook handler: `src/cfo/services/webhook_delta_sync.py:169-192`.
- After a SUMIT sync the cron loop also pulls pending expense drafts into `Expense` via `ExpenseFilingService.sync_pending_from_sumit` (skipped in the weekly pull) — `src/cfo/api/routes/cron.py:160-171`; `src/cfo/services/expense_filing_service.py:435-444`.
- Post-sync local computation (`run_post_sync_tasks`: payment linking, synthesis, alerts, insights) is DB-only and explicitly does not call the legacy `sync_all` — `src/cfo/services/client_automation_service.py:280-320`.
- Retired: `DataSyncService.sync_documents / sync_payments / sync_billing_transactions / sync_all` raise `LegacySyncRetiredError`; they wrote VAT-inclusive rows into the legacy `Transaction`/`Account` pipeline — `src/cfo/services/data_sync_service.py:32-48`, `:97-116`, `:436-452`. Their routes are still mounted under `/api/sync/sumit/*` — `src/cfo/api/routes/sync.py:28-184`; `src/cfo/api/__init__.py:219`. The non-retired helpers on the same class (`sync_debt_report`, `sync_income_items`, `get_vat_rate`, `get_exchange_rate`) are live SUMIT reads — `src/cfo/services/data_sync_service.py:341-434`.
- File imports with zero provider calls:
  - Import-only office client: `POST /api/office/clients/{id}/reviewed-import` writes `JournalEntry` or provisional `BankTransaction` with `source='reviewed_local_import'` — `src/cfo/api/routes/local_clients.py:35-42`; `src/cfo/services/local_client_service.py:179-245`.
  - SUMIT portal export (CSV/XLSX of P&L, balance sheet, ledger cards) → `JournalEntry` with `source='sumit_portal_export'` and empty `lines` — `src/cfo/api/routes/sumit_portal_import.py:21-42`; `src/cfo/services/sumit_portal_export.py:1-7`.
  - Hashavshevet chart and journal importers (section 4).
  - Bank statement upload `POST /api/sync/bank/import` — `src/cfo/api/routes/sync.py:198-248`; the service writes legacy `Transaction` rows — `src/cfo/services/bank_statement_service.py:577`.

### Inferences
- The owner's stated target ("stop syncing everything") is largely the operating state already: no SUMIT schedule runs by default, Open Finance refresh is allowlist-only, and every screen reads the local copy. What remains "sync-shaped" is the data model and the fact that a refresh pulls every entity type for an org rather than the slice a user asked for.
- Remaining scheduled jobs (`bank-gap-scan`, `bookkeeper-morning`, `cashflow-watch`, `roster-health`) appear DB-only: a grep of `cron.py:1184-1469` for provider-client construction returned only a "No provider" docstring. Not traced call-by-call.

### Gaps
- Actual production env flag values (`SUMIT_WEEKLY_PULL_ENABLED`, `OPEN_FINANCE_SCHEDULED_SYNC_ORG_IDS`, `SUMIT_ENVIRONMENT`) were not read; only code defaults and what the docs claim.
- Whether `bank_statement_service` also writes the modern `BankTransaction` table was not fully traced (the module defines its own `BankTransaction` object at `:321`).

---

## 2. Is there a connector/adapter abstraction, or is SUMIT hard-wired? What can each integration class read/write?

### Takeaway
A real provider interface exists (`AccountingConnector` with normalized DTOs) and both live providers implement it, but it is read-only, sync-shaped, and selected by an `if source == ...` factory. SUMIT writes and many live reads bypass it and construct `SumitIntegration` directly in roughly 30 files. There is no Hashavshevet connector; Hashavshevet exists only as offline file importers.

### Cited Findings
- `AccountingConnector` ABC: `test_connection`, `fetch_accounts`, `fetch_customers`, `fetch_vendors`, `fetch_invoices`, `fetch_bills`, `fetch_payments`, `fetch_bank_transactions`, `fetch_journal_entries`, `close`; each `fetch_*` takes `updated_since`, `cursor`, `page_size` and returns `FetchResult` — `src/cfo/services/connector_base.py:152-246`. Normalized DTOs at `:15-132`. The docstring names QuickBooks/Xero (`:3`) but no such connector exists.
- Factory `get_connector_for_org` is a hard-coded branch on `"sumit"` / `"open_finance"`, else `ValueError` — `src/cfo/services/sync_engine.py:1236-1296`. `IntegrationType` enum has SUMIT, OPEN_FINANCE, QUICKBOOKS, XERO, MANUAL — no Hashavshevet — `src/cfo/models.py:50-56`.
- `SumitConnector` (reads through `SumitIntegration`, always with a `SumitRequestLimiter`) — `src/cfo/services/sumit_connector.py:56-85`:
  - `fetch_accounts` returns five synthetic accounts; SUMIT has no chart-of-accounts API — `:145-186`.
  - `fetch_customers` derived from invoice documents; no bulk customer endpoint — `:188-237`.
  - `fetch_vendors` returns empty — `:239-247`.
  - `fetch_invoices` (document types 0/1/5/6), `fetch_bills` (15/16), `fetch_payments` (billing payments + receipts type 2) — `:290-548`.
  - `fetch_bank_transactions` and `fetch_journal_entries` return empty with no request: "SUMIT doesn't expose journal entries directly" — `:553-576`.
  - Extra pass-through methods outside the interface (list_stock, add_expense, list_documents, move_document_to_books, cancel_document, get_document_pdf, supplier details) — `:97-143`.
- `SumitIntegration` (3,452 lines) is the raw client: ~85 public async methods covering documents, books batch creation (`create_books_batch`), expenses, customers, billing/recurring, CRM entities, SMS, stock, triggers, company/office admin (`create_company`, `list_quotas`) — `src/cfo/integrations/sumit_integration.py:302` and method list from `grep "async def"`. It extends `BaseIntegration`, a two-method ABC (`test_connection`, `get_balance`) — `src/cfo/integrations/base.py:11-46`.
- `OpenFinanceConnector` implements only accounts and bank transactions; all other `fetch_*` return empty — `src/cfo/services/open_finance_connector.py:30-144`. `OpenFinanceClient` has ~99 async methods — `src/cfo/services/open_finance_client.py`.
- Direct `SumitIntegration` / `sumit_for_org` / connector construction appears in 35 files, heaviest in `api/routes/accounting.py` (26 references), `payments.py` (21), `admin.py` (18), `crm.py` (12), `communications.py` (12) — grep over `src/cfo`.
- Live pass-through routes already exist for SUMIT: `/api/accounting/documents`, `/documents/{id}`, `/reports/debt`, `/customers/{id}/debt`, `/vat-rate`, `/balance`, etc. — `src/cfo/api/routes/accounting.py:135-418`.
- The ledger module states the structural limit: "SUMIT is the system of record but its API does NOT expose journal entries / a trial balance" — `src/cfo/services/ledger_service.py:1-7`. The capability registry says the same about batch readback/close — `docs/rezef_capabilities.json` (`double-entry-books.honest_boundary`).
- Hashavshevet code (all offline, no network): `chart_of_accounts_importer.py` (CSV derived from MDB → `Account`), `hashavshevet_journal_importer.py` (CSV of `JurnalTrans` + `JurnalTransMoves` → `JournalEntry`), `openfrmt.py` (export only: INI.TXT + BKMVDATA.TXT) — see section 4.

### Inferences
- The abstraction is good enough to add a third source without touching consumers, because consumers read normalized tables keyed by `source`. It is not good enough for true pass-through: there is no query-by-period/entity read contract, no capability declaration ("this source has a real ledger" vs "documents only"), and no write contract.
- SUMIT can never be a pass-through source for books-level questions (trial balance, journal) through its API; Rezef's "books" for SUMIT orgs are a derived shadow ledger by necessity.

### Gaps
- I did not enumerate what every one of the ~85 SUMIT methods does; the list is from method names.

---

## 3. Which downstream consumers read local DB tables vs. call the provider live? What breaks if sync is turned off?

### Takeaway
Every analytical surface (ledger, P&L, balance sheet, cash flow, AR/AP aging, dashboards, forecasts, VAT/OPENFRMT/PCN874 output, morning cycle, most Moshko tools) reads local tables only. Turning sync off without a replacement feed does not error — it silently freezes or empties those surfaces. Only action-type features and a few lookup routes call providers live.

### Cited Findings
- None of these services reference a provider client (grep for `SumitIntegration|sumit_for_org|get_connector_for_org|OpenFinanceClient|_get_sumit` returns zero hits): `cash_flow_service`, `live_cash_flow_service`, `live_forecast_service`, `ar_service`, `ap_service`, `ar_ap_aging`, `dashboard_service`, `kpi_service`, `tax_service`, `daily_reports_service`, `bank_reconciliation`, `bank_expense_gap`, `morning_cycle_service`, `parity_service`, `openfrmt`, `pcn874`, `cost_analysis_service`, `revenue_watch`, `collection_service`, `forecasting_service`, and all of `services/dashboards/*`.
- Local tables each reads (occurrence counts from grep): `dashboard_service` → Transaction, Invoice, Bill, BankTransaction, Expense; `ar_service` → Invoice, Payment, Contact; `ap_service` → Payment, Bill, Contact; `live_forecast_service` → Bill, Invoice, Expense, BankTransaction; `dashboards/period_compare.py` → BankTransaction, Invoice, Expense, Bill; `openfrmt.py` → JournalEntry, Payment, Invoice, Bill.
- Derived ledger: `build_journal` loads all `Invoice`, `Bill`, `Expense`, `Payment` rows of the org plus `JournalEntry` for sources manual / payroll / `hashavshevet_mdb` — `src/cfo/services/ledger_service.py:422-492`, `:398-419`, `:59-62`. `financial_reports_service`, `budget_service`, `annual_report_service`, `dashboards/balance_sheet.py` all build on it — `src/cfo/services/financial_reports_service.py:20`, `:446-458`; `src/cfo/services/budget_service.py:606-609`; `src/cfo/services/annual_report_service.py:15`; `src/cfo/services/dashboards/balance_sheet.py:391`.
- The single period payload for P&L / budget-vs-actual / cash flow (`period_payload`) is local-only — `src/cfo/services/dashboards/period_compare.py:78`; routes `src/cfo/api/routes/cashflow.py:113-121`, `src/cfo/api/routes/client_dashboards.py:325-329`.
- Dashboard provider gate: "Reading status and creating a workspace never build a SUMIT or Open Finance client… this screen is not a second sync path" — `src/cfo/services/dashboards/provider_gate.py:1-7`.
- Freshness is first-class: per-source last sync/import time, fresh ≤3 days, aging ≤7, else stale; live feeds are aged from last successful sync, imports from last row date — `src/cfo/services/dashboards/freshness.py:1-19`, `:31-35`.
- Open Finance read routes are DB-first: `/api/open-finance/accounts` "served entirely from OUR DB… No Open Finance client is built for this route" — `src/cfo/api/routes/open_finance.py:585-602`.
- Moshko: tools are partitioned into `_SUMIT_TOOLS` (~45 names, mostly actions and a few live lookups such as `list_sumit_documents`, `get_customer_debt`), `_OPEN_FINANCE_TOOLS` (3 payment/connect actions), `_LOCAL_TOOLS`, and everything else `_REZEF_DB_TOOLS` — `src/cfo/services/ai_chat_tools.py:4886-4910`. Example DB tools: AR/AP aging via `DashboardService`, budget-vs-actual from Bill/Expense/Invoice — `:186-205`. The master plan states Moshko reads from the DB with no sync and no provider call — `docs/MASTER_EXECUTION_PLAN.md` (29.10.2026, "מושקו ו-KesefSkills").
- Legacy `Transaction`-backed consumers still exist: `cash_flow_service` (54 references), `financial_service` (22), `cost_analysis_service` (21), `forecasting_service` (17), `dashboard_service` (40), `financial_reports_service` (27). The only writer path into that table from SUMIT is retired — `src/cfo/services/data_sync_service.py:32-48`. The registry says these "cannot be promoted as current until their data plane is unified" — `docs/rezef_capabilities.json` (`management-reporting.honest_boundary`).
- Live-calling surfaces (would keep working with sync off): `/api/accounting/*` pass-through, payments, CRM, communications, document issuance, expense filing/OCR, recurring billing, payment requests, Open Finance connection/payment routes, office quota status — files listed in section 2.

### Inferences
- "What breaks" is not exceptions but staleness and honest-nulls: with no feed, P&L months show "אין נתוני ספרים", balances older than two days become "unknown", freshness badges go stale. That behaviour is already designed in, which makes a lazy-refresh model safer than it would be in a system that assumed fresh data.
- A pure federated model (no local copy at all) would require rewriting every consumer above, since they are written as SQL over normalized tables. The realistic variant is "local normalized tables become a cache with explicit freshness", not removal of the tables.

### Gaps
- I did not trace every one of the 131 Moshko tools individually; the partition is taken from the code's own sets.
- Not verified which frontend screens still call legacy `Transaction`-backed endpoints.

---

## 4. Hashavshevet: what exists, how a Hashavshevet-source-of-truth org is represented, and what is missing for a recurring feed

### Takeaway
Hashavshevet support is three one-off, operator-run pieces: a chart-of-accounts CSV importer (script only), a journal importer that reads CSVs pre-extracted from the "export to accountant" MDB (no route, no script, no UI), and a DRAFT OPENFRMT exporter. There is no HESHIN/MOVEIN parser, no BKMVDATA reader, no movein.dat writer, no MDB reader and no API client. A separate, more productized "import-only client" mode exists for file-fed orgs, but its journal stays out of the derived ledger and its P&L mapping is hard-coded for one client's chart.

### Cited Findings
- Chart importer: source tag `hashavshevet_mdb`; requires a CSV with specific columns including `mdb_source_confirmed` and a SHA-256 of the source file; classification map from Hebrew labels to `AccountType`; idempotent upsert on `Account.source_account_code` with `AccountImportChange` audit — `src/cfo/services/chart_of_accounts_importer.py:25-55`, `:158-164`, `:238-275`. Only caller: `scripts/import_hashavshevet_chart_of_accounts.py:18-19`, `:77`.
- Journal importer: reads `JurnalTrans.csv` + `JurnalTransMoves.csv` from a directory, rounds float artefacts to agorot, optional `cutoff`, marks one-sided entries; on import it **deletes all existing rows of that source for the org and re-inserts** — `src/cfo/services/hashavshevet_journal_importer.py:101-130`, `:205-264`. No route or script calls it (grep finds only tests).
- Why MDB and not MOVEIN: the MOVEIN.DAT received lacked `Movein.prm`, so the amount columns were a guess and produced a multi-million imbalance; the MDB export has explicit debit/credit tables and balances — `src/cfo/services/hashavshevet_journal_importer.py:1-18`; background in `docs/superpowers/(client intake plan)
- No MDB tooling in the repo (grep for `mdbtools|mdb-export|pyodbc|access_parser` in `src`, `scripts` returns nothing); the MDB→CSV step happens outside the app.
- Export side: `openfrmt.py` builds INI.TXT + BKMVDATA.TXT, downloadable as ZIP from `daily_reports` — `src/cfo/services/openfrmt.py:1-5`, `:114-115`; `src/cfo/api/routes/daily_reports.py:216-236`. The competitor research marks it explicitly DRAFT with unverified mappings — `docs/COMPETITOR_CAPABILITY_RESEARCH_2026-09-06.md:52` (row R6). No `movein.dat` writer exists in `src` (grep for `movein|heshin` hits only a docstring).
- Representation of a file-fed org today (two parallel mechanisms):
  1. Historical import into a SUMIT org: `JournalEntry.source='hashavshevet_mdb'` + `Account.source='hashavshevet_mdb'`, included in the derived ledger "for analysis only" with a mandatory warning that the period was already reported, and a suspense account `9999` for one-sided entries — `src/cfo/services/ledger_service.py:59-68`, `:351-395`, `:558-592`. `org_books_view` splits "imported past" from "live period" at a hard-coded default cutoff `date(2026, 6, 30)` — `src/cfo/services/org_books_view.py:25`, `:1-14`.
  2. Import-only client: `Organization(integration_type=MANUAL, settings={"mode": "import_only", "provider_calls_allowed": False, "financial_coverage": "reviewed_sources_only"})` plus a `SumitCompany` roster row keyed `local-tax:<tax_id>` — `src/cfo/services/local_client_service.py:56-97`. `provider_calls_allowed=False` blocks connector construction; `mode='hybrid'` permits exactly one Open Finance feed — `src/cfo/services/sync_engine.py:1137-1155`. UI exists in the office screen — `frontend/src/components/OfficeDashboard.tsx:48`, `:104-126`, `:203`.
- Import-only bundle contract: JSON, 1–5,000 rows per bundle, ILS only, journal rows are a single debit-account/credit-account/amount triple, idempotent by `external_id` with conflict refusal on changed content — `src/cfo/services/local_client_service.py:112-176`, `:179-245`. Module header: reviewed journals are "excluded from the derived ledger until an explicit chart mapping exists" — `:1-6`.
- P&L from imported journals: `books_pnl` reads `JournalEntry` for `("reviewed_local_import", "hashavshevet_mdb")` and maps account codes through `source_journal.line_for`, whose table is "a pilot client's tool's draft" overridable per org via `plan.journalAccountMap` — `src/cfo/services/dashboards/books_pnl.py:62`, `:357-381`; `src/cfo/services/dashboards/source_journal.py:1-22`.
- Account typing in the derived ledger is a hard-coded 11-account `CHART`; any other account code gets `type: "other"`, and `balance_sheet` only aggregates asset/liability/equity/revenue/expense — `src/cfo/services/ledger_service.py:22-35`, `:543-551`, `:786-810`; same filter in `financial_reports_service._journal_sums` — `src/cfo/services/financial_reports_service.py:1109-1125`.
- Plan-of-record status for this area: C08 "Partial / disconnected onboarding… repeated import must preserve existing accounts/history"; C09 "generic CSV is not ERP integration"; C10 "Deferred beyond active pilot: additional ERPs… no new connector without a verified need/specification" — `docs/MASTER_EXECUTION_PLAN.md:121-123`.

### Inferences
- For an imported Hashavshevet journal, the derived trial balance will list every Hashavshevet account, but the derived balance sheet and the legacy P&L will not classify them (they fall into "other"), because typing ignores the imported `Account.account_type`/`sort_code`. This follows from the code read above; I did not run it.
- Missing for a **recurring** Hashavshevet feed: (a) an upload route + UI for the journal/chart export; (b) in-app parsing of a real Hashavshevet artefact (MDB, or HESHIN/MOVEIN with `.prm`, or BKMVDATA) instead of pre-extracted CSVs; (c) incremental upsert instead of delete-and-reinsert; (d) per-org cutoff / overlap policy instead of a global constant; (e) data-driven account typing and a per-org chart→P&L mapping UI; (f) a period/"as-of" marker and freshness semantics for a file feed; (g) batch size beyond 5,000 rows / 5 MB; (h) a decision on whether imported books are "official" or "analysis only" per client — today the warning is unconditional.
- "Query Hashavshevet on demand" has no basis in the repo: there is no Hashavshevet network client of any kind. Whether the firm's Hashavshevet edition offers an API is outside what the code can answer.

### Gaps
- No evidence in the repo about a Hashavshevet API (cloud/Wizcloud/H-ERP) — not researched (web research was out of scope).
- The `cfo:export-to-hashavshevet` skill mentioned in the session is not present in `main`'s `.claude/skills` listing; the SUMIT→Hashavshevet export described in `docs/BOOKKEEPER_ARMY_OPERATING_MODEL.md:121`, `:554` is a browser procedure in the SUMIT portal, not Rezef code.

---

## 5. Multi-tenant model: db-per-tenant status, onboarding an office with many client files, and what is missing

### Takeaway
Tenancy is one shared Postgres with `organization_id` scoping. The db-per-tenant layer exists as code but is wired to three read-only services and is not loaded by the API. An "office" is an ordinary `Organization` with a roster table (`SumitCompany`) pointing at client orgs; registration is one client at a time, in SUMIT or import-only mode. Access to a client file is by `OrganizationMembership` or by a SUPER_ADMIN header override.

### Cited Findings
- `docs/DATABASE_MAP.md:101-104`: new customers are `organizations` rows scoped by `organization_id`, "not by separate physical databases".
- `tenant_routing`: "בשלב הזה השכבה אינה מפצלת דבר" — every org without a registered DSN gets the shared engine; state is process-local and must be loaded per worker — `src/cfo/services/tenant_routing.py:1-41`. `session_for` is used only by `org_snapshot`, `org_books_view`, `capability_tasks` — `src/cfo/services/org_books_view.py:38`, `src/cfo/services/org_snapshot.py:47`, `src/cfo/services/capability_tasks.py:124`. No reference to `tenant_routing` or `load_routing_from_control_plane` under `src/cfo/api`; `database.py` has no tenant logic — grep.
- ADR 0001 (status "מוצע"): "446 תלויות route עדיין נשענות על ה-session המשותף… אף cron או webhook אינו קורא ל-`session_for`" — `docs/adr/0001-control-plane-vs-tenant-tables.md:3`, `:8-11`.
- Office model: one office org manages many client files, each its own `Organization` with its own encrypted `IntegrationConnection`; `SumitCompany` is the roster link — `src/cfo/services/office_service.py:1-14`; model `src/cfo/models.py` (`SumitCompany`, "sumit_companies"). An office-level default SUMIT key can serve every file — `src/cfo/services/office_service.py:92-117`; routes `src/cfo/api/routes/office.py:54-96`.
- Office routes: settings, register client, list, rollup (aggregated required actions + VAT across files), per-client synthesis, per-client sync, sync-all — `src/cfo/api/routes/office.py:54-194`; `src/cfo/services/office_service.py:326-367`. Import-only variant: `src/cfo/api/routes/local_clients.py:19-42`. No bulk-registration route exists in either file.
- Guard against binding one tenant org to two company files — `src/cfo/services/office_service.py:128-135` (comment documents a real cross-binding incident).
- `OrganizationMembership`: one person can hold different roles in many orgs; created only by invitation or explicit bootstrap — `src/cfo/models.py:260-282`; service `src/cfo/services/membership_service.py:59-210`.
- Org switch: `X-Active-Org-Id` is honoured only for a DB-confirmed SUPER_ADMIN, mutating requests are audit-logged — `src/cfo/api/dependencies.py:168-190`. Non-super users resolve through memberships — `src/cfo/api/dependencies.py` (`resolve_access_context`, approx. `:342-436`).
- Office→file link is also an authorization primitive for dashboards and account classification — `src/cfo/services/office_access.py:12-47`.
- SUMIT budget is account-wide, not per office: "One SUMIT account, not one window per office" — `src/cfo/services/sumit_request_budget.py:197-200`.

### Inferences
- Missing for an accounting firm with dozens of files: bulk client onboarding (CSV/roster import); an office-staff role that grants access to all (or assigned) client files without making staff SUPER_ADMIN or inviting them org by org; staff↔file assignment; an office-level work queue across files (the master plan lists this as S3-01, not built — `docs/PROVIDER_COMPLETION_SPRINTS_2026-09-07.md`, sprint 3 table); physical isolation between firms (a second firm's data would sit in the same database as the existing clients).
- `office_rollup` loops `synthesize_organization` per client synchronously (`office_service.py:343-362`); with dozens of files this is an N-query page load. Performance at that scale is untested as far as the code shows.
- The roster table is named and shaped around SUMIT (`SumitCompany`, `company_id`); import-only clients are squeezed in with a synthetic `local-tax:` key. Workable, but a Hashavshevet-first firm would be living in a SUMIT-shaped model.

### Gaps
- Whether a non-super-admin office admin can open a client file's screens without a per-org membership was not traced end to end.
- Production data volumes and the current Neon plan limits were not checked.

---

## 6. SUMIT cost-control machinery, and does a query-on-demand + cache layer already exist?

### Takeaway
Cost control is enforced at the network boundary and is strict: in `live` mode the whole SUMIT account (all orgs and the office together) is hard-capped at 50 requests and 10 paid actions per month. A read-through TTL cache exists, but only for Open Finance (`OfSnapshotCache`). There is no equivalent for SUMIT reads.

### Cited Findings
- Fail-closed at request time: `_make_request` raises `SumitRequestBudgetRequired` when `request_limiter is None`, then claims the limiter; non-free endpoints additionally pass the paid-action gate — `src/cfo/integrations/sumit_integration.py:405-429`, `:776-785`.
- Default-paid classification: only `VERIFIED_FREE_ENDPOINTS` (listquotas, getdetails) are exempt; `INFERRED_FREE_ENDPOINTS` (documents list, payments list, etc.) are free only while not quarantined; an unexplained quota delta quarantines the whole inferred tier — `src/cfo/integrations/sumit_integration.py:102-158`; `src/cfo/config.py:116-122`.
- Ceilings: `LIVE_ACCOUNT_REQUEST_HARD_CAP = 50` per month for the account; test track 200 — `src/cfo/services/sumit_request_budget.py:197-245`. Config: live 50/month, 0 paid actions unless issuance is enabled, 10/day/org, 10/minute; environment defaults to `test` — `src/cfo/config.py:75-97`, clamps at `:366-422`. Paid actions hard cap 10 (live) — `src/cfo/services/sumit_quota.py:232-249`; quota measurement must be fresh (≤26h) — `:62`.
- Counters are durable DB upserts shared across instances (`ProviderRequestBudget`) — `src/cfo/services/sumit_request_budget.py:1-6`, `:274-320`.
- Job-level gates: 20h per-org sync interval, one sync run per API key per day, weekly pull with reserve — `src/cfo/api/routes/cron.py:244-300`; `src/cfo/services/sumit_request_budget.py:67-90`; `src/cfo/config.py:286`, `:108-115`. A full pull is estimated at 12 calls per org — `src/cfo/config.py:115`.
- Existing caches:
  - `of_snapshot_service.get_or_fetch`: per (org, resource) JSON payload, fresh `< max_age_hours` (default 20) served with zero provider calls; forced refresh behind a cooldown; stale row returned (tagged `stale_cache`) if the live fetch fails — `src/cfo/services/of_snapshot_service.py:1-22`, `:57-80`; model `src/cfo/models.py:1423-1437` (`OfSnapshotCache`). Used only in `src/cfo/api/routes/open_finance.py:228-234`.
  - `read_memo`: per-request memo in `Session.info`, no cross-request lifetime — `src/cfo/services/read_memo.py:1-41`.
  - `SumitConnector._type0_docs_cache`: per-sync-run instance cache to avoid one duplicate list call — `src/cfo/services/sumit_connector.py:66-72`.
  - `_SUMIT_ENVIRONMENT_CACHE`: in-process environment verification cache — `src/cfo/integrations/sumit_integration.py:100`, `:510-564`.

### Inferences
- The arithmetic decides the architecture for SUMIT: at ~12 calls per org per full pull and a 50-call monthly account cap, the account supports roughly four full pulls a month in total. On-demand querying of SUMIT per page view is impossible under the current plan; every SUMIT read must land in a durable cache with a long TTL. For SUMIT, "query on demand" can only mean "refresh a slice on explicit, confirmed request, then read the cached copy".
- `of_snapshot_service` is the closest existing template for a provider-agnostic read-through cache (TTL, forced-refresh cooldown, stale fallback, source tagging).

### Gaps
- Whether the 50/month cap reflects the firm's intended SUMIT plan or only the current "exempt" plan is a commercial question not answerable from code.
- Open Finance credit usage is not counted in Rezef at all; the provider dashboard is the only source — `docs/MASTER_EXECUTION_PLAN.md` (27.10.2026 provider rules).

---

## 7. Declared status in the docs, and where docs and code disagree

### Takeaway
The status docs are broadly honest about boundaries (books "blocked", OF "gated", SUMIT "partial"), and the October master-plan updates match the code on flags and caps. Disagreements are mostly staleness: branch/PR state, cron counts, the capability registry's wording on who may trigger admin routes, and several docstrings. The plan of record explicitly defers additional ERP connectors — the opposite of the new direction.

### Cited Findings
- Capability registry (`docs/rezef_capabilities.json`, `updated_at` 2026-09-23): `sumit-integration` partial; `open-finance-ingestion` gated; `double-entry-books` **blocked** ("Rezef currently builds a derived balanced ledger; SUMIT remains authoritative"); `management-reporting` partial; `daily-bookkeeping-cycle` implemented; the rest partial or gated.
- Master plan, 29.10.2026: budget/P&L/cash share one `GET /api/cashflow/period`; missing data is shown as missing, never 0; full SUMIT pull stays weekly or on explicit GO inside the 50-call cap; the OF scheduled-sync flag was not turned on — `docs/MASTER_EXECUTION_PLAN.md:5-11`.
- Disagreements:
  1. `docs/NEW_DEVELOPER_START_HERE.md:16` says the dev branch is `fix/rezef-stabilization-20260906`, PR #39 is a draft and not merged, and not to treat `main` as containing it. `git log` on `main` shows `c995831 Merge pull request #39` and HEAD at PR #102.
  2. `docs/NEW_DEVELOPER_START_HERE.md:19` and `docs/MASTER_EXECUTION_PLAN.md` (23.09.2026 update) speak of seven cron jobs; `vercel.json:66-91` has six, two of which (`cashflow-watch`, `sumit-weekly-pull`) were added later (`git log -- vercel.json`: `f41b53f`, `089d385`).
  3. Registry `sumit-integration.next_gate`: "No SUMIT-touching cron is scheduled." `vercel.json:87-90` schedules `/api/cron/sumit-weekly-pull` (inert while `sumit_weekly_pull_enabled=False`, `src/cfo/config.py:108`).
  4. Registry `sumit-integration.honest_boundary`: those routes "answer only an authenticated organization admin". Code: SUPER_ADMIN only, with a comment that an organization admin must not trigger them — `src/cfo/api/routes/cron.py:610-614`.
  5. Registry `updated_at` is 2026-09-23 but its text describes changes dated 2026-10-21.
  6. `docs/DATABASE_MAP.md:18-41` is a self-declared historical snapshot from 2026-06-30 (five orgs, all SUMIT, zero bank transactions); not a current inventory. Its tenancy statement (`:101-102`) matches the code, and contradicts any reading that db-per-tenant is operational.
  7. `src/cfo/services/of_snapshot_service.py:3-5` states the policy "all Open Finance data is synced into our own Postgres once daily"; current config has the scheduled sync off by default and allowlist-only — `src/cfo/config.py:270-280`.
  8. Stale docstrings: "SUMIT (hourly)" — `src/cfo/api/routes/cron.py:122-123`; "Daily: run a sync for every organization" on an unscheduled route — `:619`; canonical path given as `/api/sync` while the route is `POST /api/sync/run` — `src/cfo/services/data_sync_service.py:46-47` vs `src/cfo/api/routes/cfo_sync.py:339`; "All connectors (SUMIT, QuickBooks, Xero, etc.)" — `src/cfo/services/connector_base.py:3`.
  9. `src/cfo/services/ledger_service.py:59-62` says `hashavshevet_mdb` is the only source in `journal_entries`; the codebase now also writes `reviewed_local_import` and `sumit_portal_export` there (both deliberately outside `IMPORT_SOURCES`).
  10. `docs/MASTER_EXECUTION_PLAN.md:123` (C10) defers additional ERP connectors "beyond active pilot… no new connector without a verified need/specification"; `docs/PROVIDER_COMPLETION_SPRINTS_2026-09-07.md` (S3-05) places import/export and ERP in the last, unscheduled sprint and is itself "הצעת ספרינטים… אינה שינוי סטטוס" (`:3`).
- Pilot exit gates still open per the plan: 20 documents with official posting evidence, seven morning cycles, a triple-verified period package — `docs/PROVIDER_COMPLETION_SPRINTS_2026-09-07.md` (section "הוכחת SUMIT והפיילוט").

### Inferences
- None of the status documents describes a multi-source ("orchestrate SUMIT + Hashavshevet") mode or a firm-scale deployment as a current or next gate. A deployment next week at a Hashavshevet firm is outside the declared plan, not a step on it.

### Gaps
- I read the top ~135 lines and selected sections of the 599-line master plan, not every historical section.

---

## 8. Assessment: minimal architecture change for "source of truth stays external; Rezef queries + caches + orchestrates"

### Takeaway
Do not remove the local normalized tables; redefine them as a freshness-stamped cache fed lazily, and add Hashavshevet as a file-fed source behind the existing connector interface. The minimal change is about five focused pieces of work; the riskiest are ledger account typing for imported charts, overlap/double counting between sources, and the absence of any real-time Hashavshevet access.

### Cited Findings (verified facts the assessment rests on)
- All analytical consumers are SQL over local normalized tables keyed by `organization_id` and `source` (section 3).
- A provider interface and per-source upsert engine already exist; adding a source needs a connector class plus one factory branch — `src/cfo/services/connector_base.py:152-246`; `src/cfo/services/sync_engine.py:1236-1296`.
- A per-org "no provider calls" switch already exists and is enforced before any connector is built — `src/cfo/services/sync_engine.py:1137-1155`; `src/cfo/services/local_client_service.py:81-83`.
- A read-through TTL cache pattern exists for one provider — `src/cfo/services/of_snapshot_service.py:57-80`.
- Freshness per source is already computed and displayed — `src/cfo/services/dashboards/freshness.py:31-51`.
- SUMIT cannot serve journal/trial-balance reads and is capped at 50 requests/month account-wide in live mode — `src/cfo/services/ledger_service.py:1-7`; `src/cfo/services/sumit_request_budget.py:197-200`.
- Hashavshevet exists only as offline CSV importers with delete-and-reinsert semantics and no upload path — `src/cfo/services/hashavshevet_journal_importer.py:205-264`.
- Derived-ledger account typing is a hard-coded 11-account chart — `src/cfo/services/ledger_service.py:22-35`, `:543-551`.

### Inferences (my proposal — not verified by running anything)
Minimal change set, in dependency order:
1. **Per-org books-source declaration.** Promote `Organization.settings.mode` / `provider_calls_allowed` into an explicit "books source of truth" (`sumit_documents`, `hashavshevet_file`, `import_only`, `hybrid`) with a per-org cutoff date. Files: `src/cfo/models.py` (`IntegrationType`, settings), `src/cfo/services/sync_engine.py:1137-1296`, `src/cfo/services/org_books_view.py:25` (replace the global constant), `src/cfo/services/local_client_service.py`, `frontend/src/components/OfficeDashboard.tsx`.
2. **Hashavshevet file connector.** A `HashavshevetFileConnector(AccountingConnector)` whose `fetch_accounts` / `fetch_journal_entries` read an uploaded export, reusing the two existing parsers, registered in `get_connector_for_org`; an upload route modelled on `src/cfo/api/routes/sumit_portal_import.py`; switch `import_journal_entries` from delete-and-reinsert to the engine's idempotent `_upsert_journal_entry` (`src/cfo/services/sync_engine.py:1104`). New file plus changes in `chart_of_accounts_importer.py`, `hashavshevet_journal_importer.py`, `sync_engine.py`, `api/__init__.py`. This gives a recurring feed as "drop this month's export", which is the only recurring mode the repo can support today.
3. **Data-driven account typing and mapping.** Make `trial_balance` / `balance_sheet` / `_journal_sums` resolve account type from the org's `Account` rows (`source_account_code`, `account_type`, `sort_code`) before falling back to `CHART`; replace the single-client draft map in `source_journal.py` with per-org mapping seeded from the imported chart. Files: `src/cfo/services/ledger_service.py`, `src/cfo/services/financial_reports_service.py:1109-1125`, `src/cfo/services/dashboards/books_pnl.py`, `src/cfo/services/dashboards/source_journal.py`, `src/cfo/services/dashboards/balance_sheet.py`.
4. **Generalize the read-through cache.** Lift `of_snapshot_service.get_or_fetch` + `OfSnapshotCache` into a provider-agnostic snapshot cache keyed (org, source, resource, period), and route SUMIT's on-demand reads (`/api/accounting/documents`, debt report, the `list_sumit_documents` Moshko tool) through it. Files: `src/cfo/services/of_snapshot_service.py`, `src/cfo/models.py:1423-1437` (needs an Alembic migration, hence the Gate-0 runbook), `src/cfo/api/routes/accounting.py`, `src/cfo/services/ai_chat_tools.py`.
5. **Slice-level refresh instead of whole-org sync.** Expose `entity_types` + date window on the manual refresh (the engine already accepts `entity_types` and `updated_since`, `src/cfo/services/sync_engine.py:188-203`) so "refresh what I am looking at" costs 1–3 calls rather than ~12. Files: `src/cfo/api/routes/cfo_sync.py:339-375`, `frontend/src/components/CFOSyncDashboard.tsx`.
6. **Office scale-up (separate from the data layer but required for a firm):** bulk roster import, office-staff membership across files, per-file assignment. Files: `src/cfo/services/office_service.py`, `src/cfo/services/membership_service.py`, `src/cfo/api/routes/office.py`, `src/cfo/api/dependencies.py`.

Riskiest parts:
- **Account typing / mapping (item 3).** It touches the trial balance that P&L, balance sheet, budget and annual report all build on; a mistake silently moves amounts between sections. It is also where a Hashavshevet firm will judge correctness first.
- **Double counting across sources.** The code already documents that mixing imported journal and synced documents shows the same movement twice (`src/cfo/services/org_books_view.py:11-13`) and that the imported period was already reported to the authorities (`src/cfo/services/ledger_service.py:558-577`). With Hashavshevet as the ongoing source, the "analysis only" warning and the cutoff logic both need rethinking per client.
- **No live Hashavshevet access.** Everything above is file-fed. If the owner's expectation is real-time querying of Hashavshevet, nothing in the repo supports it and it cannot be confirmed from code that it is possible.
- **Parsing real Hashavshevet artefacts on Vercel.** The journal importer needs CSVs extracted from an MDB by an external step; there is no MDB library in the repo and serverless functions cannot shell out to system tools. HESHIN/MOVEIN parsing was previously abandoned for lack of the `.prm` layout.
- **SUMIT cap.** 50 requests/month for the whole account makes any SUMIT-backed client essentially cache-only; orchestrating "several systems" is fine for display, but refresh frequency for SUMIT files will be weekly at best under the current plan.
- **Shared database and scale.** A second firm's dozens of client files would share one Postgres with existing clients; db-per-tenant is not wired (446 route dependencies on the shared session per ADR 0001). `office_rollup` is an unbatched per-client loop.
- **Schema change in production.** Any new table/column goes through `docs/GATE0_DEPLOYMENT_RUNBOOK.md`; the master plan records a prior incident class where a mapped column deployed before its migration breaks inserts (`docs/MASTER_EXECUTION_PLAN.md`, 27.10.2026 "לקח סכימה").
- **Timeline.** The plan of record defers ERP connectors (C10) and marks Hashavshevet onboarding "partial / disconnected" (C08); the pilot exit gates are still open. One week covers, at most, items 1–2 for a handful of files with operator-prepared exports — not a firm-wide rollout.

### Gaps
- No estimate of effort was validated against the test suite (not run by instruction).
- Which Hashavshevet export the firm can produce on a schedule (MDB "export to accountant", HESHIN/MOVEIN with `.prm`, or uniform-structure BKMVDATA) is unknown; it determines which parser to build first.
- Whether the firm's clients also need bank data (Open Finance `hybrid` mode) and whether consent per client is realistic at that scale was not assessed.
