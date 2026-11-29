# Rezef — analysis / dashboards / AI assistant (Moshko) / knowledge base / skills: what works, what is broken or shallow, what is missing

Scope and method. Read-only code reading of `main` at commit `e961c65` (2026-10-30) in the scratchpad checkout `rezef-main`. Nothing was run, no provider or production call was made. All `file:line` references are relative to that checkout root. "Verified" = I read the code/doc line cited. "Doc claim" = a statement in a repo document that I did not independently reproduce. Client names and client figures are deliberately omitted.

Two framing facts that colour everything below:

- `main` is at 2026-10-30. A branch `origin/feat/bdo-demo-p0` (16 commits ahead of main, 0 behind, last commit 2026-11-04, described in its own `DEMO_SUMMARY.md` as "draft PR #104. Not merged") fixes a list of demo-blocking defects that are therefore still present on `main` (`git rev-list --left-right --count origin/main...origin/feat/bdo-demo-p0` → `0 16`).
- The system has two data planes. The live one is `Invoice / Bill / Expense / BankTransaction / JournalEntry` written by `sync_engine.py` (`src/cfo/services/sync_engine.py:796,877,995,1066,1123`). The legacy one is `Account / Transaction`; code comments call `Transaction` "the frozen pipeline… no live code writes to it since the move to SyncEngine" (`src/cfo/services/budget_service.py:596-600`) and "~127 rows ₪0, frozen since 19/08/2026" (`src/cfo/services/financial_reports_service.py:444`). Several analysis screens still read the frozen plane.

---

## 1. Dashboards — every screen, the route/service behind it, and whether the data is real

### Takeaway
There are ~55 routed screens (`frontend/src/App.tsx:438-499`). The newest family — `/d/<slug>`, `/budget`, `/pnl`, `/cashflow-detail`, `/ledger`, `/daily-reports`, Command Center tiles — is org-scoped, DB-only and honest-null. The older "analysis" family — `/executive`, `/kpis`, `/ai-analytics`, `/year-comparison`, `/cashflow`, `/bank-report`, `/forecasting`, `/customers` — is where the owner's complaint is accurate: it mixes the frozen `Transaction` plane, hard-coded targets, zero-instead-of-missing rendering, and one outright stub. The fixes for most of the visible ones exist only on the unmerged `feat/bdo-demo-p0` branch.

### Cited Findings

**A. Solid (verified real, org-scoped, honest-null, no provider call)**

- `/d/<slug>` client dashboard: 8 fixed tabs — status, liquidity & liabilities, 13-week cash forecast, balance sheet, budget-vs-actual, forecast, transfer classification, budget & parameters (`frontend/src/components/ClientDashboardPage.tsx:1162-1169`). Backed by `GET /api/dashboards/{id}/view|plan|filing|period-compare|bank-pack` (`src/cfo/api/routes/client_dashboards.py:320-579`) and a 15k-line package `src/cfo/services/dashboards/` (33 modules: `cashflow_truth.py` 1512 lines, `liquidity.py` 1398, `multi_entity.py` 914, `period_compare.py` 623, `cash_forecast.py` 592, `balance_sheet.py` 535). Rules are documented: journal-vs-bank double-count rule, Z-report rule, deterministic intercompany netting, freshness thresholds (`docs/DASHBOARD_SOURCE_RULES.md:1-40`).
- `/dashboards` manager: create dashboard/workspace, entities, account assignment, share links, provider status (`frontend/src/components/DashboardsManager.tsx:81-469`; `src/cfo/api/routes/client_dashboards.py:189-299,471-538`).
- `/budget` and `/pnl`: both read one payload, `GET /api/cashflow/period` → `dashboards/period_compare.period_payload` (`frontend/src/components/BudgetDashboard.tsx:101`, `frontend/src/components/PnlPage.tsx:16`, `src/cfo/api/routes/cashflow.py:101-121`). Three columns books | bank | budget; missing shown as "חסר נכון ל-" (`docs/MASTER_EXECUTION_PLAN.md:5-7`).
- `/cashflow-detail`: `LiveCashFlowService` on `BankTransaction`, explicitly not the frozen table (`src/cfo/api/routes/cashflow.py:124-178`), plus liquidity surface from `dashboards/cashflow_liquidity.py` (`cashflow.py:181-200`).
- `/` Command Center tiles: `DashboardService.get_overview` — accrual revenue/expenses from `Invoice`/`Bill`, cash from the stored checking snapshot, `None` when no books (`src/cfo/services/dashboard_service.py:40-110,227-259,375-390`).
- `/ledger`: trial balance, journal, balance sheet from the derived ledger (`frontend/src/components/LedgerDashboard.tsx:50-54`; `src/cfo/api/routes/ledger.py:32-146`).
- `/daily-reports`, `/vat-report`, `/suppliers-missing-invoices`: cumulative P&L, AR/AP aging, VAT, PCN874, bank-expense gap (`src/cfo/api/routes/daily_reports.py:27-386`).
- `/reports`: P&L and balance sheet now come from the ledger, not `Transaction` (`src/cfo/services/financial_reports_service.py:352,435-451`); saved templates/schedules/history are DB-backed via `ReportStore`/`ReportRecord`, not in-memory (`src/cfo/services/report_builder_service.py:166-169,551-565`). The earlier "in-memory templates" problem is fixed on main.

**B. Broken or misleading on `main` (verified in code)**

