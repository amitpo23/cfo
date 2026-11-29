# Rezef — computation-method and planning-hygiene audit (read-only, code-cited)

Scope and method: read-only reading of the `main` checkout at
`/private/tmp/claude-501/-Users-mymac--claude-spares-spare-YPd37R/12e2bcbe-b8c3-4cb5-945a-55c97f65740d/scratchpad/rezef-main`
(HEAD `e961c65`, last commit 2026-10-30; audit date 2026-11-26). All paths below are relative to that root.
Nothing was executed (no app, no tests, no provider calls, no production access). Every "Cited finding" was
read in the file at the line given. Anything about runtime effect or production data is listed under
"Inferences" and marked as such. Client names, figures and account numbers are deliberately omitted; where
the code names a pilot client, it is written here as "pilot client".

---

## Q1 (Part 1). How is cash flow computed end to end, and where can one economic event be counted twice?

### Takeaway
Cash flow is a hybrid with no single engine. Actuals are direct-method (summed bank rows), but at least
three different row-selection rules feed the screens. Forecasts come from at least seven separate engines
with different inputs (bank run-rate, budget lines, manual plan JSON, open AR/AP, document totals, legacy
table). Double counting is handled by a dozen local, per-reader patches instead of one matching layer, and
several readers do not have the patch.

### Cited Findings

Actual cash (direct method from bank rows):
- `GET /api/cashflow/*` is served by five different services in one route file: `period_payload`
  (`src/cfo/api/routes/cashflow.py:115-121`), `LiveCashFlowService` (`:135,149,163,178`),
  `cashflow_liquidity_surface` (`:193`), the legacy `CashFlowService` for AR/AP aging (`:222,237`),
  the dashboards `build_view` for the weekly forecast (`:271-277`), `LiveForecastService` (`:298`) and the
  legacy `ForecastingService` (`:315,347`). The file's own comments call the legacy table "frozen"
  (`:23,74-76`).
- `LiveCashFlowService.monthly_cash_flow` sums gross inflow/outflow of bank rows per month with no
  classification (`src/cfo/services/live_cash_flow_service.py:71-117,391-404`). Rows come from
  `bank_coverage.cashflow_selection` (`:384-388`), which keeps only BOOKED Open Finance rows, excludes card
  accounts, and drops cross-source duplicates (`src/cfo/services/bank_coverage.py:798-827`).
- `period_compare._booked_rows` (the payload behind `/pnl`, `/budget`, `/cashflow` and the `/d/` tabs)
  runs its own query and filters with `counts_in_cash_flow(row)` with no card-account ids, no cross-source
  dedup and no admin-confirmed duplicate drops (`src/cfo/services/dashboards/period_compare.py:524-531`;
  compare `bank_coverage.py:811-815` and `dashboards/books.py:67-72`).
- A third row set, `books.classified_bank`, is `cashflow_row_objects` minus admin-confirmed duplicate
  pairs, then classified by rules (`src/cfo/services/dashboards/books.py:64-95`).
- Cross-source duplicate detection keys on `(transaction_date, amount)` only
  (`src/cfo/services/bank_coverage.py:770-795`). The operating contract says normalization must be by
  stable external id, "not by name/amount alone" (`docs/REZEF_OPERATING_SYSTEM.md`, section 5, step 4).
- Bank-row classification is not stored on the row. `BankTransaction.category_id` exists
  (`src/cfo/models.py:2100`) but the route docstring says it is not populated in practice
  (`src/cfo/api/routes/cashflow.py:175-176`). Decisions and rules live in a per-dashboard JSON blob
  (`plan.statusDecisions`, `plan.statusRules`; `src/cfo/services/dashboards/filing.py` docstring;
  `src/cfo/models.py:983-991` `DashboardPlan.payload = Column(JSON)`).
- "Cash balance" has one newer definition, `checking_snapshot`
  (`src/cfo/services/dashboards/liquidity.py:1335`), reused by `LiveCashFlowService`
  (`live_cash_flow_service.py:441-457`) and `DashboardService._get_cash_balance`
  (`src/cfo/services/dashboard_service.py:375-389`). A second "single source of truth" still exists:
  `compute_balance_snapshot` sums `Account.balance` for every account of the organization with no
  account-type or source filter (`src/cfo/services/balance_snapshot.py:1-22`) and is used by `KPIService`
  and `BankReportService` (`src/cfo/services/kpi_service.py:666-667`,
  `src/cfo/services/bank_report_service.py:44-45`). The `accounts` table also holds imported
  chart-of-accounts cards and loan/card liabilities (`src/cfo/models.py:550-600`).

Forecast engines (distinct code paths):
- 13-week forecast: `cash_forecast.build_entity_forecast`. Inputs: opening balance from the liquidity
  position, dated items from `plan.liquidityEvidence` (manual JSON), median loan principal, and either a
  mean run-rate of past classified bank months or, when budget rules are active, budget lines
  (`src/cfo/services/dashboards/cash_forecast.py:246-269,412-501`;
  `src/cfo/services/dashboards/forecast_rules.py` docstring). Expected income under rules "is the budget's
  revenue lines" — open customer invoices are not an input to this engine.
- A second 13-week object, `cashflow_truth.scaffold` ("canonical"), is built in the same view next to it
  (`src/cfo/services/dashboards/view_model.py:151-164`). The project's own doc states the forecast tab
  still reads the older object and "two certainties may appear side by side"
  (`docs/CASHFLOW_SOURCE_OF_TRUTH.md:11,56`).
- Monthly forecast: median of the last three P&L months or plan budget
  (`src/cfo/services/dashboards/forecast.py` docstring, `:79`).
- `LiveForecastService.monthly_forecast`: open AR/AP by due date plus a flat 90-day expense average
  (`src/cfo/services/live_forecast_service.py:1-45`).
- `FinancialReportsService.generate_cash_flow_projection`: gross document totals by document date
  (`src/cfo/services/financial_reports_service.py:557,1128-1165`).
- `DashboardService.get_cashflow_projection` (`src/cfo/services/dashboard_service.py:844`), exposed to the
  bot (`src/cfo/services/ai_chat_tools.py:1111-1112`).
- `AgreementCashFlowService` over manual `CashflowAgreement`/`CashflowEntry` JSON rows, 12 route usages
  (`src/cfo/api/routes/financial_operations.py`; `src/cfo/models.py:2319-2358`).
