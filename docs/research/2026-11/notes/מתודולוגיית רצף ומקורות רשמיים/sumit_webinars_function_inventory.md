# SUMIT (incl. SUMIT Books) webinars, changelog and complete function inventory — what an external system can CHECK / DO / VERIFY, and the cheapest channel for each (as of 27 Nov 2026)

Research date: 27 Nov 2026. No logins, no forms, no authenticated SUMIT API calls, no code or tests run. Extends (does not repeat) `docs/research/2026-11/notes/מוכנות רצף להטמעה במשרד רואי חשבון/finbot_sumit_analytics.md` (26 Nov 2026).

Evidence labels used throughout:
- **[LIVE]** = public page fetched on 27 Nov 2026 (help center, pricing iframes, public OpenAPI file, OAuth metadata, YouTube channel pages).
- **[SNAPSHOT]** = SUMIT help-center text as digested in the repo (`docs/sumit_help_kb/01–12`, collected 13 Jul – 20 Aug 2026); the URL is the original public article.
- **[VIDEO-ASR]** = content taken from YouTube auto-generated Hebrew captions (noisy; wording approximate).
- **[REPO]** = statement about the product ("Rezef") taken from repo docs, not from SUMIT.
- **[VENDOR]** = SUMIT marketing/self-description, not independently verified.
- Inferences are kept in the *Inferences* blocks.