- `/customers` is a stub that always renders an empty list: `queryFn: async () => { // This would need a list customers endpoint  return []; }` (`frontend/src/components/CustomerDashboard.tsx:22-27`), yet it is in the sidebar as "Customers — Customer management" (nav item at `frontend/src/App.tsx:202`, route at `App.tsx:450`).
- `/bank-report` shows margins 100× too high: backend returns `net_margin` already as a percent (`src/cfo/services/financial_reports_service.py:398`), the screen multiplies by 100 again (`frontend/src/components/BankReportDashboard.tsx:26,80`). This is the "דוח לבנק" — the artefact a firm would hand to a bank. Fixed only on the unmerged branch (`DEMO_SUMMARY.md` round 2 item 1).
- `/executive` ("8 panels"): every missing number renders as ₪0 / 0.0% — `fmt = v => ₪${Math.round(v || 0)}` (`frontend/src/components/ExecutiveDashboard.tsx:20-21,91-119`) and the service coerces with `float(x or 0)` (`src/cfo/services/executive_dashboard_service.py:55-62`). Panel sources: P&L from the ledger-backed report; fees from the frozen `Transaction` (`src/cfo/services/fees_service.py:71`); "AI opportunities" and "profitability improvement" from `AdvancedAIService`, which reads `Transaction` (`src/cfo/services/ai_analytics_service.py:360-367,714-718`); insights are computed twice per load (`executive_dashboard_service.py:99-103,113-121`). Doc claim: ~10 s load in prod and "0 instead of חסר" (`DEMO_SUMMARY.md` round 2 items 6, 8, on the unmerged branch).
- `/cashflow` (Cash Flow projections & scenarios): the screen requests three scenarios (`frontend/src/components/CFOCashFlowProjection.tsx:20-30`), but when the org has budget lines the service returns `_weeks_from_budget(...)` and ignores `scenario` (`src/cfo/services/dashboard_service.py:851-855,959`), so base/conservative/aggressive are identical. Otherwise the scenarios are fixed multipliers `ar_prob 0.65/0.85/0.95` and delays 21/7/0 days (`dashboard_service.py:859-864`). Missing opening/closing balance is rendered as 0 (`CFOCashFlowProjection.tsx:57-60`).
- `/year-comparison`: headline metrics come from the ledger P&L, but the 12-month chart comes from `_monthly_series`, which queries the frozen `Transaction` table (`src/cfo/services/financial_reports_service.py:1322-1346,1386-1397`). The two halves of one screen use different data planes.
- Command Center P&L chart vs its own tile: the tile uses accrual `Invoice.total` / `Bill.total` (`dashboard_service.py:227-259`), the 6-month chart uses `_get_month_revenue` = paid invoices only + `Transaction` income, and COGS from `Transaction` categories (`dashboard_service.py:393-450,799-803`). Same screen, two definitions of revenue. Doc claim that this is unified ("One October P&L on every screen") applies only to the unmerged branch (`DEMO_SUMMARY.md` round 1 item 1).
- `/kpis`: 18 KPIs with hard-coded `target` and `benchmark` constants (`src/cfo/services/kpi_service.py:109-312`); the UI shows them as "יעד" and colours status against them (`frontend/src/components/KPIDashboard.tsx:135,170-172,367`). Inputs are partly fixed zeros: `depreciation: 0.0`, `interest_expense: 0.0`, `customer_growth: 0.0` (`kpi_service.py:707-713`), so EBITDA margin = operating margin and interest coverage is undefined. "Balance sheet" inputs come from `balance_snapshot`, where `total_assets = current_assets`, `equity = current_assets − current_liabilities`, `total_debt = payables`, and `cash = Σ Account.balance` over all account rows (`src/cfo/services/balance_snapshot.py:18-22,49-60`) — not the ledger balance sheet. Runway is the sentinel `999` when not burning (`kpi_service.py:728`). The executive-summary budget/previous-period comparison is permanently unavailable by design (`kpi_service.py:529-548`), and the industry radar is permanently "unavailable" (`kpi_service.py:589-609`).
- `/ai-analytics`: predictions raise "requires real history that does not exist" (`ai_analytics_service.py:394-410`); recommendations raise "not activated" (`ai_analytics_service.py:412-429`); the free-text analyse box needs an OpenAI key and calls `gpt-4` (`ai_analytics_service.py:447-483`), a different vendor from Moshko; anomalies/risks/insights read `Transaction` (`ai_analytics_service.py:360,714`). Honest, but in a demo it is a mostly empty "AI" screen.
- `/forecasting`: `LiveForecastService` (open AR/AP + recurring). Doc claim: "/cashflow and /forecasting disagree… **Keep /forecasting out of the demo**" (`DEMO_SUMMARY.md` round 2 item 3, unmerged branch). `LiveForecastService` has a known failing test on main per the same doc.

**C. Shallow / cosmetic**

- Dashboard `template` (generic / restaurant / services) is validated and stored but nothing reads it to change content (`src/cfo/services/dashboards/service.py:42,55,686,830,908`; only other use is a label in `frontend/src/components/DashboardsManager.tsx:271,303`). All dashboards have the same 8 tabs; there are no configurable widgets.
- `/ledger` has no drill-down in the UI although the API has account card and contact card endpoints (`src/cfo/api/routes/ledger.py:86,98`; UI calls only three endpoints, `LedgerDashboard.tsx:50-54`).
- `/office` and `/admin-clients` recompute a full `synthesize_organization` for every client on each load (`src/cfo/services/office_service.py:343-362`; called twice in `src/cfo/api/routes/office.py:104-105`).
- Dead UI: `PaymentsDashboard.tsx` (1103 lines) and `DataSyncDashboard.tsx` (488 lines) are not imported in `App.tsx`; `/payment-requests` redirects to `/collections` (`App.tsx:490`).
- Orphan analysis API with no screen: `/api/analytics/*` revenue/expense analytics, `/api/financial/costs/*`, `/api/financial/tax/planning`, `/api/advanced/forecast/*` (`src/cfo/api/routes/analytics.py:30-373`, `financial_management.py:527-680`, `phase10_12.py:96-125`; no frontend caller found by grep).

**D. Legacy plane still wired (verified by grep of `Transaction` queries)**
`cash_flow_service.py` (49 refs), `dashboard_service.py` (48), `financial_control_service.py` (29), `cost_analysis_service.py` (20), `forecasting_service.py` (16), `financial_service.py` (16), `financial_reports_service.py` (15), `alert_engine.py` (13), `bank_statement_service.py` (12), `fees_service.py` (10), `ai_analytics_service.py` (10), `cfo_brain_service.py` (10). Remaining writers of `Transaction`: manual bank-file import and `financial_service` (`src/cfo/services/bank_statement_service.py:577`, `financial_service.py:64`); `data_sync_service` is retired (`src/cfo/api/__init__.py:21,145`).