- Legacy `ForecastingService` / `forecasting_advanced` over the frozen `Transaction` table, still routed
  (`src/cfo/api/routes/cashflow.py:315,347`; `src/cfo/api/routes/phase10_12.py`).

Double-count handling (each is a separate local rule):
- Same SUMIT document ingested into both `bills` and `expenses`: documented in
  `tests/test_bill_expense_double_count.py:1-30` and fixed inside `build_journal` by external-id match
  (`src/cfo/services/ledger_service.py:448-484`). The same patch is repeated in
  `financial_reports_service.py:1072-1085`, `dashboards/books_pnl.py:499-507`,
  `financial_synthesis.py:287-321`, `live_forecast_service.py` (docstring "דה-דופ") and
  `dashboard_service.py`.
- Readers that sum both tables with no such patch: `dashboards/period_compare.py:574-589`,
  `financial_reports_service.py:1148-1163` (`_ledger_cash_aggregates`),
  `daily_reports_service.py:53-65`.
- Imported journal expense vs its bank payment: per-row, per-month substitution
  (`src/cfo/services/dashboards/source_journal.py:14-21`; `docs/DASHBOARD_SOURCE_RULES.md:12`).
- Z reports vs card settlements and cash deposits (`docs/DASHBOARD_SOURCE_RULES.md:15-18`).
- PENDING vs BOOKED twins and card-account detail vs the checking-account card bill
  (`src/cfo/services/bank_status.py:95-103`; `dashboards/activity_quality.py` docstring).
- Loan evidence in the plan vs live loan accounts; a "credit line" loan account mirroring the overdraft
  (`dashboards/liquidity.py` docstring; `docs/MASTER_EXECUTION_PLAN.md:74`).
- Intercompany transfers between entities of one dashboard: amount ±0.01 within N days
  (`docs/DASHBOARD_SOURCE_RULES.md:20-26`).
- Imported historical journal vs live SUMIT documents for an overlapping period: `org_books_view` warns
  that mixing "would show the same movement twice" and applies a cutoff date
  (`src/cfo/services/org_books_view.py:1-27`); `build_journal` merges both with no cutoff
  (`src/cfo/services/ledger_service.py:438-517`).
- Credit notes: `_ledger_cash_aggregates` applies `abs()` to document totals
  (`financial_reports_service.py:1144,1152,1160`). The same `abs()` pattern is documented as a past bug that
  counted credit notes as charges (`src/cfo/services/ledger_service.py:754-762`).

### Inferences
- [INFERENCE] The "bank" column of `/api/cashflow/period`, `LiveCashFlowService.monthly_cash_flow` and the
  classified cash statement can differ for the same organization and month, because the three row sets
  differ (card-account exclusion by id, cross-source dedup, confirmed-duplicate drops).
- [INFERENCE] `LiveCashFlowService` "inflows" include loan drawdowns, own-account transfers and discounted
  cheque advances, since no classification is applied before summing.
- [INFERENCE] `(date, amount)` dedup can drop two real payments of the same amount on the same day when
  they come from different sources.
- [INFERENCE] `compute_balance_snapshot` "cash" can include non-cash accounts; effect depends on stored
  balances of imported cards, which was not inspected.
- [INFERENCE] The 13-week forecast does not use open AR/AP documents with due dates (the classic
  short-term cash method); it relies on budget lines or run-rate plus manually keyed evidence.

### Gaps
- `bank_match_settlements` does not exist on `main`; it lives only in the unmerged branch
  `origin/feat/simplify-b-bank-match` (16 commits ahead, last commit 2026-11-05). Not read.
- `cashflow_truth.detect_duplicates`, `liquidity.build_liquidity` and the loan/card paths were read at
  docstring level only.
- No production data was examined, so the size of any discrepancy is unknown.

---

## Q2 (Part 1). How are P&L, trial balance, balance sheet and budget-vs-actual computed? One canonical ledger or several?

### Takeaway
There is no canonical ledger. The "ledger" is rebuilt in Python on every request from documents with an
11-account chart, bank transactions are never posted to it, and at least four journal sources are kept in
JSON blobs that different readers include or exclude. P&L has several parallel derivations that can return
different numbers for the same period, and the monthly P&L mixes accrual and cash basis inside one total.
The imported Hashavshevet journal cannot currently produce a real trial balance: its line schema does not
match what the ledger reads.

### Cited Findings

Derived ledger:
- `ledger_service` states it is a derived shadow ledger because SUMIT's API does not expose journal entries
  or a trial balance, and "is explicitly NOT the official books"
  (`src/cfo/services/ledger_service.py:1-13`).
- The chart is 11 hard-coded accounts; all revenue posts to 4000 and all document expenses to 5000
  (`ledger_service.py:23-35,131-179`).
- `post_expense` credits bank account 1200 on the expense date, i.e. assumes paid from the bank that day
  (`ledger_service.py:165-179`). `post_payment` debits/credits 1200 only for linked payments and returns
  `None` for unlinked ones (`:182-206`). `build_journal` reads Invoice, Bill, Expense, Payment and
  JournalEntry; it never reads `BankTransaction` (`:422-523`).
- The journal is not stored. `build_journal` loads every invoice, bill, expense and payment of the
  organization and filters by period in Python on each call (`ledger_service.py:438-501`). Callers:
  `trial_balance`, `general_ledger`, `balance_sheet`, `budget_service`, `financial_reports_service`,
  `annual_report_service`, `data_quality`, `engine_service`, `ai_chat_tools`, dashboards.
- Journal lines are a JSON column, not a relational fact table: `JournalEntry.lines = Column(JSON)`
  (`src/cfo/models.py:2139-2161`).
- Journal sources and who reads them: `manual`, `payroll`, `hashavshevet_mdb` are merged into
  `build_journal` (`ledger_service.py:398-419,503-517`); `reviewed_local_import` is "kept out of the derived
  ledger" and read only by the dashboards cash-basis month
  (`src/cfo/services/dashboards/source_journal.py:1-21`); `sumit_portal_export` rows are stored with empty
  lines "outside the derived journal and OPENFRMT" (`docs/MASTER_EXECUTION_PLAN.md:58`).
- Opening balances are a separate table; any residual is auto-plugged to equity
  (`ledger_service.py:212-242`). One-sided imported entries are auto-balanced to a suspense account 9999
  (`:382-395`).