Cost-class legend (used in the inventory tables):
- **F** = free channel (portal screen, export file, emailed report; not on SUMIT's published list of billable actions and no API call).
- **C** = counted API call (draws from the monthly "API calls / automation tasks" counter).
- **A** = billable action (document creation, successful card charge, Masav charge, etc.). An API call that creates a document is C + A.
- **S** = special per-unit price (SMS, newsletter mail, 3DS attempt, Masav mandate…).
- **T** = trigger / automation task (counted in the same API/automation counter per the pricing article's wording; unit not defined).

---

## 1. What do SUMIT's webinars and video tutorials teach (2024–2026)?

### Takeaway
SUMIT runs a fixed, recurring live-webinar programme (8 series for accountants, 2 for businesses) whose registration lives in the help center and, since 2026, inside the product chat; only a handful of recordings are public. The official YouTube channel instead carries about 90 short "overview" clips of 12–43 seconds (mostly published June–July 2026), a few long recordings (2024–2026), and — published 25 Nov 2026 — a 5-minute "automatic bookkeeping" video that announces auto-filing, scheduled automatic reconciliations and a "SUMIT MCP" connector for AI tools.

### Cited Findings

**Recurring live webinars — SUMIT Books (representatives / מייצגים)** — article last updated 26 Jul 2026 [LIVE] — [ובינרי הדרכה קבועים - SUMIT Books](https://help.sumit.co.il/books/he/articles/10300775)
- "הדרכה על עקרונות מערכת SUMIT" — weekly; for representatives/office leads before migrating files. Topics: file template and dynamic office templates, ongoing bookkeeping, periodic reports, working with ledger / trial balance / P&L, year-end closing and retained earnings, client-side connection, cross-office ("רוחבית") work, support. Registration: `go.sumit.co.il/booksweb-sumit-Principles-reg-hc`.
- "הדרכת בסיס לצוותי המשרדים החדשים" — weekly; after migration. Topics: managing files, recording transactions in a batch (מנה), expense filing, importing transactions from the client's system, periodic reports, reconciliations, reports. Registration: `go.sumit.co.il/BooksWeb-Basic-training-permament-Hc`.
- "הדרכה ללקוחות המשרדים" — weekly; for the office's clients with a client side. Topics: uploading expenses, customers, issuing income documents, users and permissions.
- "הדרכה על יבוא הכנסות" — start of each month. Topics: importing income of clients working in SUMIT's business side, of clients using another system, import in uniform-structure format (מבנה אחיד) and in Hashavshevet format.
- "הדרכה על הכנת דיווחי מע"מ" — a few days before each filing deadline. Topics: pre-filing controls, fixing common errors, "what to do when the numbers don't add up", orderly-work tips.
- "הדרכה על התאמות וסנכרון בנקים" — after the VAT deadline. Topics: bank and card sync, bank/card reconciliations, card (ledger) reconciliations, semi-automatic quick reconciliations, automatic AI reconciliations.
- "הדרכת העמקה במערכת SUMIT" — monthly, end of month; for representatives/office leads. Topics: dynamic templates, file audit (ביקורת קבצים), preparing a balance for audit, control reports, bookkeeping reports, personal and cross-office tax planning, depreciation and adjustments.
- "הסודות של SUMIT" — for office leads; topics: "new tools and capabilities in the system" and efficiency tips and tricks. Registration: `go.sumit.co.il/ewjoxabooksweb-secrets-reg-hc`. (The earlier notes listed seven series; this eighth series is the one SUMIT itself positions as the new/under-used-features session.)

**Recurring live webinars — SUMIT Biz (businesses)** — article last updated 8 Jul 2026 [LIVE] — [ובינרי הדרכה קבועים - SUMIT Biz](https://help.sumit.co.il/he/articles/15691975)
- "הדרכה בסיסית על ניהול עסק ב-SUMIT" — monthly, first week, Tuesday 09:00. Topics: issuing documents, customers, products/services, managing the relationship with the accountant, efficiency tools.
- "הדרכה על גבייה ב-SUMIT" — monthly, first week, Tuesday 10:00. Topics: card clearing, intro to Masav charging, payment pages and payment links, standing orders, customer-debt management, tracking collection statuses.
- Paid one-to-one Zoom catalogue (article updated 3 Feb 2025) includes "מבוא ל-API של SUMIT" (common API methods and automation demos), "יצירת דוחות" (custom reports), "בניית CRM", "ניהול הוצאות" [LIVE] — [קטלוג הדרכות לעסקים וארגונים](https://help.sumit.co.il/he/articles/9713940)

**Where webinars are surfaced in-product** [LIVE] — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- Feb 2026: a new webinar-registration screen per employee (open webinars, one-click registration, history of registered/attended).
- Jul 2026: context-aware help on every screen (info pages, troubleshooting, a training video and registration to the relevant webinar, e.g. on the VAT-report screen); "hundreds" of items loaded, "about 1,000 more" announced [VENDOR].
- Sep 2026: all webinars available from the chat window; office ticket portal expanded; public feedback/ideas board at `sumit.ducalis.io/books-idea-inbox`.
- The Books pricing table lists "כניסה לוובינרים להנהלת חשבונות" as included support in every Books plan [LIVE] — [SUMIT Books pricing table](https://app.sumit.co.il/actionsbilling/bookspackagesiframe/)

**Official YouTube channel** — "SUMIT - סאמיט", handle `@SUMIT-ALWAYS-ON-IT`, linked from the footer of sumit.co.il [LIVE] — [YouTube channel](https://www.youtube.com/@SUMIT-ALWAYS-ON-IT)

Long recordings (publish dates from the watch pages; durations from playlist pages) [LIVE]:

| Title (Hebrew) | Published | Length | What it teaches |
|---|---|---|---|
| [הדרכה על 1301 עם סאמיט בוקס](https://www.youtube.com/watch?v=ynFatREp4O0) | 25 Jul 2024 | 27:02 | Recording of a first training on annual 1301 returns for single-entry files (description). |
| [הדרכה על שידור ישיר לרשויות עם סאמיט](https://www.youtube.com/watch?v=j-1PErnUEIs) | 1 Aug 2024 | 12:01 | Description: from 1 Jan 2024 reporting and paying the authorities by API from inside SUMIT, without a smart card per employee; states that from 1 Aug 2024 reporting to Shaam is possible only by a bookkeeper with a smart card or by API through "one of three approved systems" [VENDOR]. |
| [הדרכה ראשונה על סאמיט בוקס](https://www.youtube.com/watch?v=sPUVIF_YED8) | 18 Sep 2024 | 1:22:36 | First training for bookkeepers: intake of materials, processing, preparing reports, reporting and payment (incl. API); in double-entry: bank sync and quick/manual reconciliations (description). Most-viewed training (~2.2K views). |
| [סנכרון חשבונות בנק והתאמות בסאמיט בוקס](https://www.youtube.com/watch?v=JYi3MupLAPQ) | 18 Sep 2024 | 29:17 | Bank sync into the client file, quick (automatic) reconciliations, manual bank and card reconciliations (description). |
| [הסודות הקטנים של סאמיט 26 06 2025](https://www.youtube.com/watch?v=IYAtn5A_3rw) | 3 Jul 2025 (session 26 Jun 2025) | 1:09:48 | Description: "a full hour of developments… from June alone". [VIDEO-ASR] covered: navigating the changelog by month; new client-side file-upload screen; new item in file filing; a new double-entry tool that learns counter-entries for reconciliations; office efficiency reports (who is *not* reporting via API, journal-entry efficiency, bank-line and reconciliation efficiency); cross-office reporting tracker; VAT via API with instalments and VAT *refund* via API; default currency per file; "חתכים" (cuts/dimensions) at batch, transaction and account level with bulk update — presented as brand new; "מחולל דוחות" (Diamond plan; saved report templates; path: file > reports > more reports); personal and cross-office tax planning. When asked about converting balances to a foreign currency, the presenter says the aim is that users will not need to export to Excel for this. |
| [בואו לראות את סאמיט בפעולה](https://www.youtube.com/watch?v=-j4cmacJNYY) | 22 Oct 2025 | 41:48 | Sales/intro webinar for offices. Description lists: single- and double-entry, AI document parsing and classification, AI automatic reconciliations, direct transmission to authorities, bank and card sync, cross-office control reports, annual returns, file import with history. [VIDEO-ASR]: when a report is saved with the API method the system offers to create the payment journal entry automatically; "API report = report and payment"; a transmissions screen lists reports awaiting transmission; cheque images arrive with bank sync. |
| [דיווח ניכויים שנתי (856) במערכת SUMIT](https://www.youtube.com/watch?v=Od1Va6ZIKi8) | 24 Mar 2026 | 1:12:37 | [VIDEO-ASR]: supplier payments and dividends in 856; 102 totals must reconcile to 856; connecting "מערכת 1000" in three steps (produce file from SUMIT → receive validated file from System 1000 → load it) so supplier cards carry withholding settings; negative supplier/month amounts block the report; a "new 856 method" in which the dividend recipient is an owner current-account (חו"ז בעלים) rather than a supplier card, with a button on older files to switch to the new method. |
| [עובדים עם SUMIT — דוחות שנתיים (guest CPA)](https://www.youtube.com/watch?v=VsdCL_Z6ols) | 20 Aug 2026 | 29:58 | User-led session on annual returns (playlist "עובדים עם SUMIT": "trainings delivered by users of the system"). Content not transcribed. |
| [מעקב ביצוע](https://www.youtube.com/watch?v=USIDT9cslDA) | 5 Nov 2026 | 8:46 | Chapters (description): cross-office status picture; VAT — tracking, saving and bulk transmission to Shaam; income-tax advances — tracking and data sync; withholding — tracking and bulk save; National-Insurance advances — tracking and sync; monthly file tracking with cross-office data update; fees and profitability (income, work hours, costs); annual file tracking; full-screen real-time office view. |
| [הנהלת חשבונות אוטומטית](https://www.youtube.com/watch?v=9Vz8W4ItTZI) | 25 Nov 2026 | 5:29 | [VIDEO-ASR]: (1) **automatic filing** — when enabled, the system saves transactions straight to the batch with no human touch when recognition is "99% and above" and the transaction meets conditions; (2) new **table-mode filing** screen for the remaining files; (3) learned and user-defined automations for counter-entries (by account, identifying text, counter account); (4) with "automatic reconciliations" enabled the system performs reconciliations **every morning**; (5) audit screens — "ביקורת התאמות אוטומטיות" under reconciliation history, table-mode file audit, and the journal-entry *source* (automatic vs manual) visible in "איתור תנועות"; (6) cross-office sync of VAT / income-tax-advance / National-Insurance data and cross-office API transmission; (7) efficiency reports per employee and file; (8) import of withholding data via System 1000, Masav supplier-payment files, automatic closing entries on saving periodic reports, automatic client updates on payments to authorities; (9) **"SUMIT MCP"** — a new connection that lets AI tools "such as ChatGPT" (a second tool name is garbled in the captions) talk to SUMIT directly to perform actions and retrieve information in natural language. |

Short-form libraries [LIVE] (ages shown by YouTube on 27 Nov 2026):
- Playlist "ניהול תיק במערכת SUMIT (מבט על)" — 29 clips of 15–34 s, ~4 months old: all-files-of-a-file, VAT report, file settings, System 1000 withholding data, tax planning, depreciation report, transaction types, sort codes, account index, 856, reconciliation history, file filing, 102, advances report, bulk ledger printing, duplicate check, P&L, trial balance, quick reconciliations, ledger, quick counter-entries, manual reconciliations, accounts for automatic sync, bank/card reconciliations, income import, file upload, transaction search, batch screen, file screen — [playlist](https://www.youtube.com/playlist?list=PLcnc1P-1VlOM)
- Playlist "ניהול משרד במערכת SUMIT (מבט על)" — 17 clips: bookkeeping settings, all files, dynamic templates, bulk account-card data update, open correspondences, all-files settings, cross-section report by account type, cross-office tax planning, accounts for automatic sync, manual data sync, cross-office reporting tracker, reports for automatic transmission, **cross-office uniform-structure backup**, team progress status, office team management, efficiency reports, execution reports — [playlist](https://www.youtube.com/playlist?list=PLK1sglO5DV5c)
- Playlist "המודולים של SUMIT" — 44 clips of 12–43 s, 4–5 months old, one per module, including: API, triggers, email alerts (התראות בדוא"ל), dashboards (לוחות בקרה), view management, Hashavshevet export, future documents, budget management, internal bookkeeping, annual reports, Masav mandates / Masav returns, card replacements / card refunds, SMS, newsletter, stock, WooCommerce, PayPal, BlueSnap, Bit, Apple Pay, Google Pay, 3DS, attendance clock, work time, route planning, ERP, password policy, file storage — [playlist](https://www.youtube.com/playlist?list=PLf_ur-xeBNjg)
- Playlist "הדרכות SUMIT Books" — 6 videos: automatic bookkeeping (5:29), execution tracking (8:46), handling 856 errors (6:16), preparing 856 (5:27), what is included in 856 (5:01), managing supplier withholding data / System 1000 (4:46) — [playlist](https://www.youtube.com/playlist?list=PLcR7MX3fkOfw)
- Playlist "הטמעת המערכת במשרד (אונבורדינג)" — 7 videos ~7 months old: the settings principle, correct use of "file" vs "business", uploading expenses, uploading directly to a file and moving documents between files, file template, account types, P&L and trial-balance reports — [playlist](https://www.youtube.com/playlist?list=PLQElxJczm3IxoVLmZCd6Ed_62VlxAGQvj)
- Playlist "פיצ'רים נבחרים מהמערכת" — 6 videos ~1 year old: AI reconciliations (2:07), first 1301 training (2:25), cross-office tax planning (1:13), one-click file import with history (2:45), open-banking bank sync (2:26), one-click reporting to authorities (1:19) — [playlist](https://www.youtube.com/playlist?list=PLQElxJczm3IwlSO0fnPRbV18_djtjqfFO)
- Playlist "דיווחים לרשויות ושידור ישיר ב-API" — 8 items incl. "checking a detailed report in the simulator" (0:38), "cancelling a closed report" (0:25), "online reports to authorities API" (0:47), "manual correction of input VAT" (0:45) — [playlist](https://www.youtube.com/playlist?list=PLQElxJczm3IxlrPIXIjh5gN-hu4Zb_Ejk)
- Other playlists: journal intake (8 items incl. "download all expense images from the file", "export in Hashavshevet movein format"), general (16), client side (10, incl. "exposing accounting data to clients"), file creation with/without history (4), double-entry bank sync and reconciliations (4), annual reports (3), system updates (3), two "וובינרים" playlists (3 recordings in total), tips and tricks (1: periodic reports for clients who keep books in an external program) — [channel playlists](https://www.youtube.com/@SUMIT-ALWAYS-ON-IT/playlists)
- A training video embedded in the June 2026 changelog (856 closing) is no longer available on YouTube (status "video unavailable" on 27 Nov 2026) [LIVE] — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)

**Features SUMIT itself presents as new or under-used**
- The deep-dive webinar syllabus is: dynamic templates, file audit, balance prepared for audit, control reports, tax planning (personal and cross-office), depreciation and adjustments [LIVE] — [ובינרי הדרכה קבועים - SUMIT Books](https://help.sumit.co.il/books/he/articles/10300775)
- "דוח סטטוס התקדמות הצוות" measures per-employee adoption of capabilities such as trial balance, 856, continuity reports, cross-office tax planning, advances sync, complex transactions and import declarations [SNAPSHOT] — [סטטוס התקדמות הצוות](https://help.sumit.co.il/books/he/articles/11652647)
- The March 2026 "reporting efficiency" report shows what percentage of reports were made "efficiently (by API)"; the May 2025 journal-entry and reconciliation efficiency reports show the share created without manual typing / by quick or AI reconciliation [LIVE] — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)

### Inferences
- SUMIT's own "advanced" curriculum and its efficiency reports point at the same under-used set: API transmission, quick/AI reconciliation, automation rules, cross-office trackers, control reports (continuity, month-over-month, cross-section by account type), tax planning, dynamic templates, cuts (חתכים) and the report generator.
- The 25 Nov 2026 video marks a shift from "AI suggests, human confirms" to unattended posting (auto-filing at ≥99% recognition, reconciliations every morning) with audit-after-the-fact screens. An external control layer should therefore read the journal-entry *source* flag and the automatic-reconciliation audit list rather than assume a human touched each entry.
- Webinar content is mostly generic onboarding; the changelog and the short "מבט על" clips are the better machine-readable index of what exists.

### Gaps
- Live webinar sessions (the eight Books series, two Biz series) are behind registration; apart from the recordings above, their content is known only from the syllabus bullets.
- Transcripts were read (auto-captions, via the public transcript panel) for four videos only: 9Vz8W4ItTZI (full), IYAtn5A_3rw, Od1Va6ZIKi8 and -j4cmacJNYY (keyword-filtered excerpts). The other long recordings (sPUVIF_YED8, JYi3MupLAPQ, j-1PErnUEIs, ynFatREp4O0, VsdCL_Z6ols) were not transcribed; their summaries are from descriptions only.
- No public documentation of "SUMIT MCP" was found (no help article, `sumit.co.il/mcp` and `app.sumit.co.il/developers/mcp/` return 404); web search returns only third-party wrappers (Zapier MCP, viaSocket). Its tool list, auth and metering are unknown.
- Exact publish dates were captured for 13 videos; for the rest only YouTube's relative age ("4 months ago") is known. The channel "videos" tab was read only to the first 30 items.
- The business-side help center has no 2026 changelog collection (latest entries are "עדכון מערכת 24.12.x"); business-side changes are reported inside the Books changelog [LIVE] — [עדכוני מערכת collection](https://help.sumit.co.il/he/collections/3277664)

---

## 2. What did SUMIT add in 2026 (business product and SUMIT Books)?

### Takeaway
The Books changelog (last edited 8 Nov 2026; newest entry October 2026) shows a 2026 arc of AI filing → auto-posting, cross-office tracking boards with bulk save/approve/transmit, a rewritten batch screen, a Books developer API, a test environment for everyone, and API-quota alerting. The public OpenAPI file changed again after the repo's 19 Aug 2026 snapshot: it now has 88 paths, including **read endpoints for bank/card transactions, customers and Books files**, and an OAuth2 scheme with Books read / filing / matching / reporting scopes.

### Cited Findings

All items below are from the changelog unless stated [LIVE] — [SUMIT Books - עדכונים שוטפים על המערכת](https://help.sumit.co.il/books/he/articles/6413230)

| Month (2026) | Notable additions |
|---|---|
| Jan | File → complex transaction / self-invoice / import declaration directly from filing; 1301 work papers; new import options (FX from "קוד בינה", bank lines and reconciliations from FinBot, expense images from Rivhit, stock-balance transactions from "עצמאית") and bulk import of many files; single-transaction view screen; public "find an accountant" directory; merging transactions per account key becomes default. |
| Feb | New file screen; **"ביצוע פעולות ב-AI בצד העסק"** (AI actions in the business side); cutting a large Hashavshevet import by year inside SUMIT; trial balance in a chosen foreign currency; all-files rule settings for document issuing in bulk; webinar registration screen; new report of supplier payments (Masav files) by supplier and month; customer status stages, notes and contact history; **automatic import of income to the file after each document is created**; "household expenses" transaction type with recognition percentage. |
| Mar | Work-time module integration; business-number column in "my businesses"; Word files accepted in filing; new depreciation-lines mechanism; **file merge**; **reporting-efficiency report (share reported via API)**; debit/credit totals on bank lines by date range; new AI file-recognition engine ("over 99%" of previously failed samples) [VENDOR]. |
| Apr | New all-files screen with tabs (active / in review / frozen); terminal assignment per charge type; Hapoalim private-account verification; visible markers for hidden / linked / inherited fields in views and reports. |
| May | **AI expense filing 2.0** for Silver plans and up; **client correspondence on an expense** (document leaves filing until resolved); client marks handled bank lines; **tax-authority connection split into two types — allocation numbers vs online transmissions — with visible status**; temporary views extended from 24 hours to 30 days; filters remembered; faster PDF generation; one-click completion of missing allocation numbers (business side too); issuing documents from bank lines on the client side. |
| Jun | Reconciliation with complex FX counter-entry; **debt-aging report**; cross-office account-card data update; business-home **dashboard of bookkeeping data**; **cross-office reporting tracker**; new report statuses reflecting stage and method; file attached to an existing transaction in filing; **module store** and **integrations center**; duplicate screen recognises storno pairs; Palestinian-supplier / H-record exemption from allocation numbers; non-bank cards arriving with Leumi/Hapoalim sync; automatic tax-ID completion in 856; split of "payment type" between manual bank transfer and Masav in income reports; **file setting "counter account for VAT payment via API"**; Excel upload of taxpayers for bulk annual reports; **"new developer interface over the bookkeeping system via API"** with a payroll product as first integration (journal entries created in a dedicated batch); training videos for key screens; **pilot of card payment for advances reports via API** (alpha, joined through support); **rewritten batch screen** with real-time balance indicator, VAT typed as a percentage, editing mismatched transactions as complex ones. |
| Jul | WooCommerce plugin: Bit opens the app directly; file-list Excel export now shows file status; negative-amount explanation in 102 for 856; sync status and last-transaction date on cash/bank cards; company tax planning now includes withholding; **email alert when nearing the monthly API-call quota**; merged supplier-withholding screen with System 1000 (view, edit, sync, export); page-split suggestion in filing; VAT updates in dynamic-template transaction types propagate to linked files; bulk-transmission screen improvements incl. manual-approval marking; **"check tax-authority connection health for transmissions"**; context-aware help on all screens; "contains" filters on all document views. |
| Aug | Internal-bookkeeping settings trimmed; **"new API call that creates businesses fully automatically"**; **bulk update of journal transactions in a batch** (aimed at batches imported from file or API); "representative in Shaam" setting now drives transmission-file generation per representative; cancelled duplicate report handling; rounding in 1301 P&L; supplier tax-ID update propagates to unreported transactions; file transfer between offices lands on the new office's home screen. |
| Sep | New 1301 version, module officially out of beta; per-month self-employed/employee status for National Insurance in annual report; System 1000 export split into chunks of 1,000 suppliers; marker for test-terminal card transactions; **test environment opened to all customers**; **cross-office file audit in a batch** ("a significant step toward automatic bookkeeping in single-entry"); delete all files with the same business number; quick transaction-detail view; **Excel export added to: duplicate check between batches, cross-office reporting tracker, debt aging**; **cross-office saving and approval of reports in all files**; reference-2 column and unified search in reconciliation history; live-updating cross-office tax planning; reserve-duty credit points; temporary views get a semantic link (`/accounting/documents`); major WooCommerce plugin release; webinars inside chat; office ticket portal; feedback board. |
| Oct | Optional "all office staff get owner permission in clients' businesses" (not recommended by SUMIT); default vs exceptional permissions shown in the business; **"מעקב ביצוע 2.0"**; **monthly and annual cross-office reporting trackers**; **per-report-type trackers with tabs by stage and one-click save / approve / report for all**; remembered file view configuration; home page can be the tracking dashboard; payment page that identifies existing customers and lets new ones open an account; **reconciliation automation + reconciliation audit**. |

Details of the October–November additions [LIVE]:
- "מעקב ביצוע" has seven categories — file tracking, VAT, income-tax advances, withholding, National-Insurance advances, National-Insurance withholding, payroll execution; statuses are colour-grouped (red: receiving/entering materials, awaiting save; yellow: awaiting approval; green: not for reporting / completed); filter by file manager; URL `app.sumit.co.il/books/reporting/`; available to all office users (article updated 29 Oct 2026) — [דוח מעקב ביצוע](https://help.sumit.co.il/books/he/articles/5836730)
- Reconciliation automation: rules keyed on account card + text in the transaction-details field + counter account; statuses (new / active); a per-file setting "ביצוע התאמות אוטומטיות" turns suggestions into automatic execution; can be enabled across files from "הגדרות של כל התיקים" in table-edit mode; results are reviewed in reconciliation history (article updated 11 Nov 2026) — [אוטומציית התאמות](https://help.sumit.co.il/books/he/articles/17884120)

**Public API changes** — comparison of the public OpenAPI file fetched 27 Nov 2026 with the repo snapshot `docs/sumit_swagger_v1_2026-08-19.json` [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json), rendered at [SUMIT API documentation](https://app.sumit.co.il/developers/api/)
- 88 paths (was 84). **Added:** `/accounting/customers/list/`, `/accounting/customers/get/`, `/banks/accounts/listaccounts/`, `/banks/transactions/listtransactions/`, `/books/databases/listdatabases/`, `/books/databases/getdatabase/`. **Removed:** `/creditguy/gateway/getreferencenumbers/`, `/customerservice/tickets/create/`.
- Every path now carries a prose description and a "Required scopes" block; schemas grew from 304 to 335.
- New security scheme `SUMITOAuth` (authorization-code flow, `app.sumit.co.il/oauth/authorize` and `/oauth/token`) with scopes: `full` ("equivalent to a private API key"), `readonly`, `customers`, `accounting`, `expenses`, `booksbasic`, `banks`, `booksreadonly` ("Read access to Books reports, batches, tax advance calculations, and duplicate transactions"), `booksfileexpenses` ("Books expense filing, file splitting, and rejection"), `booksmatching` ("manual reconciliation, matching history, and pending matches"), `booksreporting` ("Books batch reporting for social security, VAT, income tax advances, and tax withholding"). The same scope list is published in the OAuth server metadata (PKCE S256, revocation endpoint) — [OAuth authorization-server metadata](https://app.sumit.co.il/.well-known/oauth-authorization-server)
- Scope usage in the published paths: 44 paths require `full`; 16 accept `full` or `readonly`; the two bank paths accept `full` or `banks`; the two Books database paths accept `full`, `readonly`, `booksbasic` or `booksreadonly`; `createbatch` requires `full`.
- `/banks/transactions/listtransactions/`: one account per call, optional `DateFrom`/`DateTo`, newest first, page size 10–1000; each row carries date, value date, description, reference, signed amount, currency, balance, `Pending`, and card fields (bank payment date, original amount/currency, instalment number/count). `/banks/accounts/listaccounts/` returns all stored bank and card accounts in one response incl. `LastSyncDate` and `RemovedFromBank`. Both "require the Banks application".
- `/books/databases/getdatabase/` returns per-file identity plus tax settings: entry system, linked company/customer IDs, income-tax / withholding / deductions file numbers, VAT / income-tax / withholding / National-Insurance reporting intervals, advance-payment percentage and fixed advance amount. `listdatabases` pages 10–100.
- `/books/transactions/createbatch/`: each transaction needs `AmountILS`, `ReferenceDate` and at least one existing debit or credit account code; the file must not be frozen/read-only or a dynamic template; batch and transactions are saved atomically; returns `BatchURL`; "each successful call creates a new batch".
- Paging is now documented: `documents/list` and `customers/list` 10–1000 per page; `payments/list` up to 1,000 per page with a required date range; `getdebtreport` is unpaged for the whole organisation.

### Inferences
- The four Books scopes (`booksreadonly`, `booksfileexpenses`, `booksmatching`, `booksreporting`) describe operations for which **no path is published** in the public OpenAPI file. Together with the "SUMIT MCP" announcement two days earlier, the likeliest reading is that SUMIT has built (or is rolling out) Books read/file/match/report operations that are exposed through OAuth/MCP before — or instead of — the public REST reference. This is unconfirmed.
- Repo statements dated Aug–Sep 2026 — "84 endpoints", "bank module has no API", "the only path under /books/ is createbatch" — are stale as of 27 Nov 2026.
- Two client methods documented in the repo (`get_reference_numbers`, `create_ticket`) now point at paths that are no longer in the public spec.

### Gaps
- Changelog entries for November 2026 do not exist yet on the page (last edit 8 Nov 2026).
- Whether the six new paths are live for all plans, and whether `/banks/*` on an office account returns client-file bank lines or only the calling company's own accounts, is not stated.
- The linked article for the advances-by-card pilot (15643065) returns 404.
- "AI actions in the business side" (Feb 2026) has no description beyond the headline.

---

## 3. Which bulk / cheap read channels exist, what do they carry, and do they count against quota?

### Takeaway
Books data at ledger level (journal, account index, bank lines, reconciliation history) is available in bulk only through portal-initiated files — SUMIT-format backup, uniform-structure and Hashavshevet exports, Excel/PDF from report screens — most of them delivered by email and none listed by SUMIT as a billable action. On the business side there are three genuinely push-style free feeds (automatic copy of every income document to an email address, the scheduled "email alerts" module that mails any view as Excel/PDF/attachments, and period ZIPs of documents), plus trigger webhooks.

### Cited Findings

| Channel | Carries | How triggered / scheduled | Limits | Quota |
|---|---|---|---|---|
| **SUMIT-format file backup** | "Most complete": journal, accounts, bank lines, reconciliation history, files; proprietary, re-loadable only into SUMIT; does not keep which employee made each entry | Per file: עוד > קישורים נוספים > גיבוי תיק בפורמט סאמיט; sent by email | Link available 7 days; restore = new file | F |
| **Backup history per file** | Point-in-time SUMIT-format backups | Automatic; download from file menu | Plan-gated (see conflict below) | F |
| **Uniform-structure export (מבנה אחיד), per file** | Accounts and journal transactions only — no reconciliations, bank lines or files; opening balances in the standard's dedicated field | Per file menu; re-export of already exported transactions possible | Opening-balance quirks on import | F |
| **Cross-office uniform-structure backup** | Uniform-structure files for *every* file in the office, one folder per file in a ZIP | ניהול המשרד > גיבוי רוחבי במבנה אחיד; options: year, prior-year results as retained earnings or per card, exclude year-end entries, closed batches only or incl. open | 15–30 minutes or more; link by email | F |
| **Hashavshevet-format export (Books)** | Accounts and journal (movein); three methods (flexible — recommended, detailed, short) | Per file menu | No bank lines / reconciliations / files | F |
| **Hashavshevet export (business side)** | Income documents as journal movements with account keys; basis for Rivhit (Heshin.dat + Movein.dat) and Priority Zoom (MOVEIN.DAT, detailed method) | Module "יצוא לחשבשבת": choose period → automatic email; mark documents as "old" to prevent double export | From "התחלה" plan; account-key editing needs the bookkeeper role | F |
| **Income export in uniform structure (business side)** | Income documents of the period + account cards + journal entries, ZIP | Accounting portal > more options > export; two-step (preview, then download); monthly / bi-monthly / quarterly / annual / custom | — | F |
| **"הורדת מסמכים לתקופה" report** | All income and expense documents of a period as PDFs in a ZIP | Reports page → choose period and copy/original → ZIP by email (can be sent to a client address) | 10,000 documents per send; 3 downloads a month (support can raise); link valid two weeks | F |
| **Automatic copy of every income document by email** | The issued document, immediately after issuing | One-time setting in the income module (address that receives a copy of each document) | — | F |
| **"התראות בדוא"ל" module (scheduled view mailer)** | Any folder + view: summary table as Excel/PDF, the cards themselves as PDFs, or attached files (e.g. periodic expense images) | Periodic schedule, "any information type, any frequency"; rich mail subject/body | "Technical module for advanced users — no regular support"; from "צמיחה" plan | F (not on the action list; whether a scheduled send counts as an "automation task" is not stated) |
| **Monthly report by email / materials download** | Materials for the accountant (expense files, income) | Monthly reminder around the 5th (frequency adjustable, sent only when new documents exist); best practice is to set the accounting office's email as recipient | 250 files per download, 500 per month; monthly report mail up to 10 times a month | F |
| **Standing-orders monthly summary** | Summary of the automatic standing-order cycle | Automatic step 4 of the standing-order process, to the business / accountant | — | F |
| **CSV / Excel export from any folder or view** | Whatever the view shows (customers, documents, document lines, standing orders, payments…) | Folder > more options > export data > CSV; full Excel backup also exists | Remove filters for a full export | F |
| **Bank / card line export (business side)** | Bank and card lines for a period | "צפייה בשורות" > "יצוא שורות": Excel or Hashavshevet `bankin.dat`; monthly / bi-monthly / quarterly / annual / custom | Banks module | F |
| **Open bank lines export (Books)** | XLSX with two sheets — journal entries and bank lines — still unreconciled | Manual reconciliations > print/export; or bank-lines screen filtered on empty reconciliation column | — | F |
| **Report-screen exports (Books)** | Trial balance, P&L, ledgers (single and bulk; PDF / Excel / print, large bulk falls back to HTM), debt aging (Excel since Sep 2026), duplicate check (Excel since Sep 2026), cross-office reporting tracker (Excel since Sep 2026), file list with status (Excel since Jul 2026) | Manual, per screen | — | F |
| **Periodic-report detail export** | Before saving: detailed PDF or XLSX; VAT XLSX has sheets for summary, transactions, exempt transactions, inputs, equipment inputs. After saving: "פירוט תנועות" with XLSX/PDF | Manual, per report / history entry | A cancelled report no longer shows its detail | F |
| **Report generator (מחולל דוחות)** | Custom reports over transactions, ledger, bank lines or account cards with saved filters | Per file; saved templates | Diamond plan and up | F |
| **Client-portal exposure (הנגשה)** | P&L, trial balance, VAT and advances history, ledger, bulk ledgers shown to the client; closed batches only or incl. open | Office default or per file | Client-side views are forecasts, not filed figures | F |
| **Trigger webhook** | All fields of the changed card *as shown in the chosen view*, JSON or FORM; linked fields from other folders are not included | Event on a folder (+ optional view): `CreateOrUpdate`, `Create`, `Update`, `Archive`, `Delete`; created in the portal, by Zapier/Make, or by `/triggers/triggers/subscribe/` | 10 s timeout, retry after 30 s, 5 attempts, then the trigger is suspended; no signature documented | T (see §4) |
| **API list calls** | `documents/list`, `customers/list`, `banks/transactions/listtransactions` (≤1,000 per page), `payments/list` (1,000 per page), `getdebtreport` (unpaged), `crm/data/listentities`, `stock/list`, `incomeitems/list`, `books/databases/listdatabases` (≤100) | Pull | ~100 calls/minute throttle | C |

Sources for the table: [הדרכים השונות ליצוא נתונים מהתיק](https://help.sumit.co.il/books/he/articles/6043650) [SNAPSHOT]; [גיבוי ושחזור תיקים](https://help.sumit.co.il/books/he/articles/6259341) [SNAPSHOT]; [היסטוריית גיבויים בתיקים](https://help.sumit.co.il/books/he/articles/12033661) [SNAPSHOT]; [יתרות פתיחה ביצוא ויבוא מבנה אחיד](https://help.sumit.co.il/books/he/articles/15163539) [SNAPSHOT]; [גיבוי רוחבי במבנה אחיד](https://help.sumit.co.il/books/he/articles/14838817) [SNAPSHOT]; [יצוא נתונים בפורמט חשבשבת](https://help.sumit.co.il/he/articles/5988377) [SNAPSHOT]; [יצוא אל ריווחית](https://help.sumit.co.il/he/articles/5836728) [SNAPSHOT]; [יצוא אל פריוריטי זום](https://help.sumit.co.il/he/articles/5836720) [SNAPSHOT]; [יצוא הכנסות במבנה אחיד](https://help.sumit.co.il/he/articles/11002514) [SNAPSHOT]; [גיבוי מסמכים באמצעות המייל](https://help.sumit.co.il/he/articles/5830492) [SNAPSHOT]; [עותק מכל מסמך לכתובת מייל](https://help.sumit.co.il/he/articles/5846653) [SNAPSHOT]; [מבוא להתראות בדוא"ל](https://help.sumit.co.il/he/articles/8426640) [SNAPSHOT]; [העלאת חומרים](https://help.sumit.co.il/he/articles/6183381) [SNAPSHOT]; [מגבלות ניהול המידע במערכת](https://help.sumit.co.il/he/articles/9394082) [SNAPSHOT]; [איך שומרים/מגבים את הנתונים](https://help.sumit.co.il/he/articles/5835260) [SNAPSHOT]; [יצוא שורות בנק ואשראי](https://help.sumit.co.il/he/articles/15156768) [SNAPSHOT]; [ייצוא שורות בנק פתוחות להתאמה](https://help.sumit.co.il/books/he/articles/12146279) [SNAPSHOT]; [צפיה ויצוא פירוט תנועות שנכללו בדיווח](https://help.sumit.co.il/books/he/articles/12972324) [SNAPSHOT]; [מבוא לטריגרים](https://help.sumit.co.il/he/articles/6324125) [SNAPSHOT]; [שליחת Webhook](https://help.sumit.co.il/he/articles/11577644) [SNAPSHOT]; [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json) [LIVE]; [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230) [LIVE].

Other findings:
- Backup-history plan gate conflict: the help article says automatic backup history is available from the Gold plan — [היסטוריית גיבויים בתיקים](https://help.sumit.co.il/books/he/articles/12033661) [SNAPSHOT]; the Sep 2025 changelog entry says "download and restore backup history… Diamond plan and up" — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230) [LIVE].
- A ready-made view "נתונים לטריגר" in the card-clearing module contains only successful charges with the customer's email and phone and covers every payment in the system — [תצוגה מוכנה לבניית אוטומציה אחרי תשלום](https://help.sumit.co.il/he/articles/5846658) [SNAPSHOT]
- `subscribe` accepts `URL`, `Folder` (name or numeric ID), optional `View` (stored view ID) and `TriggerType`; an existing trigger with the same URL, folder and event is not duplicated; `unsubscribe` matches by URL and can remove subscriptions across folders, views and event types [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- Zapier's official SUMIT app exposes one instant trigger — "Card Updated" (created / updated / archived / deleted; folder, view, type) — and seven actions: Create Document, Send SMS, Add Recipient to SMS Mailing List, Add Recipient to Email Mailing List, Create Card, Get Card, Update Card [LIVE] — [Zapier: SUMIT integrations](https://zapier.com/apps/sumit/integrations)
- SUMIT documents official Make and Zapier apps; triggers are included from the "צמיחה" plan — [אינטגרציה מלאה עם Make](https://help.sumit.co.il/he/articles/5840257) [SNAPSHOT]; [SUMIT business pricing table](https://app.sumit.co.il/actionsbilling/packagesiframe/) [LIVE]
- The public API is REST-style POST only; no GraphQL and no batch/bulk-export endpoint appears in the 88-path spec [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- SUMIT's own stance on self-backup: all data is backed up continuously by SUMIT, but after a payment stop or cancellation there is no commitment to data access — [איך שומרים/מגבים את הנתונים](https://help.sumit.co.il/he/articles/5835260) [SNAPSHOT]; [תנאי שימוש](https://help.sumit.co.il/he/articles/10340800) [SNAPSHOT]

### Inferences
- For trial balance / ledgers / journal there is still no published API path; the cheapest machine-readable source is the uniform-structure export (single file or the cross-office backup), from which a trial balance and ledger cards can be recomputed. Reconciliation state and bank lines need either the SUMIT-format backup, the open-lines XLSX, or — for bank lines — the new `/banks/*` endpoints.
- The email-delivered channels (cross-office backup, documents ZIP, Hashavshevet export, email-alerts module, automatic document copies) can be turned into an unattended feed by pointing them at a dedicated mailbox that the external system reads. Only the email-alerts module and the automatic document copy are *scheduled/push* without a human click; the backups and exports need a person (or a browser SOP) to start them.
- A trigger scoped with a `View` that contains exactly the needed fields makes the webhook payload self-sufficient; a follow-up API read is needed only for linked-folder fields.

### Gaps
- No official n8n node was found (not exhaustively searched). Make's public integration page could not be fetched (HTTP 403).
- Export file formats of trial balance and P&L (Excel vs PDF only) were not individually verified; the ledger article states PDF/Excel/print.
- Whether scheduled email alerts or trigger deliveries are metered as "automation tasks", and how one task is counted, is not defined in any source read.
- Whether exports can be scheduled server-side (other than the email-alerts module and reminders) — nothing found.

---

## 4. How is API use priced and throttled, and what does SUMIT say about efficient use?

### Takeaway
As re-read on 27 Nov 2026: plans include a monthly number of *actions* and, separately, *API calls / automation tasks* equal to five times the actions; an extra call costs 25% of the plan's extra-action price; both counters reset monthly even on annual plans. SUMIT publishes no efficient-use guide — the only official efficiency aids are documented page sizes (up to 1,000 rows per list call), `listquotas`, the July 2026 quota-alert email, and the free test environment.

### Cited Findings
- "The plan's action quota renews every month, also on an annual subscription. This rule also applies to API calls and automation tasks" (article updated 12 Nov 2026) [LIVE] — [איך עובד המחירון?](https://help.sumit.co.il/he/articles/5507895)
- Billable actions, as listed: creating a document (any type); a successful card charge (two actions if a document is also created); a Masav charge (two if a document is also created); creating a work-time record; creating an attendance report; creating a task; reporting a card chargeback; reporting a card replacement; "API calls / automation tasks, priced separately" [LIVE] — [איך עובד המחירון?](https://help.sumit.co.il/he/articles/5507895)
- "Every plan includes API calls / automation tasks amounting to 5 times the actions included in the plan. Exceeding this costs 25% of the plan's extra-action price." Worked example in the article: "צמיחה" — 400 actions, ₪0.25 extra action → 2,000 calls included; call 2,001 costs ₪0.0625. The call quota is counted monthly, also on annual plans [LIVE] — [איך עובד המחירון?](https://help.sumit.co.il/he/articles/5507895)
- Plans (ex-VAT, monthly billing): פטור ₪0 / 10 actions / no extra actions; התחלה ₪19 / 50 / ₪0.35; צמיחה ₪99 / 400 / ₪0.25; מתקדם ₪299 / 1,500 / ₪0.23; API access from התחלה; triggers (Zapier/Make) from צמיחה; above 6,000 actions — contact sales; annual billing 20% lower [LIVE] — [SUMIT business pricing table](https://app.sumit.co.il/actionsbilling/packagesiframe/)
- Special unit prices: 3DS ₪1 per charge attempt; newsletter mail ₪0.01 (₪0.0025 beyond 5,000 a month); SMS ₪0.10 (₪0.05 beyond 5,000); Masav mandate ₪2; Masav return match ₪2; route planning ₪0.20 per point. Set-up fees: private terminal ₪250; Masav joining ₪600; Masav mandates ₪250; Masav returns ₪250; card replacements ₪250 per provider; chargebacks ₪250 per provider. Storage overage ₪5 per GB per month. Each plan also has technical allocations (storage, outgoing email); when the email allocation is exceeded the system stops sending documents that month [LIVE] — [איך עובד המחירון?](https://help.sumit.co.il/he/articles/5507895)
- Test configuration (article updated 28 Oct 2026): free, no time limit; "up to 100 actions and up to 400 API calls and automations per month"; behaves like the "מתקדם" plan for modules; all documents under business number 999999998; no real terminal, UPAY, Masav, 3DS or tax-authority connection; Books only with demo files and no internal-bookkeeping module; up to 200 emails, to the business owners' addresses only; a regular business cannot be converted to test or back; new test business via `app.sumit.co.il/companies/newtestcompany` [LIVE] — [תצורת בדיקות במערכת SUMIT](https://help.sumit.co.il/he/articles/15291230)
- Overage collection: normally at the next billing date; when accumulated extra-action charges exceed the plan price an immediate "debt discharge" is attempted, and after several failed attempts "the system is blocked for work" [SNAPSHOT] — [הערות מתקדמות על שיטת התמחור](https://help.sumit.co.il/he/articles/6247623)
- Technical throttle: about 100 API calls per minute, temporary block when exceeded [SNAPSHOT] — [מגבלות ניהול המידע במערכת](https://help.sumit.co.il/he/articles/9394082)
- `listquotas` "returns quota and usage statistics reported by the authenticated organization's active applications" (application name, statistic name, usage, optional quota), is unpaged, "remains available when the normal low-API-quota restriction is ignored", and "does not purchase or replenish quota" [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- July 2026: an email alert is sent when the monthly API-call quota is nearly used [LIVE] — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- Spec wording relevant to cost and duplication: `documents/create` "requires… document quota"; "each call creates a document; ExternalReference does not prevent duplicates"; `SendByEmail` on create queues the email; `documents/cancel` creates a cancellation document and "records accounting cancellation without refunding the payment processor"; non-draft SMS "require sufficient quota" and return `EstimatedQuota`; `companies/create` is "billed through the caller's active payment method" with `ApprovePayment` required [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- SUMIT Books plans are priced per plan and per file (Silver from ₪590, Gold from ₪1,990, Diamond from ₪4,990, Premium from ₪19,990; file prices ₪19/29/39, ₪9/19/29, ₪7/17/27); the table states no API-call allowance. "Granting actions to clients" costs ₪10/₪9/₪7 per business and gives the client 100 actions a month [LIVE] — [SUMIT Books pricing table](https://app.sumit.co.il/actionsbilling/bookspackagesiframe/); [SUMIT Books changelog (Dec 2025)](https://help.sumit.co.il/books/he/articles/6413230)
- SUMIT support does not assist with code; a paid "intro to the API" session exists — [תמיכה למפתחים](https://help.sumit.co.il/he/articles/10501363) [SNAPSHOT]; [קטלוג הדרכות](https://help.sumit.co.il/he/articles/9713940) [LIVE]
- Conflict: the repo's rule-book says "every API call = a paid action from the monthly quota" (`docs/SUMIT_KNOWLEDGE_BASE.md`, rule 24) [REPO]; the pricing article (12 Nov 2026) defines API calls as a separate counter at 5× the actions and 25% of the action price [LIVE] — [איך עובד המחירון?](https://help.sumit.co.il/he/articles/5507895)

### Inferences
- Computed (not quoted by SUMIT): included calls ≈ 250 / 2,000 / 7,500 a month on התחלה / צמיחה / מתקדם; extra call ≈ ₪0.0875 / ₪0.0625 / ₪0.0575.
- An API call that issues a document consumes one call *and* one action; a read call consumes a call only. A `readonly`-scoped OAuth token cannot create documents or charges, so it cannot burn actions — but it still burns calls.
- With 1,000-row pages, a month of documents, payments, customers and one bank account's lines for a small business is typically four to six calls. The expensive pattern is per-document `getdetails` / `getpdf`, not listing.
- "Automation tasks" share the API counter, so a chatty trigger (e.g. `CreateOrUpdate` on a busy folder without a view filter) may itself consume quota, and each webhook that provokes a follow-up read doubles the cost.
- The phrase "low-API-quota restriction" in the `listquotas` description suggests SUMIT restricts API access when the quota runs low and exempts `listquotas` from that restriction; the mechanism is not documented elsewhere.

### Gaps
- No official statement on whether `listquotas` itself is counted, whether failed calls are counted, or whether throttled (403) calls are counted.
- The obligo threshold, number of collection attempts and unblocking procedure are unpublished.
- Whether Books-side calls (`createbatch`, `books/databases/*`) draw on the office's business-plan counter, a separate counter, or none.
- The test track's 100 actions / 400 calls does not follow the 5× rule; SUMIT does not explain.

---

## 5. Which tax-authority functions exist inside SUMIT, and which are reachable by API?

### Takeaway
SUMIT Books performs real online transmission ("שידור") and payment of VAT (incl. detailed PCN874), income-tax advances and withholding through the representative's connection, with cross-office bulk transmission, plus 856 file generation, withholding certificates, System 1000 sync, allocation numbers and 1301/6111. All of it is operated from portal screens. In the public REST spec only two things touch this domain: reading each file's tax settings (`getdatabase`) and writing journal batches; an OAuth scope named `booksreporting` exists but no path uses it.

### Cited Findings
- Transmission flow: save report → "מעבר לדיווח חכם" → "שידור מקוון לרשות המסים (API)" → approval step → "שידור דיווח לרשויות" → transmissions screen; on success the authority returns a PDF confirmation stored with the report. Payment date is set by Shaam; payment only by bank direct-debit authorisation, except income-tax advances for licensed dealers by card; VAT can be split into instalments and VAT refunds can be transmitted. Limits: current periods only, up to the deadline; advances via API do not support over/under-payment or partnership files; SUMIT warns that a charge may not actually go through at the bank [SNAPSHOT] — [דיווחים מקוונים לרשויות (API)](https://help.sumit.co.il/books/he/articles/8818603)
- Bulk transmission across files: ניהול המשרד > דיווחים לשידור > automatic VAT / advances transmission; each file then shows a transmission reference [SNAPSHOT] — [שידור דוחות מרוכז ב-API](https://help.sumit.co.il/books/he/articles/9923083). Oct 2026 trackers add one-click save / approve / report for all files of a report type [LIVE] — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- Representative connection: only the representative creates it; one connection serves all staff; no smart card; per file choose "מייצג בשע"מ" [SNAPSHOT] — [חיבור לרשות המיסים לצורך שידור דיווחים ב-API](https://help.sumit.co.il/books/he/articles/10854927). Since May 2026 connections are split by purpose (allocation numbers vs transmissions) with visible status, and since July 2026 the connection's health can be checked [LIVE] — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- Per-report method setting in each file: not managed / manual / file for transmission / API manual or automatic [SNAPSHOT] — [מסך הגדרות תיק](https://help.sumit.co.il/books/he/articles/15261441)
- VAT file for manual bulk upload (non-detailed VAT, direct-debit only): `VATReports_….txt` from "הפקת קובץ שידור למע"מ"; since Aug 2026 one file per representative [SNAPSHOT] — [הפקת קובץ שידור מע"מ מרוכז](https://help.sumit.co.il/books/he/articles/11993011); [LIVE] — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- PCN874: per-file setting for detailed VAT; PCN can be produced also for clients whose books are kept in an external program after loading their movements [SNAPSHOT] — [דיווחים תקופתיים ללקוחות בתוכנה חיצונית](https://help.sumit.co.il/books/he/articles/12637849)
- Allocation numbers (חשבוניות ישראל): issued automatically on documents once the tax-authority connection exists; "documents without allocation numbers" screen; one-click completion (May 2026); income file including allocation numbers can be downloaded; expense-side allocation numbers are validated against Shaam from the VAT report (allocation number + recipient tax ID + reference), which requires the client to grant the representative the "verify allocation number on supplier invoice" permission [SNAPSHOT] — [מבוא לחשבוניות ישראל](https://help.sumit.co.il/he/articles/15187496); [מסך מסמכים ללא מספרי הקצאה](https://help.sumit.co.il/he/articles/15191077); [איך מורידים קובץ הכנסות הכולל מספרי הקצאה](https://help.sumit.co.il/he/articles/15834930); [בדיקת מספרי הקצאה בדיווח מע"מ](https://help.sumit.co.il/books/he/articles/10903757); [מתן הרשאה למייצג לאימות מספרי הקצאה](https://help.sumit.co.il/books/he/articles/12457586)
- Withholding: 102 current report, 856 annual file (named per the tax authority's convention, checkable in the authority's simulator), annual withholding certificates per supplier as PDF (single or bulk) [SNAPSHOT] — [הפקת דיווח ניכויים (102/856)](https://help.sumit.co.il/books/he/articles/6219924); [דוח ניכויים שנתי (856)](https://help.sumit.co.il/books/he/articles/15457417). System 1000: merged screen to view, edit, sync and export supplier withholding data (Jul 2026); large exports split into 1,000-supplier chunks (Sep 2026) [LIVE] — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- Corrections: corrective report = cancel and re-issue from report history; manual status update for a report transmitted outside SUMIT; input-VAT deferral creates two offsetting entries [SNAPSHOT] — [הפקת דוח מתקן](https://help.sumit.co.il/books/he/articles/6299203); [איך לעדכן סטטוס דיווח ששודר ידנית](https://help.sumit.co.il/books/he/articles/12792086); [דחיית תשומות בדיווח מע"מ](https://help.sumit.co.il/books/he/articles/9879789)
- VAT-report inclusion logic: every not-yet-reported relevant transaction enters the report regardless of its date or batch; unticking defers it; "non-reported" removes it permanently [SNAPSHOT] — [מבוא לדיווחי מע"מ](https://help.sumit.co.il/books/he/articles/12913785)
- National-Insurance advances: cross-office sync by loading a file [SNAPSHOT] — [סנכרון מקדמות ביטוח לאומי](https://help.sumit.co.il/books/he/articles/10789388)
- Annual: 1301 (Gold plan and up; software approval for tax year 2025 received June 2026; new version out of beta Sep 2026), form 6111 driven by a 6111 classification on account cards [LIVE] — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230); [SNAPSHOT] — [מבוא לטופס 6111](https://help.sumit.co.il/books/he/articles/15289147)
- API reachability: none of the 88 published paths transmits, saves or reads a periodic report; `books/databases/getdatabase` exposes the file's reporting intervals, advance rate / fixed amount and tax file numbers; `accounting/general/getvatrate` returns the VAT rate by date [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- OAuth scope `booksreporting` is described as "Access to Books batch reporting for social security, VAT, income tax advances, and tax withholding" and `booksreadonly` includes "tax advance calculations" [LIVE] — [OAuth authorization-server metadata](https://app.sumit.co.il/.well-known/oauth-authorization-server); [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)

### Inferences
- "API" in SUMIT's help and videos about reporting means SUMIT's own machine connection to the tax authority, not something a SUMIT customer's code can call. For an external system, transmission remains a portal (or browser-SOP) action — consistent with the repo's stated doctrine of zero autonomy on irreversible filings [REPO] (`CLAUDE.md`, `docs/SUMIT_CAPABILITY_MAP_AND_REBUILD_PLAN.md`).
- The cheapest independent verification of a SUMIT-prepared VAT report is the multi-sheet XLSX detail export plus the authority's PDF confirmation stored on the report — both free and file-based.
- If the `booksreporting` scope becomes callable, "save/approve report" could become automatable; whether transmission itself would be exposed is unknown.

### Gaps
- Form 126 (annual payroll reporting) was not found in SUMIT; SUMIT is not a payroll system [REPO] (`docs/SUMIT_CAPABILITY_MAP_AND_REBUILD_PLAN.md`), and 102 payroll lines come from account types, not from a payroll engine.
- Whether allocation numbers and their status appear as fields in `documents/list` / `getdetails` responses was not verified field-by-field.
- Renewal period of the tax-authority connection ("every 3 months") is from the repo rule-book [REPO] (`docs/SUMIT_KNOWLEDGE_BASE.md`, rule 5); not re-verified live.

---

## 6. Function inventory — what exists, which channel reaches it, what it costs, whether the product already wraps it, and the cheapest check / do / verify

### Takeaway
Roughly 100 distinct functions across 11 domains: the business side (documents, customers, payments, CRM, messaging, admin) is almost fully API-reachable and already wrapped by the product's client; the Books side is reachable by API only for journal-batch write, file listing/settings and — new — bank lines, everything else being portal screens plus free export files. "Wrapped" below means a client method exists per `docs/SUMIT_API_REFERENCE.md`; the capability map notes that many wrapped methods are pass-through with no real workflow behind them.

### Cited Findings

Sources for all tables: live public spec [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json); pricing [LIVE] — [איך עובד המחירון?](https://help.sumit.co.il/he/articles/5507895); help-center digests [SNAPSHOT] `docs/sumit_help_kb/01–12`; product status [REPO] `docs/SUMIT_API_REFERENCE.md` (62 operational client methods + 7 stubs, derived 28 Jun 2026), `docs/SUMIT_CAPABILITY_MAP_AND_REBUILD_PLAN.md` (19 Aug 2026), `docs/SUMIT_REP_SIDE_GAP_REGISTER.md` (20 Aug / 6 Sep 2026), `docs/SUMIT_KNOWLEDGE_BASE.md`. Path groups in the saved snapshot `docs/sumit_swagger_v1_2026-08-19.json` (84 paths): accounting/customers 4, accounting/documents 10, accounting/general 6, accounting/incomeitems 2, books/transactions 1, creditguy/billing 3, creditguy/gateway 4, creditguy/vault 3, crm/data 9, crm/schema 2, crm/views 1, customerservice/tickets 1, deals 2, emailsubscriptions/mailinglists 2, fax 1, billing/generalbilling 2, billing/paymentmethods 3, billing/payments 5, billing/recurring 5, scheduleddocuments 1, sms/mailinglists 2, sms/sms 3, stock 1, triggers 2, website/companies 5, website/permissions 2, website/users 2. Local KB files: 01 books portal + system updates; 02 welcome/basics; 03 income, customers, expenses, suppliers; 04 billing and collection; 05 other modules; 06 developers/general; 07 Books welcome and file set-up; 08 Books intake and bookkeeping; 09 Books periodic reporting; 10 Books reports and bank reconciliation; 11 Books office and client interface; 12 Books tax planning and annual.

**6.1 Documents and invoicing**

| Function | In SUMIT | Channel(s) | Cost | Wrapped | Cheapest check / do / verify |
|---|---|---|---|---|---|
| Issue income document (23 types) | Yes | API `accounting/documents/create`; Zapier/Make action; portal; Excel bulk import | C + A | Yes (`create_document`; bot with approval) | Do: one create call with `SendByEmail` set (no separate send call). Verify: IDs and links in the create response — no `getdetails`. Guard duplicates locally (`ExternalReference` is not an idempotency key). |
| Save as draft / finalize | Yes | create with draft flag; `documents/movetobooks` | C (drafts are not billed as actions per repo rule 26); finalize C (+A presumably) | Yes | Check drafts with `documents/list` + `IncludeDrafts`. |
| List documents | Yes | API `documents/list` (10–1,000 per page; type, number, date filters; drafts excluded by default); CSV/Excel export; uniform-structure export; automatic email copy | C / F | Yes | Check: one list call per period per ≤1,000 documents; or zero-API via automatic document copies to a mailbox. |
| Document lines / details | Yes | API `documents/getdetails` | C per document | Yes | Fetch once, cache permanently (final documents are immutable). Prefer view-based CSV "by document lines" for bulk. |
| Document PDF | Yes | API `documents/getpdf`; links in create/list responses; "הורדת מסמכים לתקופה" ZIP by email (3 a month, 10,000 docs) | C / F | Yes | Bulk: period ZIP. Single: stored link from the create response. |
| Send document by email | Yes | `documents/send`; `SendByEmail` on create; portal bulk send (one mail per document) | C | Yes | Do at creation. Verify: outgoing-mail status screen (portal). |
| Cancel / credit | Yes | `documents/cancel` (creates cancellation document); create with `OriginalDocumentID`; four portal credit methods | C + A | Yes | Verify: credit document ID in response; "פרטי זיכוי/ביטול" report (portal) for unlinked credits. |
| Next document number get / set | Yes | `accounting/general/get|setnextdocumentnumber` | C | Yes | Rarely needed; continuity check is better done on list output. |
| Allocation number (חשבוניות ישראל) | Yes | Automatic at issue when the tax-authority connection is active; portal screens for missing numbers, manual entry, one-click completion; income file with allocation numbers | F (set-up in portal) | Partial (threshold logic; no issuing / missing-numbers screen) | Check: "documents without allocation numbers" screen or the income file export. Verify connection status in "חיבור לרשות המסים". |
| Future / scheduled documents (retainers) | Yes | `scheduleddocuments/documents/createfromdocument` (clone existing); portal module | C; each issued document A | Yes (`create_document_from_existing`); queue management not built (gap C2) | Check queue via folder CSV / email-alerts view. |
| Income items (products) | Yes | `incomeitems/create|list` | C | Yes | List once, cache. |
| Bulk issue/import from Excel; import in uniform structure | Yes | Portal | A per created document | No | Use for migrations only (Excel import does not allocate numbers). |
| Automatic copy of each income document to an email | Yes | Portal setting | F | No | Push feed of income documents with zero calls. |
| Custom document reports / views ("הדוחות שלי") | Yes | Portal views; CSV; email-alerts module | F | No | Build the view once; receive it by scheduled mail. |

**6.2 Customers / CRM**

| Function | In SUMIT | Channel(s) | Cost | Wrapped | Cheapest check / do / verify |
|---|---|---|---|---|---|
| Create / update customer (find-or-create by `SearchMode`) | Yes | `accounting/customers/create|update` | C | Yes | Do inline through `documents/create` customer lookup when issuing. |
| **List customers** (name partial; email, phone, company number exact; 10–1,000 per page) | Yes (new in live spec) | `accounting/customers/list` | C | **No** | One call replaces per-customer lookups. |
| **Get customer** by ID with custom fields | Yes (new) | `accounting/customers/get` | C | **No** | Use only after list. |
| Customer remark; details-page URL | Yes | `customers/createremark`, `getdetailsurl` | C | Yes | — |
| Customer debt (one) / debt report (all, unpaged) | Yes | `documents/getdebt`, `documents/getdebtreport` | C | Yes | One `getdebtreport` per cycle instead of N `getdebt`. Books side: debt-aging report with Excel export (F). |
| CRM entities: create / update / archive / delete / list / get / usage count / print HTML; folders; views | Yes | `crm/data/*`, `crm/schema/*`, `crm/views/listviews` | C | Yes (pass-through, "no real use") | `listentities` with a saved view is the generic bulk reader for any folder. |
| Deals: add deal, deal remark | Yes | `deals/adddeal`, `deals/createremark` | C | No | — |
| Customer status stages, notes and contact history (Feb 2026) | Yes | Portal | F | No | — |
| CSV export of any folder | Yes | Portal | F | No | Monthly full export as an offline mirror. |

**6.3 Payments and billing (cards, standing orders, Masav)**

| Function | In SUMIT | Channel(s) | Cost | Wrapped | Cheapest check / do / verify |
|---|---|---|---|---|---|
| Charge customer (with documents); multi-vendor charge | Yes | `billing/payments/charge`, `multivendorcharge` | C + A (charge) + A (document) | Yes | Verify from the charge response; never poll. |
| Get payment / list payments (date range required; valid / invalid filter; 1,000 per page) | Yes | `billing/payments/get|list` | C | Yes | One list call per period; or webhook from the ready-made "נתונים לטריגר" view of successful charges. |
| Hosted payment redirect (with documents / without) | Yes | `billing/payments/beginredirect`, `creditguy/gateway/beginredirect` | C | Yes | — |
| Card tokenization | Yes | `creditguy/vault/tokenize*` | C | Yes | — |
| Raw gateway transaction / get transaction; billing batch load / process / status | Yes | `creditguy/gateway/*`, `creditguy/billing/*` | C (+A on success) | Yes (`load` is a stub by design) | — |
| Gateway reference numbers | Removed from live spec | — | — | Client method exists; path gone | Remove or re-verify. |
| Customer payment methods get / set / remove | Yes | `billing/paymentmethods/*` | C | Yes | — |
| Standing orders: list per customer, cancel, update, settings; create-with-charge | Yes | `billing/recurring/*`; portal (bulk price updates, catch-up behaviour) | C | Yes (no create-mandate endpoint; `charge_recurring` stub) | No org-wide list path: use the standing-orders folder view by scheduled email / CSV, or `listentities` on that folder. Catch-up double-charge risk is not modelled (capability map). |
| Upay: open terminal, set credentials | Yes | `billing/generalbilling/*` | C | Partly (stub / set-up) | — |
| Masav charging, mandates, returns, supplier-payment files, external-transmission file | Yes | Portal modules (set-up fees; ₪2 per mandate / return match) | S / A per charge | Supplier-credit side built; charge / mandates / returns planned | Check: supplier-payments report (Feb 2026) and file card statuses in the portal. |
| Bank-account validity check | Yes | `accounting/general/verifybankaccount` | C | Yes (connected 20 Aug 2026) | Run once per new account, cache. |
| Chargebacks, voucher requests, card replacements | Yes | Portal modules; each report is an action | A | No (gap C1); no API path or trigger type | Status only from `payments/list` fields (heuristic) or portal. |
| Payment pages, open-amount pages, Bit / Apple Pay / Google Pay, 3DS | Yes | Portal modules | A per charge; 3DS ₪1 per attempt | No | — |
| Debt management / automatic retries | Yes | Portal automation | — | Reminder engine is the product's own | — |

**6.4 Expenses and filing queue**

| Function | In SUMIT | Channel(s) | Cost | Wrapped | Cheapest check / do / verify |
|---|---|---|---|---|---|
| Send expense file | Yes | Email forward (authorised senders), WhatsApp bot, mobile, portal upload (200 files a day); API `documents/addexpense` (file, supplier with company number, `IsDraft`) | F / C | Yes (`add_expense`, draft-first) | Do: email/WhatsApp intake costs nothing; use the API only when the system holds the file. |
| OCR / AI recognition | Yes | Automatic on upload (first 3 pages, ≤15 MB); Books AI parsing from Silver plan (per-document cost when enabled) | F / per-document | Product has its own OCR pipeline | Avoid double recognition: pick one engine per file. |
| Filing screen (shows up to 200 files), file to batch, change target batch, split / merge files, attach to existing transaction | Yes | Portal only (scope `booksfileexpenses` declared, no path published) | F | Browser SOP (skill `sumit-file-expenses`) | Verify: "all files" screen and file-audit screen. |
| Automatic filing at ≥99% recognition; table-mode filing and audit (Nov 2026) | Yes | Portal setting | F | No | Check: journal-entry source flag in "איתור תנועות". |
| Finalize a draft document into the books | Yes | `documents/movetobooks` | C | Yes | — |
| Client correspondence on an expense (May 2026); open correspondences screen | Yes | Portal + client side + email | F | No (gap A8) | — |
| "Finished sending materials for the period" signal; reminders | Yes | Client-side button; office column "last materials received"; scheduled reminders | F | No (gap B5) | — |
| Download materials for the accountant | Yes | Portal (250 files per download, 500 a month); monthly reminder mail | F | No | — |
| Duplicate check between batches (Excel export since Sep 2026) | Yes | Portal | F | Browser SOP (skill `find-duplicate-transactions`) | Export the list to Excel for independent matching. |
| Suppliers (cards created through expenses; withholding settings) | Yes | Portal; supplier object inside `addexpense` | F / C | Partly | — |

**6.5 Books (journal, index, trial balance, P&L, ledgers)**

| Function | In SUMIT | Channel(s) | Cost | Wrapped | Cheapest check / do / verify |
|---|---|---|---|---|---|
| **List files (databases) / get file settings** | Yes (new in live spec) | `books/databases/listdatabases` (≤100 per page), `getdatabase` | C | **No** | One list + one get per file per month gives DatabaseID, entry system, linked companies and reporting calendar. |
| Create journal batch | Yes | `books/transactions/createbatch` (scope `full`; atomic; returns `BatchURL`; every call = new batch) | C | Yes (write only) | Do: one batch per period per source. Verify: open `BatchURL` (portal) or next uniform-structure export; no read-back path. |
| Bulk update of journal transactions in a batch (Aug 2026) | Yes | Portal | F | No | Fix imported batches in one edit instead of re-posting. |
| Read journal / batches | Yes | Portal; uniform-structure / Hashavshevet export; SUMIT backup; report generator (scope `booksreadonly` declared, no path) | F | No API; product recomputes | Uniform-structure export (single or cross-office). |
| Close batch (irreversible) | Yes | Portal only | F | Browser SOP (skill `close-batch`) with owner approval | Verify: batch status + real-time balance indicator. |
| Account index, account types, sort codes, transaction types | Yes | Portal; Excel import/export; included in uniform-structure / Hashavshevet export; dynamic templates | F | No | — |
| Trial balance (5 types), P&L (period columns, any currency), ledger, bulk ledgers | Yes | Portal screens with print / export; client-portal exposure | F | Browser SOP (skill `month-end-review`); own engine | Recompute from uniform-structure export; compare with the portal figure once per period. |
| Debt aging (Jun 2026; Excel Sep 2026) | Yes | Portal | F | No | — |
| Continuity reports (references, movements); month-over-month change report | Yes | Portal | F | No (gap A9) | Free anomaly checks before any own analysis. |
| Storno / reversal, return to filing | Yes | Portal | F | No (gap A1) | — |
| Assets and depreciation; FX revaluation; cuts (חתכים); report generator (Diamond) | Yes | Portal | F | No (gaps A5, A6) | — |
| Year-end closing, retained earnings, 6111 classification | Yes | Portal | F | No | — |
| Import transactions (Excel / uniform structure / Hashavshevet); income import from the business (automatic since Feb 2026) | Yes | Portal | F | Hashavshevet + uniform structure only (gap B4) | — |
| Export to Hashavshevet (movein) | Yes | Portal | F | Browser SOP (skill `export-to-hashavshevet`) | — |
| File backup (SUMIT format), backup history, cross-office uniform backup | Yes | Portal → email | F | No (cross-office backup listed as "registered, not planned") | Monthly cross-office backup = full offline journal mirror. |
| File lifecycle: templates, compare, merge, freeze / unfreeze, reset, delete, transfer between offices | Yes | Portal | F (pricing effects) | No (gap B1) | — |

**6.6 Bank and reconciliation**

| Function | In SUMIT | Channel(s) | Cost | Wrapped | Cheapest check / do / verify |
|---|---|---|---|---|---|
| **List bank and card accounts** (incl. last sync date, removed-from-bank flag) | Yes (new in live spec) | `banks/accounts/listaccounts` (scope `banks`) | C | **No** | One call per month, or before each transaction pull. |
| **List bank / card transactions** (date filters, ≤1,000 per page, pending flag, instalment fields, balance) | Yes (new) | `banks/transactions/listtransactions` | C | **No** | Weekly or monthly pull per account, by date window; never per-transaction. |
| Connect bank / card (open banking consent, 2FA) | Yes | Portal only | F | No | Check sync health on "חשבונות לסנכרון" tabs (connecting / faults / inactive / manual-only / healthy). |
| Scheduled sync (weekly, Sunday morning, per snapshot); manual "sync all" | Yes | Portal | F | No | Pull after the scheduled sync, not before. |
| Export bank lines (Excel / `bankin.dat`); open-lines XLSX | Yes | Portal | F | No | Zero-call alternative to the API. |
| Mark line handled; issue document from a line; client completes missing documents | Yes | Portal (business and client side) | F / A | No | — |
| Quick reconciliation (tiered matcher), AI counter-entries, automation rules, automatic daily run | Yes | Portal (scope `booksmatching` declared, no path) | F | No (partial own matching; no partial / differences / history) | Verify via reconciliation history and the automatic-reconciliation audit list. |
| Reconciliation audit (book vs bank balance gap), history | Yes | Portal | F | No | Independent check for own bank-vs-books engine. |

**6.7 VAT and tax reporting**

| Function | In SUMIT | Channel(s) | Cost | Wrapped | Cheapest check / do / verify |
|---|---|---|---|---|---|
| VAT rate by date; FX rate | Yes | `accounting/general/getvatrate`, `getexchangerate` | C | Yes | Cache indefinitely per date. |
| File tax settings (intervals, advance %, file numbers) | Yes (new) | `books/databases/getdatabase`; file-settings screen | C / F | No | Drives the filing calendar without manual entry. |
| Prepare / save periodic VAT report; detail export | Yes | Portal; XLSX / PDF detail | F | Own engine (`prepare_vat_filing`) prepares and verifies | Verify own figures against the XLSX detail export. |
| PCN874 (detailed VAT) | Yes | Portal | F | No | — |
| Online transmission and payment (VAT, advances, withholding), bulk across files, PDF confirmation | Yes | Portal only | F | No — by doctrine stays manual | Verify: stored PDF confirmation + transmission reference per file. |
| VAT transmission file for manual upload | Yes | Portal | F | No | — |
| Corrective report, cancel report, manual status update, input-VAT deferral, exclude transactions | Yes | Portal | F | No (gaps A2, A7) | — |
| Allocation-number validation of supplier invoices | Yes | Portal (inside VAT report) | F | No | — |
| Income-tax advances report; cross-office advances sync; card-payment pilot | Yes | Portal | F | Partial (no fixed amount) | — |
| Withholding 102; 856 file; withholding certificates; System 1000 sync / export | Yes | Portal | F | Partial (no 856 file / certificates) | — |
| National-Insurance advances sync | Yes | Portal (file load) | F | No | — |
| Tax-authority connections (allocation vs transmission), health check | Yes | Portal | F | No | Add a periodic reminder; check status after each renewal. |
| Cross-office reporting trackers; "מעקב ביצוע 2.0"; Excel export | Yes | Portal | F | No (gap A3) | Export the tracker to Excel as the office-wide filing checklist. |
| Tax planning (personal, company, cross-office); annual 1301; 6111; adjustments | Yes | Portal (plan-gated) | F | Own approximations (gap A4) | — |
| Form 126 | Not found | — | — | — | External payroll system. |

**6.8 Payroll-adjacent**

| Function | In SUMIT | Channel(s) | Cost | Wrapped | Cheapest check / do / verify |
|---|---|---|---|---|---|
| Payroll calculation, payslips | No | — | — | External | — |
| Payroll journal posting | Yes | `createbatch` (the route a payroll vendor uses since Jun 2026) | C | Yes (same method) | One batch per payroll month. |
| 102 payroll withholding lines (from account types) | Yes | Portal | F | No | — |
| "Payroll execution" tracking category | Yes | Portal ("מעקב ביצוע") | F | No | — |
| Attendance clock, work-time records | Yes | Portal modules; each record is an action | A | No (not planned) | — |

**6.9 Representative / office tools**

| Function | In SUMIT | Channel(s) | Cost | Wrapped | Cheapest check / do / verify |
|---|---|---|---|---|---|
| All-files screen; file-list export (Excel with status, PDF) | Yes | Portal; `listdatabases` | F / C | No | — |
| All-files settings in table-edit mode; bulk account-card data update; dynamic templates | Yes | Portal | F | No | — |
| Efficiency reports (journal, bank lines, reconciliation, reporting-by-API), team progress, connected-clients status, cross-section by account type, revenue comparison, office-wide change report | Yes | Portal | F | No (gap B2) | — |
| Create a business automatically | Yes | `website/companies/create` (billed; `ApprovePayment`) | C + plan charge | Yes | Owner approval only. |
| Users, permissions, login-by-redirect | Yes | `website/users/*`, `website/permissions/*` | C | Yes | — |
| Client side: connect business, expose reports, WhatsApp templates, grant actions (₪10/9/7) | Yes | Portal | F / fee | No | — |
| Support tickets | Portal / chat | Ticket-create path removed from live spec | — | Client method exists; path gone | — |
| "SUMIT MCP" for AI tools (announced 25 Nov 2026) | Announced | Unknown (OAuth scopes published) | Unknown | No | See Gaps. |

**6.10 Communications**

| Function | In SUMIT | Channel(s) | Cost | Wrapped | Cheapest check / do / verify |
|---|---|---|---|---|---|
| SMS: send one, send many (with `Schedule`), list senders, draft mode | Yes | `sms/sms/*` | C + S (₪0.10 per SMS; 67-character segments) | Yes | Use `sendmultiple` for more than one recipient; `SaveDraft` for dry runs; response returns `EstimatedQuota`. |
| SMS / email mailing lists: list, add | Yes | `sms/mailinglists/*`, `emailsubscriptions/mailinglists/*` | C | Yes | — |
| Newsletter (campaigns, templates, statistics) | Yes | Portal module | S (₪0.01 per mail) | No (gap C3) | — |
| Internal trigger actions (email / SMS / status update on event) | Yes | Portal trigger module | T (+S) | No | — |
| Scheduled email alerts with data | Yes | Portal module | F | No | — |
| Fax | Yes | `fax/fax/send` | C + pages | Yes | — |
| WhatsApp: inbound expense bot; outbound client templates (Books) | Yes | Portal | F | No | — |

**6.11 Admin / quota / integration plumbing**

| Function | In SUMIT | Channel(s) | Cost | Wrapped | Cheapest check / do / verify |
|---|---|---|---|---|---|
| Company details (identity / environment check) | Yes | `website/companies/getdetails` | C | Yes (fail-closed identity guard, 20 h cache) | Lengthen the cache; identity does not change daily. |
| Quota and usage | Yes | `website/companies/listquotas`; quota-alert email (Jul 2026); account billing screens | C / F | Yes (per the 19 Aug capability map the measured quota was not being enforced) | Route SUMIT's alert email to the ops mailbox; call `listquotas` before paid batches only. |
| Update accounting / billing settings; install applications; update organisation | Yes | `accounting/general/updatesettings`, `billing/recurring/updatesettings`, `website/companies/installapplications|update` | C (install may be billed) | Yes | Portal is free for one-off set-up. |
| API keys (public + private, per organisation) | Yes | Portal `developers/keys` | F | n/a | — |
| OAuth 2.0 apps with scopes | Yes (new) | `app.sumit.co.il/oauth/*` | — | No | Least-privilege tokens (`readonly`, `banks`). |
| Triggers subscribe / unsubscribe | Yes | `triggers/triggers/*`; portal; Zapier/Make | C once; deliveries T | Yes ("used minimally; one webhook causes a full sync round") | Subscribe with a `View`; consume the payload instead of re-reading. |
| Test environment | Yes | Self-service new test business | F (100 actions / 400 calls) | Yes (test mode default, fail-closed) | — |
| Action history in the account | Yes | Portal | F | No | Independent audit of what was billed. |

### Inferences
- The inventory splits cleanly into three reach classes: (a) API-complete and already wrapped (documents, customers, payments, messaging, admin); (b) API-new and not yet wrapped (bank lines, customer list, Books file list/settings, OAuth); (c) portal-only with free file exits (all Books reports, reconciliation, filing, tax reporting).
- For class (c) the "verify" step is nearly always cheaper through a file than through any API: uniform-structure export for journal integrity, XLSX report detail for filings, PDF confirmation for transmissions.

### Gaps
- "Wrapped" status is from repo docs dated 28 Jun – 7 Sep 2026 and was not checked against current code (branch described as stale; code not run).
- Cost class for `movetobooks`, for failed calls and for trigger deliveries is inferred, not documented.
- Plan gates for each portal function were not re-verified live.

---

## 7. Conclusions: what should the product use that it does not, how to never burn quota, and what stayed unverified

### Takeaway
The biggest unused levers are the three new read endpoints (bank lines, customers, Books files) and SUMIT's free push/file channels (automatic document copies, scheduled email alerts, cross-office uniform-structure backup, report-detail exports). A disciplined month needs on the order of 40–80 counted calls per organisation; everything ledger-level should arrive by file.

### Cited Findings
- New, unwrapped endpoints and OAuth scopes exist in the public spec as of 27 Nov 2026 [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- Product status per repo docs: 62 operational client methods; Books is write-only through `createbatch`; webhooks "used minimally" and each webhook triggers a full sync; quota measurement "not enforced" as of 19 Aug 2026; test-mode budget 360 calls + 90 paid actions per month with daily ≤20 and per-minute ≤10 caps [REPO] — `docs/SUMIT_API_REFERENCE.md`, `docs/SUMIT_CAPABILITY_MAP_AND_REBUILD_PLAN.md`
- Registered representative-side gaps A1–A9, B1–B6, C1–C5 and the "not planned" list (incl. cross-office uniform backup, Make/Zapier) [REPO] — `docs/SUMIT_REP_SIDE_GAP_REGISTER.md`
- Free channel limits used in the playbook: documents ZIP 3 a month / 10,000 documents; materials download 250 per action / 500 a month; monthly report mail 10 a month; SUMIT-format backup link 7 days; cross-office backup 15–30 minutes [SNAPSHOT] — [מגבלות ניהול המידע במערכת](https://help.sumit.co.il/he/articles/9394082); [גיבוי מסמכים באמצעות המייל](https://help.sumit.co.il/he/articles/5830492); [גיבוי ושחזור תיקים](https://help.sumit.co.il/books/he/articles/6259341); [גיבוי רוחבי במבנה אחיד](https://help.sumit.co.il/books/he/articles/14838817)
- Included quotas: test track 100 actions / 400 calls; "התחלה" 50 actions (5× → 250 calls); "צמיחה" 400 actions / 2,000 calls [LIVE] — [תצורת בדיקות](https://help.sumit.co.il/he/articles/15291230); [איך עובד המחירון?](https://help.sumit.co.il/he/articles/5507895)

### Inferences

**(1) SUMIT functions the product should use but, per the docs, does not**
1. `banks/accounts/listaccounts` + `banks/transactions/listtransactions` — SUMIT-held bank and card lines (with instalment detail and pending flag) at up to 1,000 rows per call; a second, independent bank feed beside Open Finance.
2. `books/databases/listdatabases` + `getdatabase` — authoritative file list, `DatabaseID` for `createbatch`, and each file's VAT / advances / withholding / National-Insurance calendar and advance rate.
3. `accounting/customers/list` — bulk customer mirror instead of per-customer lookups.
4. OAuth tokens with `readonly` / `banks` scopes — read paths that structurally cannot issue documents or charges.
5. Automatic email copy of every income document — zero-call push feed of sales documents.
6. "התראות בדוא"ל" module — scheduled mail of any view as Excel/PDF/attachments (standing orders needing attention, open debts, new expense files).
7. Triggers scoped by `View` and consumed as data (plus the ready-made "נתונים לטריגר" view for successful charges) — replace the webhook-then-full-sync pattern.
8. Cross-office uniform-structure backup — monthly offline mirror of every file's journal and accounts; also the independent backup the repo's own rule 32 calls critical.
9. SUMIT-format backup and backup history — the only bulk carrier of reconciliation history and attached files.
10. Periodic-report detail export (multi-sheet XLSX) and stored PDF confirmations — independent legs for the product's triple-verification rule.
11. Cross-office reporting trackers / "מעקב ביצוע 2.0" with Excel export — office-wide filing status without building a parallel tracker (gap A3).
12. Free control reports — continuity (references, movements), month-over-month change, cross-section by account type (exempt-dealer ceiling, PCN thresholds), reconciliation audit (gaps A9, B2).
13. Reconciliation automation rules, automatic daily reconciliations and automatic filing, with their audit screens and the journal-entry source flag — let SUMIT do the posting and have the product audit it.
14. Tax-authority connection health check and the split allocation / transmission connection status; "documents without allocation numbers" screen and income file with allocation numbers.
15. Quota-alert email + `listquotas` before paid batches — vendor-measured quota instead of an invented ceiling; and housekeeping of the two client methods whose paths left the spec.
(Watch item, not yet usable: "SUMIT MCP" and the Books OAuth scopes `booksreadonly` / `booksfileexpenses` / `booksmatching` / `booksreporting`.)

**(2) "Never burn quota" playbook**

Obtain by file / push, not by API:
- Journal, account index, trial balance, ledger cards → uniform-structure export (per file or cross-office), recomputed locally; portal figure spot-checked once per period.
- Reconciliation state and attached files → SUMIT-format backup; open items → open-lines XLSX.
- Filed-report contents → XLSX detail export; proof of filing → stored PDF confirmation.
- Income documents → automatic email copies (continuous) and period ZIP (monthly archive); Hashavshevet / uniform-structure income export for the journal view.
- Expense intake → email / WhatsApp / upload channels (free) rather than `addexpense`, unless the product is the system of origin.
- Standing orders needing attention, debts, queues → scheduled email-alerts views or CSV export.
- Event notification → view-scoped trigger webhooks; treat the payload as the data.
- Quota status → SUMIT's alert email first.

Rules for the calls that remain:
- List, never loop: one list call per entity per period at maximum page size; `getdebtreport` instead of per-customer `getdebt`.
- Detail and PDF once per document, then cache forever; never re-read final documents.
- Create with `SendByEmail` in the same call; take IDs and links from the response; no confirmation reads.
- Local idempotency ledger for every create / charge / batch (SUMIT states `ExternalReference` does not prevent duplicates and each `createbatch` call creates a new batch).
- Cache `getvatrate`, `getexchangerate`, income items, folders and views; lengthen the identity-check cache.
- Keep below ~100 calls a minute; back off on 403; stop on the first quota-restriction signal.
- All experiments on a test business (documents under 999999998), which costs nothing.

Suggested monthly call budget per organisation (illustrative split; scale to the plan's included calls — 360 used here to match the repo's test-mode budget, and ×5 for a "צמיחה" plan):

| Bucket | Share | ≈ calls of 360 | Contents |
|---|---|---|---|
| Guard | 5% | 18 | identity check (cached), `listquotas` before paid batches |
| Scheduled list reads | 20% | 72 | weekly `documents/list`, `payments/list`, `getdebtreport`; monthly `customers/list`, `listdatabases` / `getdatabase` |
| Bank lines | 15% | 54 | `listaccounts` monthly; `listtransactions` weekly per account by date window |
| On-demand detail | 15% | 54 | `getdetails` / `getpdf` for documents a user or bot actually opens |
| Writes | 25% | 90 | document creation, charges, `createbatch`, `addexpense`, SMS (each also limited by the action / unit budget) |
| Webhook follow-ups | 5% | 18 | reads strictly needed for linked-folder fields |
| Reserve | 15% | 54 | incident recovery, month-end, never auto-spent |

Paid-action budget (90 in the repo's test-mode budget) should be allocated only to document issuing and charges approved by the owner; drafts and reads consume none.

**(3) Could not be verified**
- Content of live webinar sessions (registration-gated) and of five long recordings not transcribed; transcripts used are auto-captions.
- "SUMIT MCP": existence is from one video's auto-captions (25 Nov 2026); no documentation, tool list, pricing or metering found.
- Whether the Books OAuth scopes map to callable operations today, and whether `/banks/*` and `/books/databases/*` are enabled on every plan or on test businesses.
- How "automation tasks" are counted (per trigger firing, per webhook attempt, per scheduled mail) and whether failed or throttled calls count.
- Whether `/banks/*` on an accounting-office account covers client files' bank lines.
- Field-level content of `documents/list` rows (allocation number, payment status) — not checked against the schema.
- Make's connector module list (page blocked); existence of any n8n node.
- Plan gates and limits taken from the Jul–Aug 2026 help-center snapshot (marked [SNAPSHOT]) were not individually re-fetched; live re-checks were done for the pricing article, both pricing tables, the test-configuration article, the two webinar articles, the changelog, the execution-tracking and reconciliation-automation articles, the public OpenAPI file and the OAuth metadata.
- Current product code: "wrapped" status relies on repo docs up to 7 Sep 2026.