### Inferences
- The owner's sentence "it doesn't analyse correctly" maps most directly to group B: a user who opens Executive, KPIs, AI Analytics and Year Comparison sees zeros, hard-coded targets and empty AI tabs, while the accurate screens (`/d/`, `/pnl`, `/budget`) live elsewhere in a 55-item sidebar.
- The sidebar itself is a demo risk: English and Hebrew labels mixed, six overlapping cash/forecast entries (`/cashflow`, `/cashflow-detail`, `/forecasting`, `/d/…?tab=cashforecast`, `/agreements`, Command Center chart) with different engines.
- Since production deploys from `main`, the deployed app most likely shows the group-B defects today; I did not look at production.

### Gaps
- Not examined in depth: `/bank-insights`, `/agreements`, `/inventory`, `/masav`, `/payroll`, `/collections`, `/supplier-payments`, `/of-ops`. I list them as existing, not as verified-correct.
- I did not run the test suite. `DEMO_SUMMARY.md` (unmerged branch) states main has 45 failing tests of 3,598; unverified.
- Whether the `Transaction` table is actually empty for the pilot organisations in production cannot be established from code.

---

## 2. Financial analysis depth — what exists, what a CFO/accountant would expect and is absent

### Takeaway
Cash and liquidity analysis is genuinely deep (13-week forecast, credit lines, intercompany netting, bank-vs-books gap). Classic accountant analysis is thin: ratios run on a pseudo balance sheet, no fixed assets/depreciation, no drill-down, no benchmarking, no multi-period trend pack, no product/segment profitability, no cross-client comparison.

### Cited Findings
Exists and is data-derived:
- P&L by day/week/month/quarter/year with books | bank | budget (`src/cfo/services/dashboards/period_compare.py`; `docs/MASTER_EXECUTION_PLAN.md:5-11`).
- Budget vs actual with driver lines (quantity × rate) (`src/cfo/services/dashboards/budget.py`, `plan_budget.py`, `budget_fill.py`; `docs/MASTER_EXECUTION_PLAN.md:21-23`).
- 13-week cash forecast and monthly forecast with documented rules (supplier terms, payroll on the 10th, cheque discounting as short loan) (`src/cfo/services/dashboards/cash_forecast.py`, `forecast_rules.py`; `docs/MASTER_EXECUTION_PLAN.md:42-48`); daily watch cron `/api/cron/cashflow-watch` (`vercel.json:78`).
- Cash statement by line × month grouped operating/finance/financing/internal (`src/cfo/services/dashboards/cash_statement.py:1-30`).
- Derived trial balance, balance sheet, journal, account and contact cards (`src/cfo/services/ledger_service.py`; `src/cfo/api/routes/ledger.py:75-124`); side-by-side derived vs SUMIT-portal-export balance sheet with a difference column (`docs/MASTER_EXECUTION_PLAN.md:54-58`).
- AR/AP aging, DSO trend, collection forecast (`src/cfo/services/ar_service.py`, `ar_ap_aging.py`; Moshko `get_ar_health` at `src/cfo/services/ai_chat_tools.py:1563-1580`).
- Bank-vs-books gap, suppliers missing invoices, bank anomalies, parity vs SUMIT, credit-line breach, merged into `CfoInsight` (`src/cfo/services/bank_expense_gap.py`, `bank_anomalies.py`, `parity_service.py`, `morning_cycle_service.py`).
- Multi-entity consolidation inside one `/d/` dashboard with intercompany netting (`src/cfo/services/dashboards/multi_entity.py`; `docs/DASHBOARD_SOURCE_RULES.md`).
- Deterministic calculators (payroll/tax/NI) (`src/cfo/services/calculators.py`, 581 lines).

Absent or non-functional (verified):
- Industry/peer benchmarking: `compare_to_industry` returns `available: False` (`src/cfo/services/kpi_service.py:589-609`).
- Predictive metrics and AI recommendations: both raise not-configured (`src/cfo/services/ai_analytics_service.py:394-429`).
- Product/unit profitability: `_get_all_products` returns `[]` (`src/cfo/services/cost_analysis_service.py:650-652`); cost analysis reads frozen `Transaction` (`cost_analysis_service.py:501-519,611-620,693-701`).
- Revenue by category and by region: explicitly unsupported, no schema field (`src/cfo/services/revenue_analytics.py:90,102`).
- Fixed assets, depreciation, interest as separate lines: hard-coded 0.0 in KPI inputs (`kpi_service.py:707-709`); a depreciation module exists only as `origin/wip/depreciation-module`.
- Ratio pack on real balances: ROE/ROA/debt-to-equity use `balance_snapshot` identities, not the ledger (`src/cfo/services/balance_snapshot.py:49-60`).
- KPI trend is month-to-date sampled every 30 days, not closed months (`kpi_service.py:573-576`).
- Legacy forecast engine still exposed at `/api/advanced/forecast/cash-flow`: missing opening balance becomes 0 and every period is stamped `confidence: 0.95` (`src/cfo/services/forecasting_advanced.py:28`; `src/cfo/services/forecasting_service.py:158,193`); flagged as P1 in `docs/audits/CODEX_QA_2026-07-25.md:69`.
- Form 6111 (the tax-return financial-statement schedule): appears only in KB text and `tax_service.py`, no generator screen (grep `6111` → `rezef_kb.py`, `kb_loader.py`, `tax_service.py`).
- The capability registry itself says management reporting is `partial` and that the next gate is "one canonical trial-balance-backed P&L, balance sheet and cash-flow package" (`docs/rezef_capabilities.json`, capability `management-reporting`, `next_gate`); double-entry books are `blocked` (`docs/rezef_capabilities.json`, capability `double-entry-books`).

### Inferences
- Missing versus what an audit/accounting firm expects by default: comparative statements (current vs prior period vs prior year, side by side, with common-size %), trial-balance drill-down to document, a ratios pack with definitions, working-capital cycle, break-even, customer and supplier concentration on screen, covenant tracking, cross-client benchmark ("this client's gross margin vs our other restaurants"). Pieces of several exist as orphan endpoints (concentration: `analytics.py:254`; break-even: `financial_management.py:564`) but have no screen and partly read the frozen plane.
- The strongest differentiator already built is cash/liquidity truth with freshness labels; it is under-exposed because it lives under `/d/<slug>` rather than in the main navigation.