- The balance-sheet disclaimer is hard-coded to "without opening balances" (`ledger_service.py:828`).
  `generate_balance_sheet` leaves fixed assets, other assets and long-term liabilities empty because the
  minimal chart has no mapping (`src/cfo/services/financial_reports_service.py:463-467`).

Imported Hashavshevet journal:
- The importer writes lines as `{"account_key": ..., "debit": ..., "credit": ...}`
  (`src/cfo/services/hashavshevet_journal_importer.py:136-141,153-159`).
- The ledger reads `l.get("account")` (`src/cfo/services/ledger_service.py:371`). No file under `src/`,
  `scripts/` or `alembic/` reads `account_key` other than the importer itself (grep, 0 hits).
- The tests of imported entries in the trial balance build their fixtures with the key `"account"` and
  codes from the 11-account chart (`tests/test_imported_journal_entries.py:48-58`), while the importer's own
  test asserts `line["account_key"]` (`tests/test_hashavshevet_journal_importer.py:34`).
- P&L only counts journal lines whose account is in the 11-account `CHART`
  (`financial_reports_service.py:1109-1126`); `trial_balance` labels unknown codes as type `other`
  (`ledger_service.py:542-547`); `balance_sheet` only reads types asset/liability/equity/revenue/expense
  (`:798-809`).
- Imported entries are flagged "analysis only" because the period was already reported by the external
  bookkeeper (`ledger_service.py:558-585`).

Parallel P&L derivations:
- `FinancialReportsService.generate_profit_loss`: invoices (always category `sales`), bills (always
  category `other`), filed expenses by category, plus legacy `Transaction` "manual" sums, plus journal sums
  (`financial_reports_service.py:351-360,1030-1099,1197-1213`). It computes `tax_expense = 23%` of pre-tax
  profit and a `net_income` after it (`:395-398`). The bot's P&L tool returns this report as-is
  (`src/cfo/services/ai_chat_tools.py:262-279`), while the dashboards view says "tax not calculated; the 23%
  estimate is not shown as a number" (`src/cfo/services/dashboards/view_model.py:358,376`).
- `period_compare._books_rows` (screens `/pnl`, `/budget`, `/cashflow`): invoices + bills + filed expenses,
  net, no bill/expense dedup, no journal, no payroll (`dashboards/period_compare.py:563-590`).
- `books.monthly_pnl` (`/d/` dashboards): each month is either "books" (documents, when they reach a
  coverage threshold against the bank or the month is marked closed) or "cash basis" (classified BOOKED bank
  rows divided by a fixed 1.18), and the period totals sum months of both kinds with
  `basis = "mixed"` (`dashboards/books.py:98-132,153-163,166-244`; `dashboards/filing.py:23`
  `VAT_RATE = 0.18`).
- `books_pnl.books_pnl`: division P&L from documents or a mapped journal (`dashboards/books_pnl.py:407`).
- `daily_reports_service.cumulative_pl`: invoices + bills + expenses with status != "error", no
  bill/expense dedup (`src/cfo/services/daily_reports_service.py:34-65`).
- `DashboardService`: `_month_revenue_accrual`/`_month_expenses_accrual` (`dashboard_service.py:227,235`),
  plus `_get_month_revenue` = `max(paid invoices, legacy Transaction income)` "to avoid double-counting"
  (`:393-411`), plus `get_pnl` (`:742`).
- `BudgetService._get_actual_by_category`: re-derives actuals by parsing `source_ref` prefixes of
  `build_journal` entries (`src/cfo/services/budget_service.py:585-627`).
- Legacy `Transaction`-based services are still routed: `reports.py` uses `FinancialReportsService` ×10,
  `financial_management.py` uses `BudgetService` ×7, `CostAnalysisService` ×5, `KPIService` ×4,
  `cfo_dashboard.py` uses `DashboardService` ×6 and `FinancialControlService` ×4 (grep of
  `src/cfo/api/routes`). The legacy table is referenced in 14 service files (perl word-boundary grep), e.g.
  `cash_flow_service.py` 49 refs, `dashboard_service.py` 39, `cost_analysis_service.py` 20,
  `financial_control_service.py` 20.
- Expense inclusion rule differs by reader: `vat_utils.expense_counts` = status `filed` only
  (`src/cfo/services/vat_utils.py:44,61-63`), used by `period_compare` and `financial_reports_service`;
  `build_journal` and `daily_reports_service` include everything except status `error`
  (`ledger_service.py:473`, `daily_reports_service.py:61`).

VAT:
- SUMIT's document list returns only the VAT-inclusive gross, so the net/VAT split is derived from the
  gross and the document date; the helper itself says exempt and zero-rated documents are over-split
  (`src/cfo/services/vat_utils.py:1-13`).
- Cash-basis months divide by a fixed 1.18 regardless of transaction date (`dashboards/books.py:98,112`;
  `dashboards/filing.py:23`), while `vat_utils` has a dated rate schedule (`vat_utils.py:20-32`).

Budget:
- Three budget stores: the `budgets` table (`src/cfo/models.py:2184-2206`, used by `BudgetService` and
  `dashboards/budget.py`), `plan.budgetLines` in the dashboard plan JSON (`period_compare.py:209-225`), and
  ad-hoc budget dicts posted to `/forecast/budget-variance` (`src/cfo/api/routes/cashflow.py:304-322`).

Balance sheet:
- Three definitions: `ledger_service.balance_sheet` (derived, `ledger_service.py:786-829`);
  `compute_balance_snapshot` (cash + open AR + open AP + inventory, equity = assets − liabilities,
  `balance_snapshot.py:47-61`); and the dashboards balance sheet that shows a SUMIT portal export next to the
  derived books with a gap column (`dashboards/balance_sheet.py` docstring).
- The capability contract itself lists `double-entry-books` as `blocked`: "deterministic derived views, not
  proof of official immutable posting, period close or parity with SUMIT books"
  (`docs/rezef_capabilities.json`, capability `double-entry-books`).

### Inferences
- [INFERENCE, high confidence] With the `account_key`/`account` mismatch, every imported Hashavshevet line
  is posted to an account literally named `"None"`: the trial balance still "balances" but carries no
  per-account information, and the imported journal contributes nothing to P&L or balance-sheet sections.
  The passing tests do not cover the real importer output. Not executed; derived from the two code sites.
