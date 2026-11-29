# נספח מחקר ובדיקות — רצף, 26–27/11/2026

נספח ל-`docs/REZEF_PLAN_FOR_AGENTS.md`. מכיל:
1. **המסקנות (Takeaway) של כל שאלת מחקר** מתוך 13 קובצי ההערות, מילה במילה, בשפת המקור (אנגלית). כל טענה בהערות המלאות נושאת מקור (URL או `file:line`).
2. **רשימת 46 הבדיקות הנכשלות** על `origin/main` נקי (`e961c65`), כפי שנמדדו ב-27/11/2026.

ההערות המלאות (~96 אלף מילים, עם ציטוטים, היסקים ופערים) נמצאות ב-`research_notes/` בצ'קאאוט הראשי ואינן ב-git.
אין בנספח שמות או נתונים של לקוחות.

---

## חלק א — מסקנות לפי שאלת מחקר


### מוכנות רצף להטמעה אצל BDO/ai_native_accounting_architecture.md

**1. Israeli players — who is "מייבן", and what do FinBot / SUMIT / Xtram / others offer in 2025–2026?** — "מייבן" is identified with high confidence as **Invoice Maven / MAVEN** (invoice-maven.co.il), operated by מייבן פתרונות לעסקים בע"מ (Herzliya): a full ledger product for representatives (double + single entry, AI document capture, bulk bank reconciliation, direct שע"מ reporting, fee collection by standing order) — i.e. a *replacement ledger*, not an orchestration layer; its public pages show no cash-flow forecast, no insight dashboards, no financial chat assistant and no task/deadline management. The Israeli field is crowded with "one system for the office" ledgers (FinBot, Xtram, SUMIT, H-ERP, TikTax, CPA Assist); none found publicly advertises a grounded conversational CFO layer across *other vendors'* ledgers.

**2. Global AI-native accounting / CFO products — data architecture, grounding, actions, approvals** — Two architectures dominate: (A) **own-the-ledger** (Digits, Rillet, Puzzle, Viewz) where AI is embedded in a new system of record, and (B) **layer-on-top** (Numeric for close, Fathom/Syft for reporting, Datarails for FP&A, Agicap/Panax for cash, Basis for firm labor) that *copies* source data into its own store on a schedule and computes there. No layer-on-top product found queries the source ledger live for every screen. Write actions are arriving via MCP with permission inheritance and human approval gates.

**3. "Query the source on demand" vs "sync into our DB" — what successful products do and why** — The working consensus is a **hybrid**: a store you own for history, aggregates and cross-source joins (bounded backfill → incremental sync → periodic reconciliation), plus **live reads for anything an agent is about to act on and all writes, each write confirmed by a live read-back**. Pure live-query is not what reporting/FP&A/cash products do, because upstream ledger rate limits, pagination cost and missing history make it infeasible.

**4. Unified accounting data models — reference canonical schema** — Codat's accounting model is the most complete public reference: master data (accounts, customers, suppliers), documents (invoices, credit notes, bills, bill payments, payments, direct costs/incomes, transfers), ledger (journals, journal entries, account transactions), bank (bank accounts, bank transactions) and derived reports (balance sheet, P&L, cash-flow statement, aged debtors/creditors). Unified APIs expose *both* raw entries and the source's own reports — a useful pattern for tie-out.