### Gaps
- I did not verify numerical correctness of any analysis against real data (no data access by design).
- I did not read `tax_service.py` (779 lines) or `agreement_cashflow_service.py` (1095 lines) beyond grep.

---

## 3. Moshko (AI assistant) — catalogue, dashboards-by-chat, learning loop, gates, weaknesses

### Takeaway
Moshko is broad and well-governed (121 tools, approval gate on every write, policy catalogue, audit, truth labels) but is weak exactly on analysis: it runs on a small model with a 1,024-token answer cap, has no balance-sheet/KPI/ratio/comparative tools, and its dashboard "skill" only creates an empty draft.

### Cited Findings
- Catalogue: 121 tools in `TOOLS` (76 `read`, 45 `write`) (`src/cfo/services/ai_chat_tools.py:2807-4885`, counted by script). 43 are SUMIT passthroughs (`ai_chat_tools.py:4886-4905`), 3 Open Finance, 4 local (`rezef_help`, `kb_lookup`, `email_report`, `send_report`) (`ai_chat_tools.py:4906-4910`); 9 are office-tier (`office=True`), visible only to SUPER_ADMIN (`ai_chat_tools.py:24-31`).
- Analysis-type read tools that exist: `get_pnl`, `get_trial_balance`, `get_ledger_card`, `get_cashflow`, `get_cash_forecast`, `get_weekly_cashflow_forecast`, `get_budget_vs_actual(_summary)`, `get_ar_aging`, `get_ap_aging`, `get_ar_health`, `get_vat_position`, `get_bank_position`, `get_bank_reconciliation`, `get_missing_documents`, `get_cfo_insights`, `get_daily_brief`, `get_tax_estimate`, `get_credit_line_status` (names in `ai_chat_tools.py` `TOOLS`).
- Analysis-type tools that do not exist: no `get_balance_sheet`, no KPI/ratio tool, no year/period comparison tool, no customer/supplier concentration, no client-profile/company-lookup tool (grep for `kpi|ratio|year_comparison|profitab` in `ai_chat_tools.py` returns only an Excel export branch at `ai_chat_tools.py:1927-1933`).
- Dashboards via chat: `list_dashboards` lists the org's `/d/` dashboards (`ai_chat_tools.py:1514-1535`); `create_dashboard` creates a **draft** with slug/title/template/access `members|link` and tells the user that entities, account assignment, sharing and activation are done in the app, "not from the chat" (`ai_chat_tools.py:1538-1560,4438-4463`). There is no tool to add an entity, attach accounts, activate, share, or change what a dashboard shows.
- Model and limits: `ai_chat_model = "claude-haiku-4-5-20251001"` (`src/cfo/config.py:231`); `max_tokens=1024` per call (`src/cfo/services/ai_chat_service.py:695`); at most 6 tool turns and 30 history messages (`ai_chat_service.py:54,60`).
- Personas: bookkeeper, cfo (default), accountant, plus an office addendum (`src/cfo/services/ai_chat_personas.py:198-216`).
- Gates: write tools halt the turn and persist a `pending_action`; execution needs explicit confirm with an atomic claim; policy is checked at proposal and again before execution (`ai_chat_service.py:5-6,318-391,835`; `policy_action` per tool at `ai_chat_tools.py:47-50`). Truth classes VERIFIED / CALCULATED / FORECAST / UNVERIFIED (`ai_chat_tools.py:51-57`) — but only 5 tools set one explicitly; the rest default to `calculated`.
- Learning loop (manual, closed): user feedback → `MoshkoFeedback` / `MoshkoGap` queue → super-admin correction → approved `MoshkoMemory` injected into the prompt (`docs/REZEF_DEEP_PLAN_2026-08-20.md` §א.1; `src/cfo/services/moshko_feedback_service.py`; screens `/admin-moshko`, `/admin-moshko-knowledge`). Regression runner re-asks promoted questions (`src/cfo/services/moshko_regression.py`; `src/cfo/api/routes/admin.py:3059`). Feedback buttons now also exist in the global chat (`frontend/src/components/MoshkoSystemChat.tsx:208`), closing gap P1 of the deep plan.
- Memory is frozen prompt injection with a character cap (org 6,000, user 1,500), "not retrieval, no vector DB" (`src/cfo/services/moshko_memory.py:4-6,31-32`).
- Automatic learning is not wired: `moshko_reflector.py` and `moshko_curator.py` are imported by nothing in `src/` or `scripts/` except each other and their tests (grep; `moshko_curator.py:67`).
- Declared weaknesses in the repo's own docs: daily control layer was dormant, no reaper, no self-monitoring, irreversible-action contract covering 2 endpoints vs ~26 chat write tools, "3 screen families on the frozen Transaction" (`docs/REZEF_CONTROL_SWOT_2026-08-20.md` table W, rows 1-10); requests with no tool ("annual financial report") were not captured at all (`docs/REZEF_DEEP_PLAN_2026-08-20.md` §א.2). Some of these were later addressed per project notes; I did not re-verify each.
- Registry status for Moshko is `gated`, with offline-tested code and channel activation as separate claims (`docs/rezef_capabilities.json`, capability `conversational-channels`).

### Inferences
- With Haiku and 1,024 output tokens, a request like "analyse this client's Q3 versus last year and tell me what worries you" is structurally hard: the model must chain several tools within 6 turns and compress the answer into roughly 600-700 Hebrew words. This is the most likely cause of "it doesn't analyse correctly" in chat, independent of data quality.
- The tool catalogue is skewed to SUMIT operations (43 of 121) rather than analysis; for an accounting-firm demo the questions will be analytical and cross-client, which is where coverage is thinnest. Cross-client tools are also SUPER_ADMIN-only, so a firm partner with an ordinary admin role would not see them.

### Gaps
- I did not read the full system prompt text or evaluate answer quality (no model calls made).
- Production channel status (Telegram/WhatsApp) not checked.