- [INFERENCE] Account 1200 in the derived ledger is a synthetic bank balance (documents assumed paid), so
  the derived balance sheet's "bank" cannot reconcile to the real bank balance, and loans, tax payments,
  owner draws, bank fees and unlinked payments are absent from the books unless keyed manually.
- [INFERENCE] Summing accrual months and cash-basis months into one year-to-date total double-counts or
  drops revenue that is invoiced in one kind of month and collected in the other.
- [INFERENCE] `/pnl` (period_compare), the bot's `get_pnl` (generate_profit_loss) and `/d/` (monthly_pnl)
  can show three different profit figures for the same organization and period.
- [INFERENCE] Accrual vs cash is explicit only in the dashboards stack (`basis`, labels); in
  `generate_profit_loss`, `DashboardService` and legacy services it is implicit and inconsistent
  (issue date vs paid amount).
- [INFERENCE] The two paths (imported ledger vs derived documents) do not reconcile today: there is no
  account mapping from the source chart to the report chart, and no cutoff inside `build_journal`.

### Gaps
- Whether a later, unmerged branch fixes the `account_key` mismatch was not checked across all 39 unmerged
  branches.
- `annual_report_service`, `openfrmt`, `pcn874`, `tax_service` were not traced.
- No run was made to measure actual differences between the P&L paths.

---

## Q3 (Part 1). Is there a canonical data model (semantic layer)? How many aggregation code paths exist?

### Takeaway
No. Source tables are normalized per document type, but there is no fact layer (journal lines, classified
bank lines, matches) that every analysis reads. Each service queries raw tables its own way; business state
that should be data (classifications, budgets, loans, cheques, account mappings, closed months) lives in one
schemaless JSON document per dashboard.

### Cited Findings
- Size: 212 service files, 47 route modules with 633 route decorators, 128 classes in `models.py`
  (`find`/`grep`/`wc` on `src/cfo`). `services/dashboards/` alone is 33 files and about 15,100 lines.
- Revenue/expense aggregation code paths found (distinct functions that sum documents or transactions):
  1. `ledger_service.build_journal` → `trial_balance`/`balance_sheet`
  2. `financial_reports_service._ledger_revenue_items` / `_ledger_expense_items`
  3. `financial_reports_service._ledger_cash_aggregates`
  4. `dashboards/period_compare._books_rows`
  5. `dashboards/books.monthly_pnl` / `cash_basis_month`
  6. `dashboards/books_pnl.books_pnl`
  7. `daily_reports_service.cumulative_pl`
  8. `dashboard_service` (`_month_*_accrual`, `_get_month_revenue/_expenses`, `get_pnl`)
  9. `budget_service._get_actual_by_category`
  10. `analytics_reporting.py`, `revenue_analytics.py`, `expense_analytics.py` (direct `func.sum` over
      `Invoice`/`Bill`/`Expense` columns: 5+4+8, 3, 4 occurrences)
  11. legacy `Transaction` readers: `cash_flow_service`, `forecasting_service`, `cost_analysis_service`,
      `financial_control_service`, `ai_analytics_service`, `cfo_brain_service`, `financial_service`,
      `fees_service`, `alert_engine`
  12. `financial_synthesis.select_vat_documents`
  13. `dashboards/source_journal` (mapped imported journal)
- Cash-balance code paths found: `liquidity.checking_snapshot`; `balance_snapshot.compute_balance_snapshot`;
  `dashboard_service._get_of_cash_summary` (`:115`); `cash_flow_service` (4 `Account.balance` sums);
  `financial_service` (2); `ai_analytics_service` (1); `ai_intelligence_agent` (1);
  `bank_query_service.get_bank_position`; the derived ledger's account 1200;
  `liquidity.opening_balance` with plan-evidence and owner-override fallbacks
  (`dashboards/liquidity.py:249-357`).
- `LiveCashFlowService` documents that two screens "may legitimately show a different cash figure"
  because one checks freshness and the other does not (`live_cash_flow_service.py:407-413`).
- The dashboard plan JSON carries at least 16 distinct keys read by code: `statusDecisions`,
  `budgetLines`, `statusRules`, `liquidityEvidence`, `divisionMap`, `zReports`, `statusParameters`,
  `journalAccountMap`, `sharedCostAllocation`, `payroll`, `filingRulesBuiltin`, `cashForecastItems`,
  `booksClosedMonths`, `intercompany`, `dedupePairs`, `cashflowSettings` (grep of
  `services/dashboards`).
- `Account` is one table for bank accounts, synthesized SUMIT accounts and the imported chart of accounts,
  with a comment that this is intentional "not a parallel ledger-account table" (`src/cfo/models.py:571-575`).
- The dashboards stack is a port of an external single-client tool: `filing.py` is "a one-to-one port of the
  built-in rules" of that tool; `liquidity.py`, `forecast.py`, `cash_statement.py`, `freshness.py` say the
  same in their docstrings. `docs/CASHFLOW_SOURCE_OF_TRUTH.md:38-50` lists client-specific constants that
  remained in code at the time of writing (organization ids, counterparty aliases, a payroll constant).
- The operating contract says the CFO role "consumes data that passed freshness and reconciliation and does
  not open an alternative data pipeline" (`docs/REZEF_OPERATING_SYSTEM.md`, section 4, CFO), and the
  capability file says legacy transaction-backed screens "cannot be promoted as current until their data
  plane is unified" (`docs/rezef_capabilities.json`, `management-reporting`).

### Inferences
- [INFERENCE] The system has grown three generations side by side: (A) the legacy `Transaction` stack,
  (B) the "live books" stack (`ledger_service`, `Live*Service`, `financial_reports_service`), (C) the
  dashboards stack ported from a client tool. Each generation was added without retiring the previous one;
  C partly calls B (`view_model.py:96,105`), B partly calls A (`financial_reports_service.py:1197-1213`).
- [INFERENCE] Fixes are applied per reader (the bill/expense dedup is copied into at least six files), which
  is why the same bug class recurs: a new reader is written without the patch.
- [INFERENCE] Storing classification decisions keyed by bank-row id inside a dashboard JSON means the same
  bank row has no classification for any consumer outside that dashboard (bot tools, reports, ledger).

### Gaps
- The count of code paths is a lower bound from grep and targeted reading; not every one of the 212 service
  files was opened.
- Which paths are actually reachable from the 55 frontend routes was not mapped.

---