**5. Best-practice cash-flow method for such products** — Direct method from bank reality: opening balance confirmed to the bank, receipts and disbursements placed in the week cash is expected to move (AR by expected collection week adjusted for each customer's payment behaviour, AP by due date adjusted for actual payment behaviour, payroll/tax/debt on calendar dates, recurring items auto-detected), rolled weekly over 13 weeks, with bank↔invoice reconciliation continuously converting "expected" to "reconciled" and a weekly forecast-vs-actual variance loop.

**6. Best-practice method for AI assistants over financial data (2025–2026)** — Evidence favours **tool-calling over a governed semantic/metrics layer with deterministic computation**, not free text-to-SQL: an independent 2026 paired benchmark shows a semantic-layer document lifts accuracy by 17–23 points regardless of which frontier model is used, yet still tops out near 68% single-shot — so numbers must be computed in code, cited to source, and write actions gated by permissions plus human approval.

**7. Accounting-firm office management — expected modules and Israeli providers** — Globally the category (Karbon, TaxDome, Canopy) bundles CRM/client file, workflow with recurring deadline tasks, client portal + document requests, e-signature, time & billing, team capacity and an email/communication log, now with AI agents for follow-ups. In Israel these functions are mostly embedded inside ledger suites (FinBot, Xtram, SUMIT, Maven partially) or older dedicated tools (CPA Assist, Ardani), with the statutory-deadline tracker and שע"מ transmission as the local core.

**8. Conclusions — (1) capabilities that would beat built-in tools; (2) pitfalls that sank similar products** — An orchestration layer wins by owning the things no single ledger has an incentive to build — cross-ledger, cross-bank, cross-client truth with provenance, a forward-looking cash view and a grounded assistant with approval-gated actions — and loses if it overpromises autonomy, hides humans behind "AI", burns upstream API quota, or leaves customers unable to export their data.



### מוכנות רצף להטמעה אצל BDO/finbot_sumit_analytics.md

**1. FinBot (fin-bot.co.il / פינבוט): what does it give users for analysis and insight?** — FinBot is an accountant-office platform (single- and double-entry books, AI document capture, tax-authority transmission, branded client app) whose published "insight" layer is thin: a saved-configuration P&L, Excel export from every ledger/report, a bank-reconciliation dashboard, and an office home screen built around document-status counts, client-mix charts, a calendar and an exceptions-alert widget. No public developer API, no public price list, no documented cash-flow/KPI/BI screens and no AI chat assistant were found; open-banking connection is documented in the help center but contradicted by an older FAQ on the marketing site.

**2. SUMIT (business product and SUMIT Books for מייצגים): dashboards, reports, bank connectivity, AI, multi-client tools, and what is reachable by public API** — SUMIT Books documents a broad accountant toolset: trial balance in five layouts, P&L with period columns and gross-margin, debt aging, month-over-month change and continuity reports, a report generator (Diamond tier), company/personal/cross-office tax planning with recommendations, licensed open-banking sync with tiered and AI-assisted reconciliation, and (Oct 2026) a real-time office execution board. Almost none of this is exposed in the public API: the 84-path swagger is oriented to documents, payments, CRM and one journal-batch write call, so reports, ledgers, bank lines and cross-office views are portal-only.

**3. API pricing/quota model and efficient-read guidance (both vendors)** — SUMIT bills on a plan-plus-overage model with two separate monthly counters — "actions" and API calls — where included API calls are five times the plan's actions and each extra call costs 25% of the plan's extra-action price; accumulated overage above the plan price triggers an immediate collection attempt and, if it fails repeatedly, a full account block. FinBot publishes no API, quota or pricing model at all.

**4. Positioning: comparable analysis features in Rivhit, iCount, Green Invoice (morning) and Priority** — On their public pages, Rivhit is the only one of the four that explicitly markets management reporting (real-time snapshot, P&L, cash flow, debt aging, parameterised reports); iCount and morning present reports as a secondary bookkeeping feature and lean on open APIs and add-ons; Priority is a full ERP that now markets natural-language AI reporting. FinBot and SUMIT Books sit in the accountant-office segment, where the comparison point is Rivhit's representatives suite.

**5. Analysis/dashboard capabilities that appear to be table stakes in 2026** — Across SUMIT Books, FinBot and Rivhit, the baseline is a configurable P&L and ledger set with Excel/PDF export, automated bank and card feeds with assisted reconciliation, AI document capture, an exceptions/alerts surface, a cross-client reporting-status board, and client-portal exposure of reports; forecasting, KPIs and conversational analysis are not yet baseline.



### מוכנות רצף להטמעה אצל BDO/hashavim360_client360_kb.md

**1. What exactly is Hashavim 360 (חשבים 360)?** — "חשבים 360" is the current **brand of the whole Hashavim company/platform** (legal entity חשבים ה.פ.ס מידע עסקי בע"מ, part of Guideline Group) — a subscription bundle of professional knowledge bases, calculators, forms, an expert hotline and a new AI chat/agent — **not** a client-360 or practice-management product. It has a few client-adjacent tools (forms linked to client lists, client instruction letters, expense360 for representatives) but nothing resembling a per-client profile/dossier was found.

**2. Comparable Israeli knowledge products — and which sources are free/open vs licensed** — Commercial databases (Hashavim's כל מס/כל עובד, Takdin/Dinim, Ronen's tax database, Nevo) are proprietary subscription products whose editorial content cannot be used to build an internal KB without a licence; the **primary law itself is not copyrightable in Israel** (statutes, regulations, Knesset records, judicial decisions) and Tax Authority publications, CBS/BoI data and data.gov.il registries are openly accessible — that is the legally safe substrate for an internal AI knowledge base.

**3. Practice-management / CRM systems and what a "client 360" file contains** — Israeli practice tools centre the client file on **authority connectivity and reporting status** (שע"מ ייצוג, VAT/advances/withholding filings, annual-report quotas, extensions, capital declarations) plus tasks and collection; global tools (TaxDome, Karbon, Canopy) centre it on **communication timeline, work, documents, billing and custom fields**, now with AI client summaries. A strong client 360 combines both, and adds the financial KPIs/alerts layer that portfolio-analytics tools (Fathom, Silverfin) provide.

**4. Public Israeli data sources/APIs that can enrich a client profile automatically** — The strongest free, machine-readable source is **data.gov.il's CKAN API** (no key): Companies Registrar (≈734k entities, refreshed daily, with status / "מפרה" / last-annual-report fields), a daily company-changes feed, partnerships, liens, NPOs with financial totals, cooperatives and procurement. Tax-certificate, insolvency and restricted-account lookups exist as free public web services but without documented APIs, so automated use needs care (terms, privacy, rate limits). Shareholders/directors are **not** in the open data.

**5. Global best practice for AI knowledge bases in accounting (2025–2026)** — The leaders converge on the same architecture: **RAG over a curated, expert-maintained authoritative corpus, with inline citations, restricted web access (government sites only), a persistent client-context layer, calculations executed in code and shown, an explicit "I don't know", and human review as the final gate** — while independent evidence shows RAG alone still hallucinates materially, so verification UX and feedback loops are the real differentiators.

**6. What Israeli accountants say is missing — opportunities** — Hard, independent evidence of practitioner complaints is thin (no indexed surveys or forum summaries beyond vendor-supplied material), but the available signals point to four gaps: **privacy-safe professional AI** (people already paste payslips into consumer chatbots), **fragmented client information and authority-status tracking**, **fragile dependence on שע"מ and shifting deadlines**, and **no product that joins a cited knowledge base to the client's own data**.



### מוכנות רצף להטמעה אצל BDO/hashavshevet_integration.md

**1. Product landscape: editions, what large accounting firms run, and how client companies are organised** — There are two technically different targets: on-prem H-ERP (MS SQL Server, one installation holding many company databases, reachable only inside the firm's network or via the vendor's H-Connect relay) and H-WEB/WizCloud (SaaS, one "wizdb…" database per company, official REST API). I found no public source stating which edition large accounting firms run, nor any dedicated "accounting-office edition"; this must be asked of the firm directly.

**2. WizCloud (H-WEB / חשבשבת בענן) REST API** — An official, publicly documented REST API exists (docs.wizcloud.co.il, version 2.0.0, plus Swagger 1.0.0 and a NodeJS package). Auth is a per-user token issued by the company's super-user, exchanged daily for a 24-hour session token. Writes are rich (journal batches, index/accounts, documents, receipts, bank pages). Reads are NOT free-form: every read is the execution of a report pre-designed in the WizCloud report planner and issued "External", parametrised at call time — plus change-webhooks ("Triggers") on core tables. No rate limits or API pricing are documented.

**3. On-prem Hashavshevet: direct SQL/ODBC, schema, file interfaces, report generator, H-Connect API, and what the vendor permits** — The vendor officially permits third parties to READ on-prem data directly via ODBC (or via report→Excel) and publishes a table/field description, but explicitly forbids direct WRITES: all writes must go through its import interfaces (text/ODBC/Excel files run by the "Masofon2" auto-import tool, or the H-Connect API which itself only feeds Masofon2). A vendor API for on-prem (H-Connect) exists since version 2020 SP5: it is a relay through a vendor cloud server with signed requests, and its read path is again "run a pre-built report-generator report".

**4. How existing third-party tools connect to Hashavshevet in practice** — Public evidence is thin and mostly negative: I found no vendor that documents a live, direct Hashavshevet connector. What is documented is file-based exchange (movein/prm files, Excel/CSV), the vendor's own interfaces, direct SQL read by BI-style tools running inside the network, and — for the cloud product only — the WizCloud REST API used by wrappers.

**5. Federated / query-on-demand feasibility, on-prem gateway, security & compliance, and a 1-week pilot** — Query-on-demand is feasible on all three tracks but with different shapes: H-WEB via REST report calls from the cloud; on-prem via either the vendor relay (H-Connect, no inbound ports, report-only) or a small read-only agent inside the firm's network (SQL 1433 is LAN-only). Neither API documents rate limits or latency, so these must be measured in the pilot. Privacy-law obligations for an external processor tightened in August 2025 (Amendment 13); a Big-4-class firm will require a formal outsourcing/data-security engagement.

**6. Uniform file (מבנה אחיד / OPEN FORMAT 1.31: INI.TXT + BKMVDATA.TXT) as a vendor-neutral read path** — The uniform file is a legally mandated, fixed-width, per-business export that every registered Israeli accounting package must be able to produce; it carries the full journal (B100), the chart of accounts with opening balance and debit/credit totals (B110), document headers/lines/receipt lines (C100/D110/D120) and inventory items (M100). It is the most reliable vendor-neutral snapshot and reconciliation source, but it is a manual, per-company, per-period batch export — not an on-demand query path.

**7. Official partner / developer programme, contact routes, and costs** — There is no formal paid "developer programme" visible; the vendor runs a "תמיכה בבתי תוכנה" (support for software houses) track with free interface specs, a free demo, paid hourly consulting, an H-Connect service contract for the on-prem API, and self-service token issuance for the cloud API.



### מוכנות רצף להטמעה אצל BDO/open_finance_capabilities.md

**Key Question 1 — Top 10 under-used Open Finance capabilities, ranked by value for an accounting firm / CFO dashboard, and what it takes to adopt each** — Rezef wraps almost every platform endpoint in its client, but only the core AIS loop (consent journey → accounts/balances → transactions → local insights) and single hosted payments are wired into real workflows; ~60 of the 84 client methods are reachable only as thin admin pass-through routes with no service, cron or UI behind them. The highest-value gaps are (a) scale-onboarding mechanics (representative-forwarded consent, expiry tracking, webhook-triggered sync), (b) provider-computed analytics that need no ledger (daily balance history, financial-report job, monthly risk counters), and (c) the newer Financy "Business Systems" layer that reads Priority / Rivhit / SAP B1 / Morning / iCount and card-clearing settlements — which Rezef does not touch at all.

**Key Question 2 — Which analyses / dashboards can be powered purely by Open Finance data, without copying accounting data from the ledger** — Everything on the "cash, debt and bank-risk" side can be built from Open Finance alone — daily liquidity, balance trends, direct-method cash flow, short-term cash forecast, card and fee analytics, loans/deposits/securities schedules, bank-risk flags and a firm-wide consent/freshness board. Accrual views (P&L, VAT, receivables/payables ageing, invoice matching) cannot, unless the Financy Business-Systems layer is used as the reader instead of the ledger's own API.

**Key Question 3 — Regulatory and cost constraints that bite when onboarding dozens of client companies of an accounting firm at once** — There is no "representative consent": each client company must itself — through a signatory it has authorised for open banking, after a bank-side pre-authorisation step — approve access per bank, and re-approve when the consent expires. At scale the binding constraints are therefore operational (signatory availability, multi-signer accounts, per-bank setup, rolling renewals) and contractual (Financy cannot create connections programmatically and caps business accounts per plan, so a B2B platform contract with unpublished pricing is needed), not technical.



### מוכנות רצף להטמעה אצל BDO/rezef_analysis_dashboards_skills.md

**1. Dashboards — every screen, the route/service behind it, and whether the data is real** — There are ~55 routed screens (`frontend/src/App.tsx:438-499`). The newest family — `/d/<slug>`, `/budget`, `/pnl`, `/cashflow-detail`, `/ledger`, `/daily-reports`, Command Center tiles — is org-scoped, DB-only and honest-null. The older "analysis" family — `/executive`, `/kpis`, `/ai-analytics`, `/year-comparison`, `/cashflow`, `/bank-report`, `/forecasting`, `/customers` — is where the owner's complaint is accurate: it mixes the frozen `Transaction` plane, hard-coded targets, zero-instead-of-missing rendering, and one outright stub. The fixes for most of the visible ones exist only on the unmerged `feat/bdo-demo-p0` branch.

**2. Financial analysis depth — what exists, what a CFO/accountant would expect and is absent** — Cash and liquidity analysis is genuinely deep (13-week forecast, credit lines, intercompany netting, bank-vs-books gap). Classic accountant analysis is thin: ratios run on a pseudo balance sheet, no fixed assets/depreciation, no drill-down, no benchmarking, no multi-period trend pack, no product/segment profitability, no cross-client comparison.

**3. Moshko (AI assistant) — catalogue, dashboards-by-chat, learning loop, gates, weaknesses** — Moshko is broad and well-governed (121 tools, approval gate on every write, policy catalogue, audit, truth labels) but is weak exactly on analysis: it runs on a small model with a 1,024-token answer cap, has no balance-sheet/KPI/ratio/comparative tools, and its dashboard "skill" only creates an empty draft.

**4. Knowledge base — what exists, how it is retrieved, sizes, gaps** — There is a real but small professional KB (19 files, ~108 KB) plus a large SUMIT how-to corpus (~975 KB), retrieved lexically on demand by one tool. There is no tax-law corpus, no circulars or rulings, no Open Finance material in the runtime KB, no semantic retrieval, and no per-client knowledge.

**5. "Client 360" — is there a per-client profile/dossier?** — No. There is a client roster with operational status (connections, sync, required actions, net VAT) and a per-client `/d/` financial dashboard, but no client profile model and no client page that puts identity, tax profile, deadlines, documents, people, history and financials in one place. The operating-model document specifies such a profile; the code does not implement it.

**6. Skills — inventory, origin, what is only on branches, what is missing** — Of ~72 skill folders on `main`, three are project-authored (`sumit-file-expenses`, `council`, `rezef-operator`). The Israeli-accounting skills are generic third-party packs aimed at freelancers and households, not wired to Rezef's data or services. The four daily-operations skills exist only on an unmerged branch, and the five SUMIT-Books workflow skills the owner uses locally are not in the repository at all.

**7. Declared status vs code — contradictions** — The capability registry is cautious and mostly honest (1 implemented, 6 partial, 4 gated, 1 blocked) but stale; older status documents overstate. The real contradiction is between "fixed" claims that live on an unmerged branch and what `main` contains.

**8. Top ~10 demo-embarrassing defects/gaps and top ~10 quick wins** — Most embarrassing items are visible, verified, and already fixed on a branch or fixable by hiding a menu entry. The structural gaps (client 360, law KB, analysis depth in Moshko) cannot be closed in a week and should be presented as roadmap, not improvised.



### מוכנות רצף להטמעה אצל BDO/rezef_data_layer.md

**1. What sync paths exist today, which are live / retired / disabled, and which tables do they fill?** — There is one canonical ingestion engine (`SyncEngine`) that copies provider data into normalized local tables, plus one retired legacy path (`DataSyncService`) and three file-import paths that never call a provider. Scheduled SUMIT sync is already switched off in code and config; what still runs is manual/admin-triggered sync, an allowlist-only Open Finance nightly refresh, and DB-only crons. In practice the system is already "pull on explicit request, read from local DB", not "continuous sync".

**2. Is there a connector/adapter abstraction, or is SUMIT hard-wired? What can each integration class read/write?** — A real provider interface exists (`AccountingConnector` with normalized DTOs) and both live providers implement it, but it is read-only, sync-shaped, and selected by an `if source == ...` factory. SUMIT writes and many live reads bypass it and construct `SumitIntegration` directly in roughly 30 files. There is no Hashavshevet connector; Hashavshevet exists only as offline file importers.

**3. Which downstream consumers read local DB tables vs. call the provider live? What breaks if sync is turned off?** — Every analytical surface (ledger, P&L, balance sheet, cash flow, AR/AP aging, dashboards, forecasts, VAT/OPENFRMT/PCN874 output, morning cycle, most Moshko tools) reads local tables only. Turning sync off without a replacement feed does not error — it silently freezes or empties those surfaces. Only action-type features and a few lookup routes call providers live.

**4. Hashavshevet: what exists, how a Hashavshevet-source-of-truth org is represented, and what is missing for a recurring feed** — Hashavshevet support is three one-off, operator-run pieces: a chart-of-accounts CSV importer (script only), a journal importer that reads CSVs pre-extracted from the "export to accountant" MDB (no route, no script, no UI), and a DRAFT OPENFRMT exporter. There is no HESHIN/MOVEIN parser, no BKMVDATA reader, no movein.dat writer, no MDB reader and no API client. A separate, more productized "import-only client" mode exists for file-fed orgs, but its journal stays out of the derived ledger and its P&L mapping is hard-coded for one client's chart.

**5. Multi-tenant model: db-per-tenant status, onboarding an office with many client files, and what is missing** — Tenancy is one shared Postgres with `organization_id` scoping. The db-per-tenant layer exists as code but is wired to three read-only services and is not loaded by the API. An "office" is an ordinary `Organization` with a roster table (`SumitCompany`) pointing at client orgs; registration is one client at a time, in SUMIT or import-only mode. Access to a client file is by `OrganizationMembership` or by a SUPER_ADMIN header override.

**6. SUMIT cost-control machinery, and does a query-on-demand + cache layer already exist?** — Cost control is enforced at the network boundary and is strict: in `live` mode the whole SUMIT account (all orgs and the office together) is hard-capped at 50 requests and 10 paid actions per month. A read-through TTL cache exists, but only for Open Finance (`OfSnapshotCache`). There is no equivalent for SUMIT reads.

**7. Declared status in the docs, and where docs and code disagree** — The status docs are broadly honest about boundaries (books "blocked", OF "gated", SUMIT "partial"), and the October master-plan updates match the code on flags and caps. Disagreements are mostly staleness: branch/PR state, cron counts, the capability registry's wording on who may trigger admin routes, and several docstrings. The plan of record explicitly defers additional ERP connectors — the opposite of the new direction.

**8. Assessment: minimal architecture change for "source of truth stays external; Rezef queries + caches + orchestrates"** — Do not remove the local normalized tables; redefine them as a freshness-stamped cache fed lazily, and add Hashavshevet as a file-fed source behind the existing connector interface. The minimal change is about five focused pieces of work; the riskiest are ledger account typing for imported charts, overlap/double counting between sources, and the absence of any real-time Hashavshevet access.



### מוכנות רצף להטמעה אצל BDO/rezef_method_and_planning_audit.md

**Q1 (Part 1). How is cash flow computed end to end, and where can one economic event be counted twice?** — Cash flow is a hybrid with no single engine. Actuals are direct-method (summed bank rows), but at least three different row-selection rules feed the screens. Forecasts come from at least seven separate engines with different inputs (bank run-rate, budget lines, manual plan JSON, open AR/AP, document totals, legacy table). Double counting is handled by a dozen local, per-reader patches instead of one matching layer, and several readers do not have the patch.

**Q2 (Part 1). How are P&L, trial balance, balance sheet and budget-vs-actual computed? One canonical ledger or several?** — There is no canonical ledger. The "ledger" is rebuilt in Python on every request from documents with an 11-account chart, bank transactions are never posted to it, and at least four journal sources are kept in JSON blobs that different readers include or exclude. P&L has several parallel derivations that can return different numbers for the same period, and the monthly P&L mixes accrual and cash basis inside one total. The imported Hashavshevet journal cannot currently produce a real trial balance: its line schema does not match what the ledger reads.

**Q3 (Part 1). Is there a canonical data model (semantic layer)? How many aggregation code paths exist?** — No. Source tables are normalized per document type, but there is no fact layer (journal lines, classified bank lines, matches) that every analysis reads. Each service queries raw tables its own way; business state that should be data (classifications, budgets, loans, cheques, account mappings, closed months) lives in one schemaless JSON document per dashboard.

**Q4 (Part 1). Freshness and completeness: does each number carry source + as-of + completeness?** — Partly. The newer dashboards and `Live*` services carry source, an as-of date and an explicit missing label and refuse to show zero for missing data. The older services that still serve routes and bot tools return silent zeros. "As-of" does not have one meaning, and no number carries a completeness measure.

**Q5 (Part 1). Verdict: root methodological problems and what a correct method looks like** — The method is "many readers over raw tables, each with its own rules", where it should be "few facts, one matching layer, thin reports". The individual doctrines (honest-null, zero provider calls on read, derived flag) are sound; the structure that would make them hold everywhere does not exist.

**Q6 (Part 2). Inventory of planning and status documents; which claim authority, which conflict, which are stale** — There is one declared status board, but it has turned into an append-only changelog on top of a July plan, surrounded by roughly 30 other plan-type documents and 39 unmerged branches. The declared hierarchy is clear on paper and not followed in practice.

**Q7 (Part 2). What does the status board say is done / in progress / blocked right now?** — By its own gate structure the project is still at Gate 0–1 of 7: no gate from 1 to 6 carries a completion mark. Recent "done" items are almost all dashboard, budget and forecast features. The blockers are operational and owner-dependent, and several have been open since August.

**Q8 (Part 2). Is there a product definition and is scope coherent?** — There is a system mission ("a full Israeli bookkeeping and CFO system") and four internal roles, but no definition of the customer or buyer. The accounting-firm use case is absent from the planning documents on `main`. Scope has sprawled well beyond what one pilot month requires.

**Q9 (Part 2). Verdict: concrete planning problems and a lightweight structure** — The plan has a good north star and good safety doctrines, but no mechanism that keeps work on it: the board is a diary, priorities change without a recorded decision, done means "merged locally with tests", and branches and documents accumulate. A small fixed structure would fix most of it.



### מוכנות רצף להטמעה אצל BDO/skills_and_connectors.md

**1. What is already installed locally (baseline for a true gap list)** — The project already carries 64 skill folders in `.claude/skills` and 10 in `.agents/skills`; the lock file pins 27 skills, 26 of them from the `skills-il` organisation (accounting, tax-and-finance, government-services) plus `find-skills` from `vercel-labs/skills`. So Israeli tax/bookkeeping prose is largely covered; the real gaps are (a) close/reconciliation/variance *workflow* skills, (b) dashboard/generative-UI, (c) Hashavshevet/BKMV/PCN874 and Hebrew-RTL skills that exist in skills-il but were not installed, (d) essentially all MCP connectors (no `.mcp.json` exists in the repo), and (e) skill-supply-chain scanning.

**2. skills.sh directory: finance / accounting / bookkeeping / CFO / FP&A / dashboard / BI skills listed** — skills.sh has many finance-labelled skills, but the high-install ones are market-data/trading or generic "CFO advisor" personas; the accounting-operations skills with meaningful adoption are almost all Anthropic's (`knowledge-work-plugins`, `financial-services`, `skills`). Israeli coverage on skills.sh is exclusively `skills-il`, with low install counts (tens to low hundreds).

**3. Anthropic official skills and plugins relevant to finance/accounting** — Three first-party repos matter: `anthropics/knowledge-work-plugins` (finance, data, small-business, operations plugins), `anthropics/financial-services` (renamed from `financial-services-plugins`; fund-admin, financial-analysis, plus ready-made agents such as GL Reconciler and Month-End Closer), and `anthropics/skills` (xlsx/pdf/docx/skill-creator/mcp-builder). `claude-plugins-official` itself has no finance plugin. All are explicitly "draft for professional review" tools and are US-GAAP/SOX oriented — none is Israel-aware.

**4. Israeli-specific skill collections (skills-il / agentskills.co.il and others)** — `skills-il` is the only substantial Israeli collection: ~22 repos, actively pushed (most within the last week), MIT-licensed, bilingual (SKILL.md + SKILL_HE.md), with some process hygiene (SECURITY.md, CODEOWNERS, `evidence.json` claim audits, a Sigstore-attested release workflow) but very low stars (41 / 17 / 14 on the three relevant repos) and many prose-only skills. The project has installed 26 of roughly 100 skills in the three relevant repos; the notable uninstalled ones are `hashavshevet-data-tools`, `green-invoice`, `israeli-tax-coordination`, `israeli-amuta-compliance` and the localization set. A second source, `openaccountants/openaccountants`, has an Israel package with source-cited figures.

**5. MCP servers relevant to the domain: what exists and is maintained** — International ledgers are well served by vendor-run remote MCP servers (Xero, Intuit QuickBooks, MYOB, Zoho Books). For Israeli accounting systems there is essentially nothing official: the only item found is an unofficial `greeninvoice-mcp` npm package; no MCP server was found for SUMIT, iCount, Rivhit, Priority or Hashavshevet. Israeli open-data MCPs (data.gov.il, Bank of Israel rates, CBS, TASE, amutot registry) and bank-scraper MCPs exist as community projects. Database (Neon, Postgres), BI (Metabase, Superset, Power BI) and document-parsing (Docling) MCPs are official/maintained.

**6. Dashboard-building approaches for an agent in 2026 (React + FastAPI product, per-client dashboards)** — Two distinct needs map to two tools: (1) *in-product, per-client dashboards generated by the assistant* → a constrained generative-UI spec rendered by the product's own React components — `vercel-labs/json-render` is the best-fitting open implementation (catalog + Zod guardrails + streaming, chart/KPI components, React renderer) and is backend-agnostic because the artefact is JSON; (2) *one-off analyst deliverables* → Anthropic's `data:build-dashboard` (self-contained HTML) and data-visualization skills. Code-first BI (Evidence, Observable Framework) and embedded BI (Metabase/Superset) are alternatives when dashboards should be SQL-defined or self-served rather than AI-composed.

**7. "Vercel skills" and "Vercel desktop": what Vercel actually publishes** — "Vercel skills" = the open agent-skills tooling: the `skills` CLI (`vercel-labs/skills`, `npx skills`) and the skills.sh registry, plus Vercel's own small skill pack (`vercel-labs/agent-skills`, 8 front-end/deploy skills). "Vercel desktop" most plausibly refers to `vercel-labs/agent-desktop`, a computer-use CLI for agents released around 31 Oct 2026 — there is no Vercel end-user desktop app. Also relevant: json-render (generative UI), the AI SDK, `agent-browser`, and the `eve` agent framework.

**8. Security caveats for third-party skills (brief) and how to vet** — Skills are an executable supply chain: a SKILL.md is instructions the agent will follow with the user's permissions, and bundled scripts run locally. Independent scanning found roughly a third of public skills had at least one flaw and dozens were confirmed malicious, so every third-party skill should be pinned, read, scanned and sandboxed before use — especially in a system holding client financial data and API credentials.



### מתודולוגיית רצף ומקורות רשמיים/finbot_method_deep_dive.md

**1. Help-center walk: every category and article, and what the articles say per topic** — The public help center documents a two-sided product — an accountant workspace ("מייצגים - מערכת חדשה", internal name "Edge") and a white-label business-owner app — with 217 articles. It closes most gaps of the earlier notes: FinBot documents trial balance, balance sheet, ledger, continuity report, PCN874 file + API transmission, 856/857/102 files, a cross-client reporting board with bulk transmit-and-pay, uniform-file import/export, MOVEIN export, payroll-entry import, and a public income-issuance API. Fixed assets/depreciation and the annual-reports module are marked "coming soon"; inbound allocation-number verification, automatic bank matching, cash-flow and debt-aging reports are not documented.

**2. FinBot's workflow model — the method** — FinBot's method is a single shared file per business in which every document carries a status, every entry is either temporary or permanent, and every reporting period is a voucher that is open, closed, transmitted or paid. Work is split three ways: the client captures and confirms, FinBot's own staff verify the machine reading and run client support, and the accountant only confirms classification, closes and transmits. Chasing and period control are driven from two boards — one per employee, one per client.

**3. Data exchange: everything an external system could read from or write to FinBot** — FinBot exposes exactly one public write endpoint — `POST https://api.finbotai.co.il/income` with a per-business token — plus a private Make app and e-mail/WhatsApp intake addresses; there is no public read API and no webhook. Reading FinBot data means files: uniform-structure export (BKMVDATA/INI), MOVEIN.DAT, Excel/PDF/CSV from reports, or the full backup that SUMIT already consumes. In the opposite direction FinBot itself pulls income/expenses from Green Invoice, iCount, MyBusiness and SmartBee through the client's API keys.

**4. Company facts relevant to strategy** — The ownership claim is confirmed at group level from a primary source: Guideline Group held 70% of FinBot Ltd. (acquired March 2020), with Hashavim a wholly-owned sister subsidiary whose brand FinBot is marketed under ("מבית חשבים"); the group CEO personally bought a further 15% in October 2023. Guideline itself was taken private by its controlling shareholder in June 2025, so no public figures exist after that. FinBot publishes no customer counts and no prices.

**5. Independent voice (all secondary)** — Almost no independent, indexed review of FinBot by Israeli accountants or bookkeepers was found; what exists is vendor text, syndicated advertorial, and indirect market signals. The absence is itself a finding.

**6. Conclusions: what to adopt, what FinBot does not do, what could not be verified** — FinBot is worth studying for its operating discipline — statuses, two locks, client-signalled completeness, and boards at two grains — more than for its ledger depth or analytics. Its external surface is narrow (one write endpoint, files for reads), and several headline claims remain marketing.



### מתודולוגיית רצף ומקורות רשמיים/liron_eini_financy_agent_layer.md

**KQ1 — Who is "Liron Eini" professionally, and what are his public channels?** — No person named "Liron Eini / לירון עיני" could be found in connection with Open Finance, Financy, open banking or AI agents. The person who matches the description — and who is the guest of the podcast episode the team already summarised — is **Eliron Giny (אלירון ג'יני; also spelled Gini/Jini), co-founder and CTO of Open Finance (open-finance.ai)**; this note covers him and treats the requested name as a mis-transcription. His public output is a Hebrew Substack (12+ posts in 2026), a YouTube channel of daily AI shorts, and one confirmed podcast appearance; almost all of it is general "how to use Claude Code / agents" education, with Financy used as the demo data source — there is no published architecture paper, conference talk or accounting-specific material.

**KQ2 — The Open Finance / Financy product layer in detail (MCP server, Business Systems API per system, SUMIT quota, plans, limits, connection creation, B2B contract)** — Financy is a **synced store with read APIs**, not a live pass-through: bank data is a snapshot refreshed 1–4 times a day, and business systems are polled hourly to four-hourly and stored. For SUMIT specifically, Financy reads only the receivables side (sales documents, customers, ageing) using the customer's own SUMIT API key, so it **does consume the SUMIT account's own paid API allowance** (about 350–450 calls/month by the vendor's estimate) — it is not a separate channel. General-ledger, payables, supplier and inventory streams exist only for Priority, SAP Business One and (P&L only) Rivhit, all in beta; no trial balance or journal stream exists for any system.

**KQ3 — Write actions an agent can take, and the approval controls** — Banks are strictly read-only for agents; payments exist in the API but every payment is authorised by the payer at the bank. The only agent-reachable write is **document drafts in five invoicing systems**, which are issued only after a human clicks approve inside Financy — unless the user has switched that system to "Full access", which removes the approval for external AI apps.

**KQ4 — Published repositories and SDKs; other open-source work relevant to "AI agent for Israeli accounting/banking"** — The company's open-source footprint is small and recent: one actively maintained TypeScript CLI with an embedded MCP server and two bundled skills (7 stars), a zero-code Grok plugin with three skills, one archived skills repo and a 2023 quickstart. There is no SDK, no sample agent application and no accounting-specific agent code. The broader Israeli ecosystem offers bank-scraper MCP servers and a community skills collection, none referenced by the company.

**KQ5 — Architecture philosophy: data store or live fetch? Storage, retention, refresh limits, latency and cost per query, guidance on sync vs. live** — Documented behaviour is unambiguous: **Financy owns a database**. Bank data is stored as a refreshed snapshot, business-system data is synced and stored, and the company runs an analytics warehouse. "The LLM goes to the bank and the accounting system on each command" is true only one hop up — the agent calls Financy's API/MCP at question time and keeps no store of its own; Financy's store is what makes that cheap. The company publishes no latency or cost-per-query figures and no sync-versus-live guidance for Financy; the B2B platform docs actually instruct integrators to keep their own synchronised copy.

**KQ6 — Podcasts / webinars 2025–2026 describing under-used tools; concrete tool summaries** — Only one podcast appearance was found (episode 183 of "AI Pashut"), and it is conceptual; no webinars were found. The concrete, under-used tools are documented in the developer docs and help centre rather than in talks. The ones with the clearest accountant/CFO value are cross-integration receivables ageing, the 35-day change feed, card-clearing settlements (expected vs settled), monthly GL balances and payables for ERPs, the freshness contract, and the connect-link endpoint.

**KQ7 — Assessment (INFERENCE): what could be delegated to Financy's layer/MCP, what could not, and the dependency/competition risk** — (Everything in this section is inference from the findings above.) The "agent over Financy, no own database" design is technically and economically viable for read-only questions about one business's cash and receivables, and it is a reasonable way to bolt on read access to ERPs Rezef has no connector for. It is not viable as the core of a product that must join ledger to bank, keep an audit trail of its own decisions, and control SUMIT API spend: Financy exposes no ledger for SUMIT, no join, no history beyond 35 days, deletes data on disconnect, and adds SUMIT calls rather than removing them. Rezef's Postgres store is the asset, not the liability.



### מתודולוגיית רצף ומקורות רשמיים/sumit_webinars_function_inventory.md

**1. What do SUMIT's webinars and video tutorials teach (2024–2026)?** — SUMIT runs a fixed, recurring live-webinar programme (8 series for accountants, 2 for businesses) whose registration lives in the help center and, since 2026, inside the product chat; only a handful of recordings are public. The official YouTube channel instead carries about 90 short "overview" clips of 12–43 seconds (mostly published June–July 2026), a few long recordings (2024–2026), and — published 25 Nov 2026 — a 5-minute "automatic bookkeeping" video that announces auto-filing, scheduled automatic reconciliations and a "SUMIT MCP" connector for AI tools.

**2. What did SUMIT add in 2026 (business product and SUMIT Books)?** — The Books changelog (last edited 8 Nov 2026; newest entry October 2026) shows a 2026 arc of AI filing → auto-posting, cross-office tracking boards with bulk save/approve/transmit, a rewritten batch screen, a Books developer API, a test environment for everyone, and API-quota alerting. The public OpenAPI file changed again after the repo's 19 Aug 2026 snapshot: it now has 88 paths, including **read endpoints for bank/card transactions, customers and Books files**, and an OAuth2 scheme with Books read / filing / matching / reporting scopes.

**3. Which bulk / cheap read channels exist, what do they carry, and do they count against quota?** — Books data at ledger level (journal, account index, bank lines, reconciliation history) is available in bulk only through portal-initiated files — SUMIT-format backup, uniform-structure and Hashavshevet exports, Excel/PDF from report screens — most of them delivered by email and none listed by SUMIT as a billable action. On the business side there are three genuinely push-style free feeds (automatic copy of every income document to an email address, the scheduled "email alerts" module that mails any view as Excel/PDF/attachments, and period ZIPs of documents), plus trigger webhooks.

**4. How is API use priced and throttled, and what does SUMIT say about efficient use?** — As re-read on 27 Nov 2026: plans include a monthly number of *actions* and, separately, *API calls / automation tasks* equal to five times the actions; an extra call costs 25% of the plan's extra-action price; both counters reset monthly even on annual plans. SUMIT publishes no efficient-use guide — the only official efficiency aids are documented page sizes (up to 1,000 rows per list call), `listquotas`, the July 2026 quota-alert email, and the free test environment.

**5. Which tax-authority functions exist inside SUMIT, and which are reachable by API?** — SUMIT Books performs real online transmission ("שידור") and payment of VAT (incl. detailed PCN874), income-tax advances and withholding through the representative's connection, with cross-office bulk transmission, plus 856 file generation, withholding certificates, System 1000 sync, allocation numbers and 1301/6111. All of it is operated from portal screens. In the public REST spec only two things touch this domain: reading each file's tax settings (`getdatabase`) and writing journal batches; an OAuth scope named `booksreporting` exists but no path uses it.

**6. Function inventory — what exists, which channel reaches it, what it costs, whether the product already wraps it, and the cheapest check / do / verify** — Roughly 100 distinct functions across 11 domains: the business side (documents, customers, payments, CRM, messaging, admin) is almost fully API-reachable and already wrapped by the product's client; the Books side is reachable by API only for journal-batch write, file listing/settings and — new — bank lines, everything else being portal screens plus free export files. "Wrapped" below means a client method exists per `docs/SUMIT_API_REFERENCE.md`; the capability map notes that many wrapped methods are pass-through with no real workflow behind them.

**7. Conclusions: what should the product use that it does not, how to never burn quota, and what stayed unverified** — The biggest unused levers are the three new read endpoints (bank lines, customers, Books files) and SUMIT's free push/file channels (automatic document copies, scheduled email alerts, cross-office uniform-structure backup, report-detail exports). A disciplined month needs on the order of 40–80 counted calls per organisation; everything ledger-level should arrive by file.



### מתודולוגיית רצף ומקורות רשמיים/tax_authority_gov_apis.md

**1. חשבוניות ישראל: the official API(s) — what exists, and can a buyer/third party RETRIEVE invoices and allocation numbers?** — Yes — retrieval exists officially, and it is buyer-side. Besides the supplier-side allocation request, the Tax Authority publishes three customer-side ("צד לקוח") services: (1) invoice details by allocation number, (2) allocation number by invoice details, and (3) since the 2.2025 addendum, **`MultiInvoiceInformationApi/v1/Details` — a bulk service that returns all allocated invoices a customer received from its suppliers in a period (headers + optional line items)**. All are OAuth2 "User Restricted" (a human with a Tax Authority permission must authenticate; refresh lasts ~90 days). I found **no** published API to list invoices issued BY a taxpayer (the supplier already holds those), and no published rate limits or fees.

**2. Thresholds and timeline of the allocation-number mandate; what a buyer must verify** — As of late 2026 the threshold is **₪5,000 before VAT (since 1 June 2026)**; it was ₪10,000 from 1 January 2026. The original statutory glide path (25k → 5k by 1.1.2028) was accelerated in 2025, so the end-state arrived 19 months early; I found no further step scheduled for 2027–2028. Without an allocation number on an above-threshold tax invoice, the buyer may not deduct the input VAT, and the buyer's PCN874 must carry the 9-digit short allocation number matching the supplier's report.

**3. Access model for representatives (מייצגים) and machine access to representative systems (שע"מ)** — Two distinct models coexist. (A) חשבוניות ישראל uses the **digital-permissions model**: a business (or its "super admin") grants a named individual — who may be an employee of an accounting firm or software vendor — permission for specific digital actions; that individual's OAuth token then works for every entity that granted them permission. (B) Periodic reporting uses the **"representative linked to שע"מ" model**: the VAT periodic report API (and, per vendor documentation, income-tax advances and withholding reports) is callable only from a representative's software with the representative's identity, and the system checks the dealer is represented by that representative. I found no official API spec for PCN874, 856, 126 or 102 submission.

**4. Other government APIs relevant to an accounting system** — Open, key-less public APIs exist for exchange rates (Bank of Israel), price indices (CBS) and registries on data.gov.il (CKAN, including the Companies Registrar dataset). National Insurance offers a B2B web portal with payroll-file import rather than a documented public API. I found no central authenticated "government API catalogue" for business data and no machine-to-machine use of the national identification system documented publicly.

**5. MCP servers for Israeli government data** — There is **no official Israeli-government MCP server** that I could find — none from the Tax Authority, the National Digital Agency or any ministry. Everything available is community- or vendor-built on top of public APIs (data.gov.il CKAN, BOI SDMX, CBS, Knesset OData). No MCP server exposes the Tax Authority's חשבוניות ישראל APIs; the closest are vendor MCPs for invoicing SaaS products.

**6. How Israeli accounting systems integrate with חשבוניות ישראל today** — Universally: automatic allocation requests on issuance, behind a per-business Tax Authority connection renewed every ~3 months. Inbound: the ERP-class systems (Priority, Hashavshevet) document per-invoice **verification** and **retrieval of the allocation number/details** for supplier invoices via the customer-side APIs; cloud invoicing tools (Morning, iCount, Rivhit's developer module, SUMIT's documented API reporting) document only the issuance side. I found one vendor (InvoiceMatch) that markets a **bulk import of allocated purchase invoices from the Tax Authority** with reconciliation against the books and PCN874.

**7. Practical recommendation (INFERENCE — the researcher's synthesis, not sourced fact)** — A third-party orchestration product can realistically automate buyer-side verification and period-level import of allocated purchase invoices against the Tax Authority in 2026–2027, but only as a registered API consumer and only with each client's explicit, renewable permission and a human OAuth login about every 90 days. Filing and payment remain representative-gated and should stay owner-approved; PCN874/856/126/102 should be planned as file-generation plus manual upload.


---

## חלק ב — 46 הבדיקות הנכשלות ב-`main` (27/11/2026)

הרצה: `uv run --quiet python -m pytest tests/ -q -p no:cacheprovider` → 46 failed, 3555 passed, 10 skipped (14:51 דק'). אותה קבוצה בדיוק נכשלה גם על worktree נקי של `origin/main` וגם על ענף התיקון.

```
tests/test_alert_engine.py::test_low_cash_creates_alert
tests/test_cashflow_reads_budget_lines.py::test_projection_uses_the_same_budget_lines_as_budget_entry
tests/test_cashflow_watch.py::test_a_breach_in_the_coming_weeks_raises_a_critical_insight_with_its_week
tests/test_cfo_brain.py::test_cashflow_insight_fires_for_low_cash_balance
tests/test_cfo_brain.py::test_payables_insight_fires_for_cash_pressure
tests/test_dashboard_budget.py::test_public_redaction_strips_ids_planted_in_a_snapshot
tests/test_dashboard_eliav_ui_fixes.py::test_view_queries_do_not_grow_with_the_number_of_months
tests/test_dashboard_eliav_ui_r2.py::test_budget_page_of_a_user_who_cannot_read_the_whole_dashboard_is_the_entity_only
tests/test_dashboard_multi_entity.py::test_closed_months_apply_to_the_primary_entity_only
tests/test_dashboard_read_memo.py::test_query_count_of_a_two_entity_view_stays_under_the_ratchet
tests/test_dashboard_read_memo.py::test_the_view_reports_its_build_time_and_query_count
tests/test_eliav_dashboard_gaps.py::test_the_same_bank_account_is_not_summed_twice
tests/test_eliav_dashboard_gaps.py::test_disagreeing_copies_stay_unknown_and_a_short_number_is_not_an_identity
tests/test_expense_ocr_scheduler.py::test_scheduler_process_pending_expenses
tests/test_expense_ocr_scheduler.py::test_scheduler_respects_confidence_threshold
tests/test_forecast_rules_and_liquidity.py::test_food_group_hapoalim_balance_is_the_opening
tests/test_forecast_rules_and_liquidity.py::test_budget_entry_lines_change_the_13_week_forecast
tests/test_forecast_rules_and_liquidity.py::test_a_card_only_binding_still_reads_the_connected_checking_account
tests/test_local_client_import.py::test_import_only_mode_refuses_connector_even_if_credentials_are_added
tests/test_masav_routes.py::test_negative_balance_flagged_explicit_warning
tests/test_open_finance_bind_and_coverage.py::test_bind_does_not_call_the_provider_or_start_sync
tests/test_parity_checklist_generated.py::test_the_run_executes_exactly_what_the_registry_lists
tests/test_parity_honest_null.py::test_internal_double_computation_on_empty_data_is_not_ok
tests/test_parity_honest_null.py::test_the_unknown_verdict_says_why_in_hebrew
tests/test_parity_honest_null.py::test_the_daily_run_does_not_report_ok_for_an_empty_org
tests/test_parity_honest_null.py::test_a_synced_but_empty_org_is_still_not_green
tests/test_parity_honest_null.py::test_an_unknown_check_never_resolves_an_existing_alert
tests/test_parity_honest_null.py::test_unknown_does_not_raise_a_new_alert_either
tests/test_parity_service.py::test_freshness_ok_when_both_sources_synced_recently
tests/test_parity_service.py::test_freshness_stale_when_sumit_checkpoint_old
tests/test_parity_service.py::test_freshness_stale_when_of_checkpoint_old
tests/test_parity_service.py::test_balance_walk_ok_within_tolerance
tests/test_parity_service.py::test_balance_walk_mismatch_beyond_tolerance
tests/test_parity_service.py::test_balance_walk_skipped_when_no_prior_snapshot
tests/test_parity_service.py::test_balance_walk_skipped_when_no_of_accounts
tests/test_parity_service.py::test_balance_walk_skipped_on_stale_balance_as_of_timing_guard
tests/test_parity_service.py::test_balance_walk_skipped_when_balance_as_of_newer_than_as_of
tests/test_parity_service.py::test_crosscheck_absent_is_skipped
tests/test_parity_service.py::test_check_and_alert_creates_insight_for_mismatching_check
tests/test_parity_service.py::test_check_and_alert_dedups_on_fingerprint_across_double_run
tests/test_parity_service.py::test_check_and_alert_resolves_when_back_to_ok
tests/test_parity_service.py::test_check_and_alert_does_not_create_insight_for_nonauthoritative_mismatch
tests/test_parity_service.py::test_check_and_alert_does_not_resolve_active_insight_on_nonauthoritative_ok
tests/test_parity_verdict_persisted.py::test_the_unknown_verdict_is_written_to_the_daily_snapshot
tests/test_super_admin_org_override.py::test_super_admin_control_includes_command_center_queues
tests/test_sync_error_visibility.py::test_integration_status_surfaces_last_sync_error_without_flipping_connection_flag
```