---

## 4. Knowledge base — what exists, how it is retrieved, sizes, gaps

### Takeaway
There is a real but small professional KB (19 files, ~108 KB) plus a large SUMIT how-to corpus (~975 KB), retrieved lexically on demand by one tool. There is no tax-law corpus, no circulars or rulings, no Open Finance material in the runtime KB, no semantic retrieval, and no per-client knowledge.

### Cited Findings
- Three registered centres in `kb_loader.KB_CENTERS`: `bookkeeper_kb` (README + 00–17), `sumit_help_kb` (01–12), and `procedures` = three top-level docs (`BOOKKEEPER_ARMY_OPERATING_MODEL.md`, `REZEF_OPERATING_SYSTEM.md`, `SUMIT_BOOKS_BATCH_UNIFICATION_PLAYBOOK.md`) (`src/cfo/services/kb_loader.py:94-316`). Sizes: `docs/bookkeeper_kb` 107,726 bytes / 1,622 lines; `docs/sumit_help_kb` 975,050 bytes; operating model 131,320 bytes (`wc`).
- Packaging: exactly these paths are shipped to the serverless function (`vercel.json:10`).
- Retrieval: explicitly "No RAG, no embeddings… plain keyword search over markdown `##` sections" (`src/cfo/services/kb_loader.py:30-33`); a DB index `KbChunk` with trigram / word-prefix matching, deliberately not pgvector, falls back to files when empty (`src/cfo/services/kb_index.py:6-33,167-219`); reindex runs from a cron step (`src/cfo/api/routes/cron.py:1244-1250`).
- How Moshko uses it: on demand through the `kb_lookup` tool (`src/cfo/services/ai_chat_tools.py:1810-1826`) and `rezef_help` for "how do I" product help from `rezef_kb.py` (622 lines of topic text; `src/cfo/services/rezef_kb.py:1-25`). Nothing is stuffed into the prompt except approved memory.
- Human view: `/admin-moshko-knowledge` lists rezef topics and bookkeeper_kb documents (`src/cfo/services/moshko_knowledge.py:9-56`).
- Not in the runtime KB: Open Finance knowledge base and API reference (`kb_loader.py` contains zero `OPEN_FINANCE` references; the docs exist at `docs/OPEN_FINANCE_KNOWLEDGE_BASE.md`, 29 KB), `docs/SUMIT_KNOWLEDGE_BASE.md` (the 80-rule book, 11 KB), `docs/SUMIT_API_REFERENCE.md`.
- Law coverage is summary-level: the "external references" file is a table of 8 URLs to gov.il / Nevo / Kolzchut to consult, not ingested text (`docs/bookkeeper_kb/05-external-references.md`); a grep for section-of-ordinance citations across the KB finds one ("סעיף 47א לפקודה"). Executable tax rules live in code (`src/cfo/services/israeli_tax_rules.py`, 486 lines).
- No per-client knowledge store: the only per-org "knowledge" is `MoshkoMemory` (6,000 chars) (`src/cfo/services/moshko_memory.py:31`).

### Inferences
- Against "I want a knowledge base here": the plumbing (registry → index → tool → admin view) is sound and cheap to extend; the content is the gap. What a large firm will probe on day one — income-tax ordinance sections, VAT law and regulations, tax-authority circulars and execution instructions, accounting standards, NI rules, annual thresholds by year — is mostly absent or one paragraph deep.
- Lexical Hebrew matching without stemming will miss paraphrased questions; that is acceptable for 20 files and becomes a quality problem once a law corpus of thousands of sections is loaded.

### Gaps
- I did not assess the factual accuracy or currency of KB content (e.g. 2026 thresholds).
- Whether the `KbChunk` index is actually seeded in production is unknown.

---

## 5. "Client 360" — is there a per-client profile/dossier?

### Takeaway
No. There is a client roster with operational status (connections, sync, required actions, net VAT) and a per-client `/d/` financial dashboard, but no client profile model and no client page that puts identity, tax profile, deadlines, documents, people, history and financials in one place. The operating-model document specifies such a profile; the code does not implement it.

### Cited Findings
- `Organization` holds only: name, business_type, tax_id, phone, email, address, integration type/credentials, a free `settings` JSON, reminder/brief flags (`src/cfo/models.py`, class `Organization`, column list lines 5-47 of the class).
- Office roster = `SumitCompany` rows linking an office org to client orgs; `list_clients` returns id, name, mode, status, connections, automation, onboarding, last sync, users count (`src/cfo/services/office_service.py:219-262`); `office_rollup` adds required actions and VAT (`office_service.py:326-367`).
- Screens: `/office` columns = client, company id, connections, required actions, net VAT (`frontend/src/components/OfficeDashboard.tsx:257-263`); `/admin-clients` columns = client, file, users, connections, financial activity, work queues, P&L, bank reconciliation, sync status, last sync, actions (`frontend/src/components/AdminClientsDashboard.tsx:420-430`). No route for a single-client page exists in `App.tsx` (routes list `App.tsx:438-499`); the per-client endpoint `GET /api/office/clients/{id}/synthesis` exists (`src/cfo/api/routes/office.py:132`) but neither office screen calls it (grep `synthesis` in both components → only a comment).
- Moshko `get_client_overview` returns engine status + synthesis for a client org, office tier only (`src/cfo/services/ai_chat_tools.py:2278-2284,4721-4722`).
- The specified profile: onboarding template step 6 "tax profile: reporting track monthly/bi-monthly, PCN874 liability, advance-payment rate, expense categories and recognition %, employees yes/no, withholding obligation" (`docs/BOOKKEEPER_ARMY_OPERATING_MODEL.md:569-581`), a per-file reporting profile table (`BOOKKEEPER_ARMY_OPERATING_MODEL.md:687-697`) and a 13-metric per-file scorecard "the office dashboard shows all files as a matrix" (`BOOKKEEPER_ARMY_OPERATING_MODEL.md:607-626`). No model field for VAT frequency / advance rate / employees flag was found (grep for `vat_frequency|reporting_frequency|client_profile|fiscal_year` finds only report-computation code, no profile entity).
- Fragments that could feed a profile: `VehicleProfile`, `VehicleDeductionProfile`, `HomeOfficeProfile` models (`src/cfo/models.py` class list); `OnboardingTask` + `onboarding_service.status` (`src/cfo/services/onboarding_service.py:38-59`); morning-brief scorecard endpoint (`src/cfo/api/routes/daily_reports.py:351`); `company_registry.py` — a companies-registrar lookup by company number via data.gov.il, used only inside the OCR pipeline and duplicate gate (`src/cfo/services/company_registry.py:1-10`; callers `expense_ocr_pipeline.py:388`, `duplicate_gate.py:22`).
- Client research: the `israeli-company-lookup` and `israel-gov-api` skills are third-party agent skills in the repo (`skills-lock.json`), not connected to any runtime feature.
- End-customer side: `Contact` has name, email, phone, tax_id, withholding rate, address, bank details (`src/cfo/models.py`, class `Contact`); contact ledger card API exists (`src/cfo/api/routes/ledger.py:98`); the `/customers` screen is the stub described in §1.