## Q4 (Part 1). Freshness and completeness: does each number carry source + as-of + completeness?

### Takeaway
Partly. The newer dashboards and `Live*` services carry source, an as-of date and an explicit missing label
and refuse to show zero for missing data. The older services that still serve routes and bot tools return
silent zeros. "As-of" does not have one meaning, and no number carries a completeness measure.

### Cited Findings
- `period_compare._figure` returns `amount`, `source`, `as_of`, `missing_label` for every cell
  (`dashboards/period_compare.py:178-184`). For bank cells `as_of` is the latest transaction date in the
  bucket (`:543-544`); for books cells the latest document date (`:604`); for budget cells and empty buckets
  it is the request date `date.today()` (`:105,272,537-539,596-598`). None of them is the sync time.
- Profit is withheld when unclassified bank outflows exist (`period_compare.py:124-146,481-516`).
- `freshness.build_freshness` gives one row per source with last row date, last sync and a stale flag
  (`dashboards/freshness.py` docstring). The thresholds are described differently in two places: the module
  says a 10–12-day-old import is stale; `docs/DASHBOARD_SOURCE_RULES.md:30-31` says live feeds are stale
  after 2 days and imports after 14; `docs/MASTER_EXECUTION_PLAN.md:50` says "older than 7 days".
- `LiveCashFlowService` returns `None` for the balance if any Open Finance bank account is older than 48h
  and never returns a partial organization total (`live_cash_flow_service.py:38-42,406-457`).
- Silent zeros in still-routed code: `compute_balance_snapshot` uses `coalesce(..., 0)` and returns
  `current_ratio` 0 when liabilities are 0 (`balance_snapshot.py:18-22,60`); `ledger_service._f` converts
  missing or invalid values to 0.0 (`ledger_service.py:111-115`); `generate_profit_loss` returns numeric
  totals and a 23% tax line with no missing state (`financial_reports_service.py:363-398`);
  `DashboardService._get_month_revenue` uses `or Decimal("0")` (`dashboard_service.py:395-411`).
- The trial balance reports `deduplicated_documents` through a module-level dict written by the last
  `build_journal` call for that organization (`ledger_service.py:73,522,576`).
- Provider syncs are restricted by cost: SUMIT automatic calls and the weekly pull are off; Open Finance
  daily refresh runs only for an allow-list of organizations (`docs/MASTER_EXECUTION_PLAN.md:88-90`); the
  daily SUMIT cron was removed on 2026-09-10 (`docs/MASTER_EXECUTION_PLAN.md:98`). `vercel.json` schedules
  six crons (`vercel.json:66-87`).

### Inferences
- [INFERENCE] With SUMIT automatic sync off, the "books" side of every comparison is as old as the last
  manual pull, while the bank side can be daily; a books-vs-bank variance then measures sync lag as much as
  business reality. The UI labels this, but no metric states "books complete through date X".
- [INFERENCE] The module-level dedup counter can report another request's value under concurrent use
  (shared mutable state in a serverless worker).
- [INFERENCE] The honest-null doctrine is enforced only in the code written after it was adopted; the
  doctrine has no structural enforcement (no shared figure type that all services must return).

### Gaps
- Actual freshness thresholds in `FRESHNESS_THRESHOLDS` were not read line by line; the three documented
  values may or may not match the code.
- Whether the frontend renders `missing_label` consistently was not checked.

---

## Q5 (Part 1). Verdict: root methodological problems and what a correct method looks like

### Takeaway
The method is "many readers over raw tables, each with its own rules", where it should be "few facts, one
matching layer, thin reports". The individual doctrines (honest-null, zero provider calls on read, derived
flag) are sound; the structure that would make them hold everywhere does not exist.

### Cited Findings (root problems, each tied to evidence above)
1. No persisted canonical journal. Books are re-derived per request from documents with an 11-account
   chart; bank movements never enter them (`ledger_service.py:23-35,422-523`). [VERIFIED BY READING]
2. Imported real ledgers are not usable as a ledger: line-key mismatch and no chart mapping
   (`hashavshevet_journal_importer.py:136-141` vs `ledger_service.py:371`;
   `financial_reports_service.py:1121`). [VERIFIED BY READING; runtime effect INFERRED]
3. Three generations of engines coexist and are all routed (`cashflow.py` imports;
   route→service grep; `data_sync_service.py:25-45` "two parallel accounting systems" P0 finding).
   [VERIFIED BY READING]
4. Double counting is fixed at readers, not at ingestion or in a matching layer; some readers lack the fix
   (`period_compare.py:574-589`, `daily_reports_service.py:53-65`,
   `financial_reports_service.py:1148-1163`). [VERIFIED BY READING]
5. Accrual and cash basis are mixed inside one P&L total, with a fixed VAT divisor
   (`dashboards/books.py:191-242`, `filing.py:23`). [VERIFIED BY READING]
6. Cash flow actuals are unclassified gross sums in one service and rule-classified in another, with three
   row-selection rules (`live_cash_flow_service.py:391-404`, `period_compare.py:524-531`,
   `books.py:64-95`). [VERIFIED BY READING]
7. Business state is kept in a schemaless per-dashboard JSON (16+ keys) instead of tables
   (`models.py:983-991`; plan-key grep). [VERIFIED BY READING]
8. Forecasting has 7+ engines with different inputs; the 13-week one does not consume open AR/AP
   (`cash_forecast.py:412-501`, `live_forecast_service.py:1-45`,
   `docs/CASHFLOW_SOURCE_OF_TRUTH.md:56`). [VERIFIED BY READING]
9. An invented number is still emitted: a 23% tax estimate in the report the bot returns
   (`financial_reports_service.py:395-397`; `ai_chat_tools.py:274-278`). [VERIFIED BY READING]

### Inferences (what a correct method would look like — recommendation, not a finding)
- One persisted fact table `journal_lines` (org, entry id, date, account id, debit, credit, source system,
  source document id, period, import batch) with a per-organization chart of accounts mapped once to a
  standard reporting taxonomy. For a firm client whose books live in Hashavshevet or SUMIT, the imported
  journal is the ledger; the document-derived journal is only a provisional sub-ledger for the open,
  not-yet-posted period and must be labelled and cut off by date.
- One fact table `bank_lines` (one row per booked movement after supersede/cross-source resolution, with a
  stored classification, classifier provenance and review state on the row).