### Inferences
What a "Hashavim-360-like" client page needs that does not exist (none of this is in the code):
1. A `ClientProfile` entity: legal form, company number, registrar status, VAT track and file number, withholding file, NI file, advance rate, fiscal-year end, industry code, employees flag, responsible partner / bookkeeper, engagement and fee data, key contacts, bank list.
2. A deadline calendar per client derived from that profile (VAT, advances, 102, 126/856, annual return) with status per period.
3. A document vault / evidence index per client (filed returns, approvals, signed statements).
4. A timeline: sync runs, filings, approvals, Moshko conversations, open decisions.
5. The scorecard matrix specified in the operating model, on the office screen.
6. Embedded financial snapshot (reuse `/d/` view) and comparison to peer clients.
7. External research panel: registrar data (the lookup code exists), public filings, liens/status — with source and date.
8. A notes/knowledge area per client that Moshko can read (today: 6,000 characters of memory).
- The cheapest credible first version is a read-only page assembled from data that already exists (Organization fields, roster status, onboarding status, scorecard, `/d/` view, registrar lookup), with the tax-profile fields added to `Organization.settings` JSON to avoid a migration. That is an inference about effort, not something tested.

### Gaps
- I did not look at what "Hashavim 360" actually contains (no web research was in scope); the list above is derived from the repo's own operating model and general accounting-firm practice.

---

## 6. Skills — inventory, origin, what is only on branches, what is missing

### Takeaway
Of ~72 skill folders on `main`, three are project-authored (`sumit-file-expenses`, `council`, `rezef-operator`). The Israeli-accounting skills are generic third-party packs aimed at freelancers and households, not wired to Rezef's data or services. The four daily-operations skills exist only on an unmerged branch, and the five SUMIT-Books workflow skills the owner uses locally are not in the repository at all.

### Cited Findings
Inventory on `main` (`ls .claude/skills .agents/skills`; origins from `skills-lock.json`, 27 entries: 14 `skills-il/tax-and-finance`, 8 `skills-il/accounting`, 4 `skills-il/government-services`, 1 `vercel-labs/skills`):

- Project-authored, domain/ops (3):
  - `.claude/skills/sumit-file-expenses` — files pending expense documents in the SUMIT intake queue through the browser.
  - `.claude/skills/council` — multi-model coding council routing.
  - `.agents/skills/rezef-operator` — routes agent work to the repo's canonical docs, capability contract and safety gates (`.agents/skills/rezef-operator/SKILL.md:1-60`).
- Third-party Israeli accounting/tax (in lock): `israeli-vat-reporting`, `israeli-tax-returns` (1301/1214/126/856), `israeli-tax-withholding`, `israeli-corporate-tax-strategy`, `israeli-expense-categorizer`, `israeli-bookkeeping-automation` (journal entries), `israeli-financial-reports` (P&L, balance sheet, trial balance), `israeli-annual-reports`, `israeli-bank-reconciliation` (uses the israeli-bank-scrapers library), `israeli-bank-connector`, `israeli-payroll-calculator`, `israeli-bituach-leumi`, `israeli-e-invoice`, `israeli-receipt-scanner`, `il-invoice-organizer`, `israeli-client-payment-chaser`, `israeli-freelancer-ops`, `israeli-price-quote-generator`, `israeli-payment-orchestrator`, `israeli-budget-planner` (household budgets), `gws-israeli-business-sheets`, `shekel-currency-converter`, `boi-economic-data`.
- Third-party government/data (in lock): `israeli-company-lookup`, `israel-gov-api`, `israeli-gov-form-automator`.
- Utility (in lock): `find-skills`.
- Generic engineering/UI, not in lock (≈35): `api-design`, `background-jobs`, `code-review`, `debugging`, `deployment`, `developer-docs`, `domain-modeling`, `e2e-testing`, `engineering-planning`, `observability`, `performance-and-caching`, `postgres`, `refactoring`, `secure-coding`, `software-architecture`, `sql-patterns`, `system-design`, `system-migration`, `testing`, `third-party-integrations`; UI: `app-ui`, `anti-slop`, `anti-slop-code`, `anti-slop-copy`, `anti-slop-ui`, `anti-slop-writing`, `browser-ui-qa`, `color-system`, `design-system-maintenance`, `modern-css`, `react`, `web-accessibility`, `web-performance`, `pixel-reverse-engineer`; in `.agents/skills`: `typescript-advanced-types`, `vercel-composition-patterns`, `vercel-react-best-practices`, `webapp-testing`.
- Optional external source, not vendored: KesefSkills catalogue ("375 skills in 12 packs" as of a local index dated 28.10.2026; packs are consumer-oriented: self-employed, employee, moving home, mortgage, parents…) (`docs/guides/KESEFSKILLS.md:1-30`).