- One explicit matching table (bank line ↔ document ↔ payment ↔ journal line, with match type, confidence,
  who confirmed). Every dedup rule listed in Q1 becomes a row in this table instead of code in a reader.
- Cash flow actuals: direct method from classified `bank_lines` only. Transfers, financing, tax and owner
  items are categories, not exclusions scattered in code.
- Short-term forecast: opening booked balance + open AR/AP by due date with a collection-lag assumption +
  recurring patterns detected from classified bank lines + dated financing items; budget is a comparison
  column, not the income input.
- P&L, trial balance and balance sheet: strictly from `journal_lines`, accrual basis, one function. A
  cash-basis management view is a separate, named report and is never summed with accrual months.
- One figure type (amount, basis, source, data-through date, sync time, completeness %, derived flag)
  returned by every report function; the bot and every screen call the same functions.
- Retire generation A (legacy `Transaction` services and their routes) and fold generation B into the fact
  layer before adding any feature.

### Gaps
- This verdict rests on code reading. The magnitude of each defect on real data is unmeasured.
- The unmerged November branches (`simplify-a..f`, `bank match`) appear to be attempts at parts of this
  consolidation; only `simplify-a` (#102) is on `main`.

---

## Q6 (Part 2). Inventory of planning and status documents; which claim authority, which conflict, which are stale

### Takeaway
There is one declared status board, but it has turned into an append-only changelog on top of a July plan,
surrounded by roughly 30 other plan-type documents and 39 unmerged branches. The declared hierarchy is
clear on paper and not followed in practice.

### Cited Findings
- `docs/` holds 188 Markdown files (about 41,800 lines) plus JSON; 59 top-level files; subfolders:
  `audits/` 65 files, `superpowers/` 39 (29 plans, 10 specs), `bookkeeper_kb/` 19,
  `open_finance_api_reference/` 23, `sumit_help_kb/` 12, `archive/` 10, `adr/` 1 (find/wc).
- Declared single status board: `docs/MASTER_EXECUTION_PLAN.md:3` ("the only status board… work that does
  not advance a gate in this plan is not performed"), repeated in `AGENTS.md:27`, `DEVELOPER.md:94`,
  `CLAUDE.md:29`, `docs/REZEF_OPERATING_SYSTEM.md:9-17`, `docs/rezef_capabilities.json` (`governance`).
- The board is 599 lines. Lines 5–101 are fifteen dated "operational update" sections (2026-10-27 to
  10-29) placed above older dated sections from September, and only then the plan body ("version 1.0 ·
  2026-07-24") starting at line 268. Section 2 is titled "honest snapshot (24/07/2026)" and a later note says
  its rows "are no longer valid" (`docs/MASTER_EXECUTION_PLAN.md:280-281,357`).
- The board says earlier plans are archived "from this moment; do not work from them"
  (`docs/MASTER_EXECUTION_PLAN.md:581-582`), yet `docs/README.md` lists `REZEF_DEEP_PLAN_2026-08-20.md` as
  "the active deep plan" next to it, and `docs/superpowers/plans/` as session plans.
- Plan-type documents still in `docs/` top level (dated by last commit): `REZEF_MASTER_ORCHESTRATION_PLAN`
  (07-28), `REZEF_SUMIT_OPEN_FINANCE_COMPLETION_PLAN` (07-28), `REZEF_SUMIT_OPEN_FINANCE_TODO` (08-17),
  `REZEF_DATA_INTEGRITY_PLAN` (07-12), `REZEF_OPERATING_MODEL` (07-28), `REZEF_MOSHKO_OPERATING_PLAN`
  (08-19), `REZEF_DEEP_PLAN_2026-08-20`, `REZEF_CONTROL_SWOT_2026-08-20`, `REZEF_CLI_ROADMAP` (08-17),
  `AUTH_ROADMAP` (08-17), `MOSHKO_MULTI_ORG_SECURITY_PLAN` (08-17), `MOSHKO_CAPABILITY_PROPOSALS` (08-19),
  `SUMIT_CAPABILITY_MAP_AND_REBUILD_PLAN` (08-20), `SUMIT_OF_TENANCY_PLAN` (06-21),
  `PROVIDER_COMPLETION_SPRINTS_2026-09-07`, `PRODUCT_AUDIT_AND_ROADMAP` (07-04), `PRODUCTION_READINESS`
  (07-04), `PROJECT_STATUS` (07-28, self-labelled "historical — not a source of truth",
  `docs/PROJECT_STATUS.md:3-5`), `PHASE13_VERIFIED_BUG_SCAN` (06-26), `WORKFLOW_AUDIT` (07-28).
  `docs/README.md` (last section) says several of these "are kept as history" but they are not moved to
  `archive/`.
- `docs/README.md` still links `PRODUCTION_READINESS.md` (last changed 2026-07-04) as "production readiness
  state".
- `docs/rezef_capabilities.json`: 12 capabilities — 1 `implemented`, 6 `partial`, 4 `gated`, 1 `blocked`;
  its `updated_at` field says 2026-09-23 while the file was last committed 2026-10-29.
- Open checklists inside docs: 362 unchecked `- [ ]` items and 203 checked across 13 Markdown files (grep).
- Git: 661 commits on `main`; 65 remote branches, 39 not merged into `main` (17 `cursor/*`, 11 `feat/*`,
  3 `chore/*`, 2 `docs/*`, others). Examples unmerged with recent work: `feat/simplify-b-bank-match`
  (16 commits ahead, 2026-11-05), `feat/simplify-c/e/f` (4–5 ahead, 2026-11-05), `feat/bdo-demo-p0`
  (16 ahead, 2026-11-04). `main` has no commit after 2026-10-30.
- Only one ADR exists (`docs/adr/0001-control-plane-vs-tenant-tables.md`).
- The status board contains client-identifying figures and names in several update paragraphs (e.g.
  `docs/MASTER_EXECUTION_PLAN.md:19,475-476`); code comments and a test docstring also embed production
  amounts (`src/cfo/services/ledger_service.py:64-66,450-453`; `tests/test_bill_expense_double_count.py:9-13`).

### Inferences
- [INFERENCE] A reader cannot answer "what is the state today?" from the board without reading 100 lines of
  dated paragraphs and then deciding which older sections they override; the board itself has to carry
  corrections of earlier claims (`:286-297`).
- [INFERENCE] November work (bank matching, daily P&L UI, a demo branch for an accounting firm) is not
  represented on the board on `main` at all, so the "single board" is at least four weeks behind actual work.
- [INFERENCE] Multiple coding agents (branch prefixes `cursor/`, plus Claude and Codex per repo
  instructions) are producing parallel branches faster than they are merged or closed.

### Gaps
- Open pull requests could not be listed (GitHub connector unavailable in this session); branch state was
  taken from the local clone's remote refs only.
- Individual `superpowers/plans/*` files were not read; they are counted, not assessed.

---

## Q7 (Part 2). What does the status board say is done / in progress / blocked right now?

### Takeaway
By its own gate structure the project is still at Gate 0–1 of 7: no gate from 1 to 6 carries a completion
mark. Recent "done" items are almost all dashboard, budget and forecast features. The blockers are
operational and owner-dependent, and several have been open since August.

### Cited Findings
- North star: "one full calendar month of one client file, end to end, fully computerized: document →
  filing → books → reconciliation → analysis → reporting… Only when this happens on one file do we
  replicate. We build no new capability that is not on the way to the north"
  (`docs/MASTER_EXECUTION_PLAN.md:268-274`).
- Gate 0 items marked done: production deploy and schema upgrade (0.1, 2026-08-24), live bot check (0.6),
  SUMIT method coverage (0.7), conversation storage (0.8), allocation-number thresholds (0.5). Gate 0 items
  with no completion mark: 0.2 provider account/obligation for one organization (owner), 0.3 bank consent
  for another organization (owner), 0.4 vehicle profiles (owner) (`:473-482`).
- Gates 1–6 (intake, filing, books, reconciliation + daily analysis, reporting, green month → scale) have
  task tables with exit conditions and no status marks, except 3.1 "offline adapter completed 09/08/2026;
  live dry-run remains" (`:486-537`).
- Gate 3 is titled "the books: the broken link (the central development)": "today nothing is posted to the
  books without a manual browser" (`:502-504`).
- "Parking lot (frozen until after Gate 6)": payroll, extended collection reminders, "additional
  dashboards", ML forecasting, CLI/MCP, "any new idea" (`:537`).
- October updates (`:5-94`) describe: budget and P&L by date range, three-column budget comparison,
  checking-balance snapshot, driver rows in budget, bot read tools, 13-week forecast rules, "one source of
  truth for cash flow", division P&L, dashboard access, dashboards admin screen.
- Currently pending on the owner, in order (`:81-86`): (1) `pg_dump` restore point, then explicit GO to run
  the production migration to revision `k40a1b2c3d4e` — "not run in production" (`:79`), while a later
  paragraph says the owner reported it was run and "the agent did not verify" (`:66`); (2) only then merge
  `feat/accounts-available-limit-sync`; (3) production browser check of the dashboards; (4) rebase of PR #63
  migration.
- Provider state (`:88-92`): SUMIT monthly cap shared across all organizations (≤50 live calls, ≥10 reserved
  for manual), `SUMIT_AUTOMATIC_CALLS_ENABLED` and `SUMIT_WEEKLY_PULL_ENABLED` off; Open Finance scheduled
  refresh only for allow-listed organizations; Open Finance credit usage is not counted in Rezef.
- Daily SUMIT cron removed 2026-09-10 by owner instruction; the board warns older sections describing eight
  crons are historical (`:98`). `vercel.json` has six cron entries (`vercel.json:66-87`), one of them the
  weekly SUMIT pull whose flag is off.
- September stabilization table: most packages "implemented locally"; "Authorized provider pilot — Gated"
  (needs consent/quota evidence, 20 documents, official posting evidence, seven morning cycles,
  triple-verified period package); "Calendar-month expansion — gated by elapsed pilot evidence"
  (`:228-237`).
- Open owner decisions table (`:585-594`): deploy approval, which blocker first, vehicle profiles, reviving
  paused/inactive SUMIT connections for two organizations, a ghost company record, 400+ zero-amount drafts.
- A separate branch `fix/rezef-stabilization-20260906` "includes development not merged to main and is not
  proof of deployment or a live pilot" (`:98`).

### Inferences
- [INFERENCE] The October work stream (client dashboards, budget, forecast) is exactly the category the
  plan placed in the frozen parking lot ("additional dashboards") and contradicts the rule in line 274. The
  plan was not amended to say the priority changed; updates were simply appended.
- [INFERENCE] The central gap named by the plan (Gate 3: getting entries into the official books) has had
  no recorded progress since 2026-08-09, while reporting features that depend on books kept being built on
  the derived ledger.
- [INFERENCE] With automatic SUMIT sync off and a 50-call monthly cap, the "daily bookkeeping cycle" that
  the capability file marks `implemented` cannot run daily against SUMIT in production; it is implemented in
  code, not operating.
- [INFERENCE] There is an unresolved factual conflict on the board about whether the latest migration ran
  in production (`:66` vs `:79`).

### Gaps
- CI billing status is not mentioned on `main`'s board; nothing was found about it in the files read.
- Production state (schema head, cron health, flags) was not checked, by constraint.

---

## Q8 (Part 2). Is there a product definition and is scope coherent?

### Takeaway
There is a system mission ("a full Israeli bookkeeping and CFO system") and four internal roles, but no
definition of the customer or buyer. The accounting-firm use case is absent from the planning documents on
`main`. Scope has sprawled well beyond what one pilot month requires.

### Cited Findings
- Mission statement: "Rezef is a full Israeli bookkeeping and CFO system: it ingests evidence, keeps
  double-entry books, reconciles banks and documents, manages customers/suppliers/collection, prepares
  filings and management reports, and brings the human only decisions and approvals"
  (`docs/REZEF_OPERATING_SYSTEM.md`, section 2).
- Roles defined: integration steward, bookkeeper, controller/CPA, CFO (`docs/REZEF_OPERATING_SYSTEM.md`,
  section 4). These are functions inside the system, not customer personas.
- A grep for the firm name, "accounting firm", "persona", "business owner" (Hebrew and English) across
  `MASTER_EXECUTION_PLAN.md`, `REZEF_OPERATING_SYSTEM.md`, `BOOKKEEPER_ARMY_OPERATING_MODEL.md` and
  `README.md` returns one hit ("end client") in the operating model. The only trace of the accounting-firm
  target on the remote is the unmerged branch name `feat/bdo-demo-p0`.
- Scope numbers (find/grep/wc): backend 272 Python files, about 107,500 lines; 212 service files; 47 route
  modules; 633 HTTP route decorators; 128 model/schema classes; 72 Alembic revisions; 364 test files;
  41 scripts. Frontend: 85 `.tsx` files, 91 entries in `components/`, 55 route paths in `App.tsx`.
  Bot: 121 `name="..."` tool registrations in `ai_chat_tools.py` (5,021 lines). `admin.py` is 3,397 lines.
- Feature areas present as route modules: accounting, ledger, reports, daily reports, cashflow, budgets,
  KPI/cost analysis, AR/AP/collections, payments, Masav bank files, payroll, inventory, CRM, communications,
  expenses/OCR, expense deduction, VAT/annual reports, Open Finance, SUMIT webhooks and portal import,
  client dashboards with share links, office/multi-client, onboarding, billing checkout, Telegram and
  WhatsApp channels, AI chat, calculators, approvals, engine, "phase10_12", advanced features
  (`ls src/cfo/api/routes`).
- An older status file described the product as an "Israeli-market CFO platform" with "~40 dashboards"
  (`docs/PROJECT_STATUS.md`, section 1).
- Provider scope in the brief vs code: the code integrates SUMIT (API), Open Finance, and Hashavshevet
  only as offline file imports (chart index and journal MDB export:
  `chart_of_accounts_importer.py:1`, `hashavshevet_journal_importer.py:1-18`). No connector for other
  bookkeeping products was found in `src/cfo/services` or `src/cfo/integrations` file names.

### Inferences
- [INFERENCE] Three different products are being built in one codebase: (1) an automated bookkeeper that
  posts to official books (the plan's north star), (2) a CFO dashboard/forecast tool for a business owner
  (the October work, ported from one client's tool), (3) a firm/office multi-client console and bot. Each
  implies a different user, data authority and definition of done; the documents do not choose.
- [INFERENCE] For an accounting-firm deployment the authoritative books already exist in the firm's
  software; the valuable path is "import the real ledger, analyse, advise". That path is the weakest in the
  code today (Q2), while most effort went into deriving books from documents.
- [INFERENCE] The ratio of surface (633 routes, 121 bot tools) to verified end-to-end flows (0 of gates
  1–6 marked complete) indicates breadth-first building.

### Gaps
- No market or customer documents outside the repository were read.
- The `feat/bdo-demo-p0` branch content was not read; it may contain a product definition for the firm
  use case.

---

## Q9 (Part 2). Verdict: concrete planning problems and a lightweight structure

### Takeaway
The plan has a good north star and good safety doctrines, but no mechanism that keeps work on it: the board
is a diary, priorities change without a recorded decision, done means "merged locally with tests", and
branches and documents accumulate. A small fixed structure would fix most of it.

### Cited Findings (problems)
1. The status board is an append-only diary; current state is not readable at a glance and older sections
   contradict newer ones (`docs/MASTER_EXECUTION_PLAN.md:5-101,280-297,357`).
2. Stated priority and actual work diverged without a recorded decision: dashboards are "frozen until after
   Gate 6" (`:537`) yet are the bulk of October updates (`:5-62`).
3. No customer/persona definition; the firm use case is not in any plan on `main` (Q8 grep).
4. "Done" is not defined per gate in a checkable way that is then checked: gates 1–6 have exit conditions
   but no status, while the September table uses "implemented locally" as a state (`:228-237,486-537`).
5. Work-in-progress is unbounded: 39 unmerged remote branches, 16-commit branches a month old, `main`
   static since 2026-10-30 (git).
6. Too many plan documents remain live-looking: about 20 plan/roadmap files at `docs/` top level, 29 session
   plans, 362 open checkbox items; the README marks some as history without moving them (Q6).
7. Owner-dependent blockers sit for months with no owner date (bank consent, provider obligation, vehicle
   profiles, migration GO) (`:479-481,81-86,585-594`).
8. Architectural decisions are not recorded (one ADR), so the same question — which engine is the source of
   truth for P&L or cash — is re-decided inside code comments and update paragraphs
   (`ai_chat_tools.py:265`, `docs/CASHFLOW_SOURCE_OF_TRUTH.md`, `budget_service.py:597-600`).
9. Client data appears in the board, code comments and test docstrings (Q6 last finding), which conflicts
   with the repository's own rule on keeping client data out of tracked text.

### Inferences (recommended lightweight structure — recommendation, not a finding)
- One page `ROADMAP.md`: product definition in five lines (who the user is — for the firm pilot: the firm's
  bookkeeper and the partner reviewing a client; what the system reads; what it never does), three
  milestones at most, each with an owner and a date.
- One page `STATUS.md`, overwritten not appended: a table of Now (max 3 items) / Next / Blocked-on-owner
  (with date opened) / Done-this-month. History goes to a `CHANGELOG.md`. Client figures never appear.
- Definition of done, written once: merged to `main`, deployed, verified on one real organization against
  the source system with a recorded difference of zero or an explained gap, and the status page updated.
  "Implemented locally" is not a state.
- WIP limit: at most three open branches; any branch older than two weeks is merged or deleted. Close or
  delete the 39 stale branches in one pass after listing what each holds.
- ADRs for the five standing decisions: canonical journal table; bank fact table and matching table; which
  engines are retired; accrual vs cash reporting rule; provider-call budget model.
- Move every non-authoritative plan into `docs/archive/` so the top level holds only: roadmap, status,
  operating contract, runbooks, knowledge bases.
- Milestone for an accounting-firm pilot (suggested definition): for two or three client files chosen by
  the firm, import the firm's own ledger export and bank data for one closed quarter; Rezef's trial balance
  equals the firm's trial balance account by account; P&L and balance sheet equal the firm's reports; cash
  flow by direct method reconciles opening to closing bank balance with zero unexplained difference; the bot
  answers a fixed list of ten questions with figures identical to those reports. No write to any official
  system in the pilot.
- A weekly 30-minute review with the owner whose only output is the updated status page and decisions on
  the blocked-on-owner rows.

### Gaps
- Team size and who actually works on the project (people vs agents) is not documented in the files read,
  so the WIP limit and review cadence are suggestions to be sized by the owner.
- Whether a newer status document exists outside `main` (e.g. on `docs/status-2026-10-28` or the November
  branches) was not checked.