Daily-operations skills (checked with `git ls-tree` on every remote branch):
- `daily-file`, `daily-bank-match`, `of-accounts-sync`, `daily-pnl-cash`: **only** on `origin/feat/simplify-f-daily-skills` (5 commits ahead of main, 0 behind; adds 4 `SKILL.md` files, a test `tests/test_repo_financial_skills.py`, and 16 lines to `rezef-operator`).
- `rezef-operator`: on `main`.
- `month-end-review`, `close-batch`, `export-to-hashavshevet`, `find-duplicate-transactions`, `sumit-books-automation`: on **no** remote branch. They are visible in the owner's local agent session as plugin skills under a `cfo:` namespace, so they exist only on the owner's machine/plugin, outside git.
- `origin/feat/rezef-skills-pass` is 50 commits behind main with nothing ahead (already merged or abandoned).

Runtime relevance:
- These skills are instructions for coding agents (Claude Code / Codex / Cursor). Moshko does not load `SKILL.md` files; its abilities are the 121 Python tools (`src/cfo/services/ai_chat_tools.py:2807`). So "skills" a firm employee can use inside the product = Moshko tools only.

Missing skills (none found on any branch by name search):
- Dashboard building/configuration (create → add entities → attach accounts → activate → share → verify) — neither an agent skill nor a Moshko tool chain (§3).
- Client onboarding per the 10-step template in the operating model.
- Client profile / client research (registrar + public data → dossier).
- Hashavshevet query/read (only importers exist: `src/cfo/services/hashavshevet_journal_importer.py`, `chart_of_accounts_importer.py`; export skill is local-only).
- Financial-statement analysis (comparative statements, ratios, commentary) bound to Rezef's ledger endpoints.
- Period close / VAT pre-filing checklist as a skill bound to `filing_verification`.
- Annual-return working papers (6111 mapping).
- Bank-pack / lender report preparation.
- Cross-client office review ("which files need attention today").

### Inferences
- "Many skills are missing" is accurate in the specific sense that almost nothing project-specific is versioned: three authored skills on main, four stranded on a branch, five living only in a local plugin. A new developer or a second machine gets none of the SUMIT-Books workflows.
- The third-party Israeli packs overlap with, and can contradict, Rezef's own executable rules (`israeli_tax_rules.py`); `rezef-operator` exists precisely to tell agents not to answer from "a generic finance skill" (`.agents/skills/rezef-operator/SKILL.md:8-10`). For a firm deployment they are noise rather than capability.

### Gaps
- I did not read the bodies of the third-party skills or validate their tax content.
- I could not inspect the local `cfo:` plugin source (outside the allowed directory); its existence is inferred from the session's skill list.

---

## 7. Declared status vs code — contradictions

### Takeaway
The capability registry is cautious and mostly honest (1 implemented, 6 partial, 4 gated, 1 blocked) but stale; older status documents overstate. The real contradiction is between "fixed" claims that live on an unmerged branch and what `main` contains.

### Cited Findings
- Registry counts and vocabulary: `implemented` 1 (daily-bookkeeping-cycle), `partial` 6, `gated` 4, `blocked` 1 (double-entry-books); "implemented" explicitly means local, not production (`docs/rezef_capabilities.json`, `status_vocabulary`).
- Registry staleness: `updated_at` is `2026-09-23`; it contains zero references to the `/d/` client dashboards, the largest October deliverable (grep count 0 for `ClientDashboard|client_dashboards|/d/`).
- `daily-bookkeeping-cycle: implemented` vs operations: the daily SUMIT sync cron was removed on 10.09 (`docs/MASTER_EXECUTION_PLAN.md:96-98`), `SUMIT_AUTOMATIC_CALLS_ENABLED` and `SUMIT_WEEKLY_PULL_ENABLED` are off, and Open Finance scheduled sync runs only for an allow-list of org ids (`docs/MASTER_EXECUTION_PLAN.md:84-87`). Six crons remain scheduled (`vercel.json:66-87`). The cycle is implemented; its inputs are switched off by owner decision.
- `docs/PRODUCT_AUDIT_AND_ROADMAP.md:37` rates "dashboards / CFO experience / KPI / alerts" as "🟢 real, ~40 dashboards wired". Contradicted by the `/customers` stub, the `/year-comparison` split plane, KPI constants and the 100× margin bug (§1B). The same document elsewhere states that 8-9 capabilities sit on the frozen plane and "are not reliable" (`PRODUCT_AUDIT_AND_ROADMAP.md:77-83`).
- `docs/PROJECT_STATUS.md` marks "Cash flow + forecast 🟢 real (forecasting_service)" and "Analytics 🟢 real"; the file is self-labelled historical (2026-06-26) (`docs/PROJECT_STATUS.md:1-8,20-32`), and `forecasting_service` reads `Transaction` (16 refs).
- `docs/MASTER_EXECUTION_PLAN.md:5-7` claims `/budget` and `/pnl` share one endpoint — **confirmed** in code (`BudgetDashboard.tsx:101`, `PnlPage.tsx:16`).
- `docs/MASTER_EXECUTION_PLAN.md` 27.10 entry: `/dashboards` screen plus Moshko `list_dashboards` / `create_dashboard` merged in #77 — **confirmed** (`ai_chat_tools.py:1514-1560`).
- "One P&L on every screen", "bank until / books until banner", "balance / limit / used / available", "missing shows חסר on executive and bank report": marked **Done** in `DEMO_SUMMARY.md` — on `origin/feat/bdo-demo-p0` only; `main` still has the old behaviour (§1B, verified lines).
- Deep-plan items since fixed on main: feedback in global chat (`MoshkoSystemChat.tsx:208`), memory cap raised to 6,000 (`moshko_memory.py:31`), report builder persistence (`report_builder_service.py:169`).

### Inferences
- The largest readiness risk is process, not code: three weeks after the demo-fix branch was written (last commit 2026-11-04; today 2026-11-26) it is still unmerged, alongside ~60 other remote branches. What the firm will see depends on which branch is deployed, and the status board does not say.

### Gaps
- I did not diff every remote branch; only the ones named above.
- Production deployment state and applied migrations are unknown to me.

---

## 8. Top ~10 demo-embarrassing defects/gaps and top ~10 quick wins

### Takeaway
Most embarrassing items are visible, verified, and already fixed on a branch or fixable by hiding a menu entry. The structural gaps (client 360, law KB, analysis depth in Moshko) cannot be closed in a week and should be presented as roadmap, not improvised.

### Cited Findings — defects/gaps, in priority order
1. **Demo fixes are not on `main`** — `feat/bdo-demo-p0` is 16 commits ahead, unmerged (git; `DEMO_SUMMARY.md` header). [verified]
2. **Bank report margins 100× too high** (`BankReportDashboard.tsx:26,80` vs `financial_reports_service.py:398`). [verified on main]
3. **Executive dashboard shows ₪0 / 0% for unknowns and reads frozen data for fees and AI panels** (`ExecutiveDashboard.tsx:20-21`; `executive_dashboard_service.py:55-62,99-121`; `fees_service.py:71`). [verified]
4. **`/customers` is an empty stub in the main menu** (`CustomerDashboard.tsx:22-27`). [verified]
5. **Different revenue/P&L numbers on different screens** — Command Center tile vs chart (`dashboard_service.py:227-259` vs `393-450,799-803`); Year Comparison header vs monthly chart (`financial_reports_service.py:1322-1346`). [verified]
6. **KPI screen judges the client against hard-coded targets with zeroed inputs and a pseudo balance sheet** (`kpi_service.py:109-312,707-713,728`; `balance_snapshot.py:49-60`). [verified]
7. **"AI Analytics" is largely empty: predictions and recommendations raise not-configured; analysis uses a second vendor key** (`ai_analytics_service.py:394-483`). [verified]
8. **Cash-flow scenarios are identical or fixed multipliers; unknown balances shown as 0** (`dashboard_service.py:851-864`; `CFOCashFlowProjection.tsx:57-60`); `/forecasting` contradicts `/cashflow` (doc claim, `DEMO_SUMMARY.md`). [verified / doc claim]
9. **No client-360 page; office screens are status tables only** (`OfficeDashboard.tsx:257-263`; no client route in `App.tsx:438-499`). [verified]
10. **Stale data feeds**: automatic SUMIT pulls off, Open Finance sync only for allow-listed orgs (`MASTER_EXECUTION_PLAN.md:84-98`); the demo doc warns both demo orgs' bank feeds are stale (`DEMO_SUMMARY.md`, "What to avoid in the demo"). [doc claim]
11. **Moshko answers capped at 1,024 tokens on Haiku, with no balance-sheet/KPI/comparison tools; dashboard creation yields an empty draft** (`ai_chat_service.py:695`; `config.py:231`; `ai_chat_tools.py:1538-1560`). [verified]
12. **Knowledge base has no law/circular corpus** (`docs/bookkeeper_kb/05-external-references.md`; `kb_loader.py:94-316`). [verified]

### Cited Findings — quick wins (each is small relative to its demo effect; effort is my estimate)
1. Review and merge `feat/bdo-demo-p0` (and decide on `feat/simplify-f-daily-skills`), then verify on a preview — closes defects 2, 3, 5 (partly), 8 (partly) per its own summary.
2. Hide from the sidebar what must not be shown: `/customers`, `/ai-analytics`, `/forecasting`, `/year-comparison`, `/kpis` until repaired — a one-file change in the nav config (`frontend/src/App.tsx:135-206`, the navigation config).
3. Fix the percent double-multiplication if the branch is not merged (`BankReportDashboard.tsx:26`).
4. Point `/customers` at the existing contacts endpoint (`src/cfo/api/routes/contacts.py`, used already by `DocumentManager.tsx:105`) or remove the route.
5. Replace `|| 0` formatters on Executive and Cash Flow with the "חסר" pattern already used in `/pnl` and `/d/` (`frontend/src/components/finance-ui.tsx`, `PeriodCompare.tsx`).
6. Move `_monthly_series` in year comparison to the same ledger source as its header (`financial_reports_service.py:1322`).
7. Raise Moshko `max_tokens` and make the model configurable per persona (`ai_chat_service.py:695`; `config.py:231`) — a cost decision for the owner.
8. Add three read tools that wrap existing services: balance sheet (`ledger_service.balance_sheet`), period comparison (`dashboards/period_compare.period_payload`), client overview for non-super-admin office managers (`ai_chat_tools.py:2278`).
9. Register the Open Finance KB and the SUMIT rule book in `kb_loader.KB_CENTERS` and `vercel.json` `includeFiles` (`kb_loader.py:94`; `vercel.json:10`) — content already written.
10. A read-only "client page" v0 assembled from existing endpoints: organisation fields, roster/onboarding status (`office_service.py:219-262,378-402`), scorecard (`daily_reports.py:351`), synthesis (`office.py:132`), registrar lookup (`company_registry.py`), and an embedded `/d/` view.
11. Commit the five local SUMIT-Books skills and the four daily skills into the repo so the firm deployment and any second operator have them.
12. Update `docs/rezef_capabilities.json` to include the `/d/` dashboards and the true branch/deploy state, so the status board matches what is demonstrated.

### Inferences
- A safe demo path on current evidence: Command Center tiles → `/d/<slug>` (status, liquidity, 13-week forecast, budget-vs-actual, balance) → `/pnl` and `/budget` → `/daily-reports` / `/vat-report` → `/ledger` → Moshko with read questions it has tools for (cash, AR/AP aging, VAT position, missing documents) → `/office` roster. Avoid Executive, KPIs, AI Analytics, Forecasting, Year Comparison, Customers and Bank Report unless the branch is merged and checked.
- "Far behind competitors on analysis tools and dashboards" is fair for the classic-analysis layer and for client 360; it is not fair for cash/liquidity truth, cost-gated provider discipline and write-approval governance, which are ahead of typical bookkeeping products. That contrast is the honest framing for a large firm.
- One week is enough for the quick wins 1-6 and 9, plausibly 8 and 10; it is not enough for a law corpus with retrieval, a real ratio/benchmark engine, or a full client-360 data model.

### Gaps
- Effort estimates are judgement, not measured.
- No competitor product was examined in this task; the repo's own competitor study covers FinBot, DOKKA and Yomanai, not Hashavim 360 (`docs/COMPETITOR_CAPABILITY_RESEARCH_2026-09-06.md:3,17-35`).
- Nothing here was checked against production screens or real client data.
