# FinBot and SUMIT (incl. SUMIT Books): analysis, dashboard, reporting, AI and bank-connectivity features as of late 2026

Research date: 26 Nov 2026. No logins, no forms, no SUMIT/Open Finance API calls.

Evidence labels used below:
- **[DOC]** = official help-center / API documentation (how-to articles, changelog, swagger). Treated as verified documentation of a feature's existence, not of its quality.
- **[CLAIM]** = vendor marketing page or vendor blog. Unverified.
- **[SNAPSHOT]** = the SUMIT help-center text was read from the repo's own digest of help.sumit.co.il (`docs/sumit_help_kb/`, collected 13–28 Jul 2026) and the saved public swagger (`docs/sumit_swagger_v1_2026-08-19.json`); the URL cited is the original public article. The SUMIT Books changelog and the two pricing iframes were re-fetched live on 26 Nov 2026.

---

## 1. FinBot (fin-bot.co.il / פינבוט): what does it give users for analysis and insight?

### Takeaway
FinBot is an accountant-office platform (single- and double-entry books, AI document capture, tax-authority transmission, branded client app) whose published "insight" layer is thin: a saved-configuration P&L, Excel export from every ledger/report, a bank-reconciliation dashboard, and an office home screen built around document-status counts, client-mix charts, a calendar and an exceptions-alert widget. No public developer API, no public price list, no documented cash-flow/KPI/BI screens and no AI chat assistant were found; open-banking connection is documented in the help center but contradicted by an older FAQ on the marketing site.

### Cited Findings

**Positioning and core modules**
- [CLAIM] Home page lists six "solutions": "AI לדיוק מרבי" (OCR + classification with human review, 97% accuracy claim), "הנהלת חשבונות חד צידית", "דוחות ודיווחים" (charts, alerts, custom reports, real-time view), "דיווח מדויק בלחיצת כפתור" (VAT/advances transmission, direct tax-authority connection), "שירות אנושי מקצועי", and "הנהלת החשבונות הכפולה של הדור הבא" (labelled "חדש") — [FinBot home](https://www.fin-bot.co.il/)
- [CLAIM] Target user is the representing office (רו"ח, יועצי מס, מנהלי חשבונות); a white-label client app ("אפליקציה ממותגת למשרד המייצג") on Apple/Android lets clients photograph documents, issue billing documents, pay by card (grow, ישראכרט), and view their data — [FinBot home](https://www.fin-bot.co.il/); [FinBot blog, 30 Apr 2026](https://www.fin-bot.co.il/%d7%aa%d7%95%d7%9b%d7%a0%d7%94-%d7%9c%d7%a8%d7%95%d7%90%d7%99-%d7%97%d7%a9%d7%91%d7%95%d7%9f/)
- Third-party aggregator profile: founded 2017, Tel Aviv, ~44 staff, $4M raised (aggregator data, possibly stale; secondary) — [StartupHub](https://www.startuphub.ai/startups/finbot)

**Financial reports**
- [CLAIM] Double-entry product page documents only: P&L ("דוח רווח והפסד") with view-type switch and month/quarter/custom-period filter, saveable configurations ("דוחות רווח והפסד בהתאמה אישית"), an "ייצוא לאקסל" button on all ledgers and reports, and a checkbox to include temporary (non-final) entries in reports (on by default) — [FinBot "הכפולה"](https://www.fin-bot.co.il/%d7%94%d7%9b%d7%a4%d7%95%d7%9c%d7%94/)
- The same page does not mention balance sheet, trial balance (מאזן בוחן), cash-flow, comparative reports, debt aging, task management or missing-documents tracking — [FinBot "הכפולה"](https://www.fin-bot.co.il/%d7%94%d7%9b%d7%a4%d7%95%d7%9c%d7%94/)
- [CLAIM] FinBot's own April 2026 buying-guide lists P&L / cash flow / trial balance only as things to ask for in a demo, without stating FinBot produces them — [FinBot blog, 30 Apr 2026](https://www.fin-bot.co.il/%d7%aa%d7%95%d7%9b%d7%a0%d7%aa-%d7%94%d7%a0%d7%94%d7%9c%d7%aa-%d7%97%d7%a9%d7%91%d7%95%d7%a0%d7%95%d7%aa-%d7%9e%d7%95%d7%9e%d7%9c%d7%a6%d7%aa/)
- [DOC] Help-center section "דיווחים ודוחות" for accountants has four sub-areas: "דוחות מס", "דיווחים שוטפים", "שנתי", "מערכת ניהול דיווחים" (titles only were readable) — [FinBot help center, accountants](https://finbot.helpjuice.com/he_IL/Accountants_Finbot_Edge)

**Dashboards and office-management screens**
- [DOC] Office home screen ("מסך דף הבית"): quick actions (create business / new file / add task); four document-status counters (approved, pending, under clarification, processing) that drill into filtered lists; client-distribution charts by business type (מורשה / פטור / חברה / עמותה); a calendar of reminders and deadlines (e.g. VAT due date); an "exceptional alerts" widget across all of the user's clients (example given: PCN reporting obligation for businesses above ₪500K turnover) with a drawer and deep link to the business; auto-refresh every few minutes plus a manual refresh. No income/expense/profit/VAT/bank KPIs are described — [FinBot help: מסך דף הבית](https://finbot.helpjuice.com/he_IL/r-dsh-scr/r-dsh-scr-01)
- [CLAIM] Double-entry workspace: "שולחן עבודה דינמי" (reconciliation, card creation, transfers on one screen), tabbed navigation, custom indexes by client type, and a bank-reconciliation dashboard showing what is pending on both sides (unmatched bank lines vs. unmatched journal entries) — [FinBot "הכפולה"](https://www.fin-bot.co.il/%d7%94%d7%9b%d7%a4%d7%95%d7%9c%d7%94/)
- [CLAIM] "דשבורד מצב משרד" (closed / pending / attention-needed files), staff-to-client assignment, action log and view/edit permission split appear in FinBot's April 2026 article as selection criteria rather than as explicit product statements — [FinBot blog, 30 Apr 2026](https://www.fin-bot.co.il/%d7%aa%d7%95%d7%9b%d7%a0%d7%94-%d7%9c%d7%a8%d7%95%d7%90%d7%99-%d7%97%d7%a9%d7%91%d7%95%d7%a0%d7%95%d7%aa/)
- [DOC] "מערכת ניהול דיווחים" (reporting management system) exists with articles on sending messages to clients about ongoing reports and on income-tax/National-Insurance withholding handling — [FinBot help: מערכת ניהול דיווחים](https://finbot.helpjuice.com/he_IL/management-system)
- [CLAIM] Two employees can work on the same client file concurrently; employee permissions and client-to-employee assignment — [FinBot "הכפולה"](https://www.fin-bot.co.il/%d7%94%d7%9b%d7%a4%d7%95%d7%9c%d7%94/)

**AI ("AI חשבונאי")**
- [CLAIM] Scope: OCR + classification with built-in human control, "סריקת חשבוניות משולבת AI" (client photographs → journal entry, accountant sees document beside entry), "אוטומציית פקודות יומן", "זיהוי שגיאות, כפילויות וחריגות בזמן אמת", automatic "בדיקות חתך" and alerts on clients who did not file VAT or submit documents. 97% accuracy is asserted with no method or sample disclosed — [FinBot "AI חשבונאי"](https://www.fin-bot.co.il/ai-%d7%97%d7%a9%d7%91%d7%95%d7%a0%d7%90%d7%99/)
- [CLAIM] Stated limitations in the same page's FAQ: PDF splitting not supported (image splitting is), WhatsApp expense text capture "in advanced development", duplicate detection weaker for temporary entries, the "פרטים" field usually filled manually — [FinBot "AI חשבונאי"](https://www.fin-bot.co.il/ai-%d7%97%d7%a9%d7%91%d7%95%d7%a0%d7%90%d7%99/)
- No chat assistant, natural-language querying, forecasting or narrative insight feature is mentioned on the AI page — [FinBot "AI חשבונאי"](https://www.fin-bot.co.il/ai-%d7%97%d7%a9%d7%91%d7%95%d7%a0%d7%90%d7%99/)

**Bank and credit-card feeds**
- [DOC] Help center has how-to articles "כיצד להתחבר לבנקאות פתוחה", "כיצד לבצע ניתוק להתחברות בנקאות פתוחה", "כיצד לבצע סנכרון ויבוא נתונים", "כיצד לבצע התאמת בנק" — [FinBot help: תהליכי התאמות](https://finbot.helpjuice.com/he_IL/r-hat-prc)
- [DOC] Open-banking flow: under business settings → "יבוא חשבונות בנק וכרטיסי אשראי"; choose start date, bank vs. credit card and institution, enter account owner's ID; redirect to the bank/card company to approve; credentials not stored in FinBot; consent must be renewed periodically per institution policy; data pulled = transactions, balances and "additional information"; supports "the main banks and credit card companies participating in the open-banking reform" (no list; licensed provider not named) — [FinBot help: open banking](https://finbot.helpjuice.com/he_IL/r-hat-prc/r-hat-prc-01)
- [DOC] Sync is triggered by a "סנכרון כל החשבונות" button or per-account "יבוא נתונים לחשבון"; no automatic schedule is stated; user is told not to leave the screen during sync — [FinBot help: sync and import](https://finbot.helpjuice.com/he_IL/r-hat-prc/r-hat-prc-03)
- Conflict: the marketing FAQ for the double-entry product says bank lines are loaded from Excel/DAT files or typed manually and that direct Open Banking is a future plan; file/automation-loaded lines are locked from editing — [FinBot "הכפולה"](https://www.fin-bot.co.il/%d7%94%d7%9b%d7%a4%d7%95%d7%9c%d7%94/); contradicted by the help-center open-banking article above and by the April 2026 blog claiming "automatic retrieval of bank transactions via Open Banking, subject to client approval" — [FinBot blog, 30 Apr 2026](https://www.fin-bot.co.il/%d7%aa%d7%95%d7%9b%d7%a0%d7%94-%d7%9c%d7%a8%d7%95%d7%90%d7%99-%d7%97%d7%a9%d7%91%d7%95%d7%9f/)
- [CLAIM] Reconciliation: automatic comparison of journal entries to bank lines, "מנוע חיפוש התאמות חדשני", "over 50%" time-saving claim (no baseline) — [FinBot "הכפולה"](https://www.fin-bot.co.il/%d7%94%d7%9b%d7%a4%d7%95%d7%9c%d7%94/)

**Tax-authority and compliance**
- [CLAIM] Direct transmission of VAT, advances and monthly reports ("שידור אוטומטי"), automated checks of allocation numbers (מספרי הקצאה), claims of alignment with חשבוניות ישראל, Amendment 13 of the privacy law, and an unspecified ISO security standard — [FinBot home](https://www.fin-bot.co.il/); [FinBot "AI חשבונאי"](https://www.fin-bot.co.il/ai-%d7%97%d7%a9%d7%91%d7%95%d7%a0%d7%90%d7%99/)

**API and integrations**
- No public developer documentation, swagger, or API product page was found on fin-bot.co.il; the home, AI, double-entry and blog pages do not mention an API — [FinBot home](https://www.fin-bot.co.il/)
- A help-center article "התממשקות רופאים סגמנט <> פינבוט" appears in search results describing a token copied from FinBot business settings (an API key for income-document issuance) into a partner platform so invoices are issued and synced to the accountant; the article itself redirected to a sign-in page when fetched and was not read — [FinBot help: Segment integration](https://finbot.helpjuice.com/he_IL/segment-finbot-intergration)
- SUMIT Books lists FinBot among systems from which it imports a full backup (index, transaction types, sort codes, transactions, bank lines, reconciliation history), which shows a FinBot data export consumable by a third party exists [SNAPSHOT] — [SUMIT Books: מבוא ליבוא תיקים](https://help.sumit.co.il/books/he/articles/15201887)

**Pricing and 2026 news**
- No price list or plan tiers are published; only promotions: "מענק הצטרפות של עד 10,000 ש"ח" for upgrading customers, 30 days free / one-month trial — [FinBot home](https://www.fin-bot.co.il/)
- 2026 blog output is four SEO buying-guides dated ~30 Apr 2026; no product-launch posts (open banking, new reports, API) were found on the blog index — [FinBot blog index](https://www.fin-bot.co.il/blog/)
- The help center distinguishes "מייצגים - מערכת חדשה" (accountants, new system; URL slug "Finbot_Edge") from "צד לקוח קצה - חדש", and a job listing requires experience with "the new FinBot", indicating a re-platformed product — [FinBot help center](https://finbot.helpjuice.com/he_IL/Accountants_Finbot_Edge); [AllJobs listing (secondary)](https://www.alljobs.co.il/m/p/jobs/8735285)

### Inferences
- FinBot's differentiation is workflow (capture → entry → transmission) plus human-in-the-loop service, not analytics. A CFO-style layer (cash-flow forecast, KPIs, variance, narrative insight) would sit above anything FinBot publishes today.
- Open banking is most likely live in the new ("Edge") system and the "הכפולה" FAQ is stale, because a step-by-step help article exists; but sync appears manual (button-driven), which is weaker than SUMIT's scheduled sync.
- With no public API, reuse of FinBot data by a third party would have to go through file export (Excel from reports/ledgers, backup export) or a commercial partnership; the Segment token suggests partner-level write access for income documents only.

### Gaps
- Content of FinBot's tax-report, annual-report, reconciliation-screen and import/export help articles (only category titles were retrievable); therefore trial balance, balance sheet, ledger (כרטסת), 6111, PCN874 and export-format support are unconfirmed either way.
- Whether a cross-client reporting-status board (VAT/advances per client per period) exists and what it shows; only the section name and two article titles were visible.
- Task management depth, missing-documents tracking logic, and any multi-client KPI views: not documented publicly.
- Pricing (per office / per file / per document) and any API terms: not published; would require a sales contact.
- The fin-bot.co.il/new-mng office-management page returned 404; the FinBot YouTube tutorial channel (youtube.com/@finbot-tutorial) was not reviewed.
- Which licensed financial-information provider powers FinBot's open banking: not stated.

---

## 2. SUMIT (business product and SUMIT Books for מייצגים): dashboards, reports, bank connectivity, AI, multi-client tools, and what is reachable by public API

### Takeaway
SUMIT Books documents a broad accountant toolset: trial balance in five layouts, P&L with period columns and gross-margin, debt aging, month-over-month change and continuity reports, a report generator (Diamond tier), company/personal/cross-office tax planning with recommendations, licensed open-banking sync with tiered and AI-assisted reconciliation, and (Oct 2026) a real-time office execution board. Almost none of this is exposed in the public API: the 84-path swagger is oriented to documents, payments, CRM and one journal-batch write call, so reports, ledgers, bank lines and cross-office views are portal-only.

### Cited Findings

**Core accounting reports (SUMIT Books, per client file)**
- [SNAPSHOT] Trial balance (מאזן בוחן): five types — balances / movements / by months (12 columns) / credit-only / debit-only; options for opening balances, prior-year results (retained earnings vs. per card), date field (reference vs. value), rounding, year-end-closing exclusion, zero-balance display, sort-code ranges, foreign-currency modes, and hiding card-level detail — [הפקת מאזן בוחן](https://help.sumit.co.il/books/he/articles/6743704)
- [SNAPSHOT] Foreign-currency trial balance has four display modes including "מאזן במט"ח משוערך בלבד" (revaluation is display-only; no journal entries created) — [הצגת סכומים במט"ח במאזן בוחן](https://help.sumit.co.il/books/he/articles/10435009)
- [SNAPSHOT] P&L (רווח והפסד): period selection, per-period (monthly) breakdown or total, closed-batches-only toggle; settings for P&L classification, gross-margin percentage, fixed assets, sort codes, rounding — [הפקת רווח והפסד](https://help.sumit.co.il/books/he/articles/6743723)
- [SNAPSHOT] Comparative P&L has no dedicated report: choose a date range spanning the periods and set "רמת פירוט" to the period type to get one column per year — [דו"ח רווח והפסד השוואתי](https://help.sumit.co.il/books/he/articles/11530750)
- [SNAPSHOT] P&L classification list is fixed (accounting standards); custom groupings are done through sort codes (קודי מיון) — [רווח והפסד עם סיווגים מותאמים](https://help.sumit.co.il/books/he/articles/15010053)
- [SNAPSHOT] P&L by partner share for partnership files — [רווח והפסד לפי חלק שותף](https://help.sumit.co.il/books/he/articles/15202008)
- [SNAPSHOT] Adjusted P&L for the annual return ("דוח רווח והפסד מתואם"), Silver tier and up; the user sets recognition percentages, the system does not — [דוח רווח והפסד מתואם](https://help.sumit.co.il/books/he/articles/15259323)
- [SNAPSHOT] Ledgers (כרטסת): single-card and bulk ("הדפסת כרטסות מרוכזת") with PDF/Excel/print; large bulk PDF falls back to HTM — [הדפסת כרטסות](https://help.sumit.co.il/books/he/articles/6788987)
- [SNAPSHOT] Debt aging via bulk ledger with "הסתרת תנועות מותאמות" and an "unreconciled amount" column — [גיול חובות בכרטסת מרוכזת](https://help.sumit.co.il/books/he/articles/11001060); [DOC] a dedicated "גיול חובות" report (customers, suppliers or both, as of a chosen date) was added in June 2026 and gained Excel export in Sept 2026 — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)

**Control and anomaly reports**
- [SNAPSHOT] "דוח שינויים בתנועות מחודש לחודש": flags month-over-month deviations above a minimum-percentage threshold by account type (missing or duplicated recurring expenses) — [דוח שינויים מחודש לחודש](https://help.sumit.co.il/books/he/articles/11864254)
- [SNAPSHOT] "דוח רציפות תנועות": per-card amount for every month of a year, three calculation methods, click-through to ledger — [דוח רציפות תנועות](https://help.sumit.co.il/books/he/articles/11325489)
- [SNAPSHOT] "דוח רציפות אסמכתאות": gaps, errors and duplicates in document numbering — [דוח רציפות אסמכתאות](https://help.sumit.co.il/books/he/articles/10568157)
- [SNAPSHOT] Balance-sheet audit checklist tools: cross-year batches report, cross-period reconciliations report, VAT comparison report (books vs. filings) — [כלים וטיפים בהכנת מאזן לביקורת](https://help.sumit.co.il/books/he/articles/10601708)
- [SNAPSHOT] Report generator ("מחולל דוחות"): Diamond tier and up; four custom report types (transactions, ledger, bank lines, account cards) with saved filters and display fields — [מחולל דוחות](https://help.sumit.co.il/books/he/articles/12007626)
- No balance-sheet statement (מאזן, as distinct from trial balance), cash-flow statement or cash-flow forecast article appears among the 27 report articles in the Books help collection [SNAPSHOT] — [Books reports collection](https://help.sumit.co.il/books/he/collections/10418346)

**Tax planning and annual returns**
- [SNAPSHOT] Company tax planning: annual tax simulation from file data up to a chosen month; outputs "תשלום חוב מס נדרש" and a recommended advances percentage; shows tax due, advances paid and forecast, withholding, expected year-end balance — [תכנון מס לחברה](https://help.sumit.co.il/books/he/articles/11324959); [מקדמות בתכנון מס](https://help.sumit.co.il/books/he/articles/11324474)
- [SNAPSHOT] Cross-office tax planning (individuals and companies): one table for all files with defined vs. recommended advances %, current and expected annual debt, study-fund benefit; annual income estimated by linear extrapolation (cumulative × 12 ÷ months elapsed) — [תכנון מס רוחבי ליחידים](https://help.sumit.co.il/books/he/articles/11577827); [תכנון מס רוחבי לחברות](https://help.sumit.co.il/books/he/articles/11651877)
- [SNAPSHOT] Annual 1301 module (Gold tier and up) with 6111, appendices, loss offset, pension-deposit optimisation, imports of forms 106/867 — [מבוא לדוחות שנתיים](https://help.sumit.co.il/books/he/articles/15250331); [DOC] new 1301 version left beta in Sept 2026 — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)

**Dashboards**
- [DOC] June 2026: a business dashboard on the client's business home page showing accounting data from the file — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- [DOC] Oct 2026: "מעקב ביצוע 2.0" — real-time view of office work across all files (intake, reconciliations, authority reports, payroll, profitability), displayable on a large auto-refreshing screen; "דף הבית שלי" can be set to this file-tracking dashboard; saved view configurations are remembered — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- [SNAPSHOT] Business product "לוחות בקרה" module: user-built home screens composed of text, links, folder links, embedded view content (a report), card content and module buttons; can replace the default home page — [לוחות בקרה](https://help.sumit.co.il/he/articles/6359452)
- [SNAPSHOT] Business product custom reports are "views" (table or summary) over documents or document lines, with filters, summary rows and saved "הדוחות שלי" — [דוחות על בסיס מסמכים](https://help.sumit.co.il/he/articles/9479341); [תצוגה על בסיס שורות](https://help.sumit.co.il/he/articles/15444597)
- [SNAPSHOT] CRM article states custom reports/dashboards with tables, summaries, filters and graphs can be built — [ניהול CRM מלא](https://help.sumit.co.il/he/articles/10804469)

**Bank and credit-card connectivity**
- [SNAPSHOT] SUMIT states it holds an Israel Securities Authority licence as a financial-information service provider, enabling bank/card sync on open-banking infrastructure — [רישיון נותני שירותי מידע פיננסים](https://help.sumit.co.il/he/articles/10317147)
- [SNAPSHOT] Two sync methods: legacy username/password and open banking; credit cards can be synced only via open banking; username/password "will soon not be allowed"; prerequisites are representative verification and 2FA for all office users — [מבוא לסנכרון חשבונות בנק ואשראי](https://help.sumit.co.il/books/he/articles/11062052)
- [SNAPSHOT] Data freshness under open banking: bank accounts 1 day back with 12 months of history; credit cards 3 days back (4 at Hapoalim) with 12 months; unsupported: Citibank; Yahav and Postal Bank have no FX/credit support — [תדירות קבלת נתונים בסנכרון](https://help.sumit.co.il/books/he/articles/11548624)
- [SNAPSHOT] Scheduled automatic sync runs weekly, every Sunday morning; a "sync all accounts" action exists office-wide; accounts requiring OTP are manual-sync only — [ניהול החשבונות לסנכרון אוטומטי](https://help.sumit.co.il/books/he/articles/9965386); [סנכרון חשבונות הדורשים קוד](https://help.sumit.co.il/books/he/articles/11811839)
- [SNAPSHOT] Office-wide sync screen with status tabs (connecting / faults / inactive / manual-only / healthy / archive), last sync, last transaction, and "expect transactions until" date — [מסך חשבונות לסנכרון](https://help.sumit.co.il/books/he/articles/11859833)
- [SNAPSHOT] Bank pages come from four channels: automatic sync, import from previous system, Excel or Bankin.dat import, manual typing; automatic loading of bank accounts also brings cheque images and transfer details — [מבוא לדפי בנק](https://help.sumit.co.il/books/he/articles/12440851); [מבוא להתאמות בנק ואשראי](https://help.sumit.co.il/books/he/articles/6220780)
- [SNAPSHOT] Business-side module "חשבונות בנק ואשראי": central screen of bank/card lines, mark-as-handled, create income/expense document from a line, export to Excel or Hashavshevet `bankin.dat`; lines flow automatically to the connected accountant's file — [מבוא למודול חשבונות בנק ואשראי](https://help.sumit.co.il/he/articles/15106826); [יצוא שורות בנק ואשראי](https://help.sumit.co.il/he/articles/15156768)
- Conflict on plan gating: help articles say the bank module is available from "צמיחה" — [מבוא למודול](https://help.sumit.co.il/he/articles/15106826); another help article and the live pricing table show bank-account sync from "התחלה" — [הוספת חשבון עבור הנה"ח](https://help.sumit.co.il/he/articles/11002064); [SUMIT business pricing table](https://app.sumit.co.il/actionsbilling/packagesiframe/)

**Reconciliation**
- [SNAPSHOT] Quick reconciliation runs a tiered matcher: (1) same amount + same reference + day gap ≤ X; (2) same amount + day gap ≤ X; (3–4) same between journal entries; (5–6) cumulative run to a zero balance regardless of day window — [איך המערכת מבצעת התאמות מהירות](https://help.sumit.co.il/books/he/articles/15107603)
- [SNAPSHOT] "התאמות חכמות ב-AI": after a counter-entry is created once for a bank line with given details, the system suggests the same account on later lines (magic-wand icon), with a bulk "תנועות נגדיות מהירות" screen that creates entries and closes reconciliations — [התאמות חכמות ב-AI](https://help.sumit.co.il/books/he/articles/11454256)
- [SNAPSHOT] Reconciliation audit screen explains the gap between book balance and bank balance (open items, cross-year reconciliations); reconciliation history records which employee performed each match — [ביקורת התאמות](https://help.sumit.co.il/books/he/articles/10333516); [היסטוריית התאמות](https://help.sumit.co.il/books/he/articles/10102593)
- [SNAPSHOT] Income documents can be generated per bank line from the reconciliation screen (files linked to a business only) — [מבוא להתאמות בנק ואשראי](https://help.sumit.co.il/books/he/articles/6220780)
- [DOC] June 2026: client-side completion of missing documents against bank lines; Oct 2026: "אוטומציית התאמות" and "ביקורת התאמות" updates — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)

**AI**
- [SNAPSHOT] Three AI areas: bank/card reconciliation, file filing (document type, supplier, amount, date + suggested journal placement), and support assistant; the support bot is said to answer over 70% of questions without a human — [שימוש ב-AI במערכת SUMIT](https://help.sumit.co.il/books/he/articles/11454182)
- [SNAPSHOT] File recognition uses three engines: AI (free-layout, infers debit/credit and transaction type, learns from the file's journal), OCR templates, and ZUGFeRD; extracted fields are reference number, date, amount, supplier tax ID — [איך עובד מנגנון זיהוי הקבצים](https://help.sumit.co.il/books/he/articles/13621249)
- [DOC] Mar–Apr 2026: new AI recognition engine in filing ("over 99% recognition", vendor figure); May 2026: "תיוק הוצאות AI 2.0" for all offices on Silver and up — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- [SNAPSHOT] "העוזר האישי ב-AI" (Gold and up) is a help-center support assistant; it does not access client-file content — [העוזר האישי ב-AI](https://help.sumit.co.il/books/he/articles/11782435)
- [DOC] Live pricing table lists "פענוח מסמכים באמצעות AI" and "התאמות AI (תנועות נגדיות)" from the Silver plan — [SUMIT Books pricing table](https://app.sumit.co.il/actionsbilling/bookspackagesiframe/)

**Accountant-side multi-client tools**
- [SNAPSHOT] "מעקב דיווחים רוחבי": annual view (VAT / income-tax advances / withholding / National-Insurance advances) and bi-monthly view, filter by file manager, each cell shows report amount and status (saved / transmitted and paid) and opens the filing screen — [מעקב דיווחים רוחבי](https://help.sumit.co.il/books/he/articles/15285029); [DOC] Oct 2026 added monthly and annual cross-office trackers, per-report-type trackers by stage, and bulk save/approve/submit — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- [SNAPSHOT] "תיקים לדיווח": files needing VAT / advances / withholding / National-Insurance reports, files with images awaiting intake — [תיקים לדיווח](https://help.sumit.co.il/books/he/articles/5836730)
- [SNAPSHOT] Cross-section reports ("דוחות חתך") under office management: journal-entry execution and efficiency, bank-line efficiency (import/sync vs. manual), file-filing counts, reconciliation execution and efficiency (quick/AI vs. manual), reporting efficiency (API vs. manual), required reconciliations per file, changes in transactions, and balances by account type across all files — [דוחות חתך ליעילות](https://help.sumit.co.il/books/he/articles/11512913); [מבוא לניהול המשרד](https://help.sumit.co.il/books/he/articles/11999291)
- [SNAPSHOT] "דוח חתך לפי סוג חשבון": all cards of a chosen account type with balances across every file in one table; used to check exempt dealers against the turnover ceiling — [דוח חתך לפי סוג חשבון](https://help.sumit.co.il/books/he/articles/11325535)
- [SNAPSHOT] "השוואת הכנסות לפי תקופות": cross-file revenue comparison to prior periods, used for trend checks and grant eligibility — [השוואת הכנסות לפי תקופות](https://help.sumit.co.il/books/he/articles/11859745)
- [SNAPSHOT] "דוח שינויים בתנועות" (office-wide): unusual month-to-month changes by account type per file — [דוח שינויים בתנועות](https://help.sumit.co.il/books/he/articles/11651677)
- [SNAPSHOT] "דוח סטטוס התקדמות הצוות": per-employee adoption matrix of system capabilities — [סטטוס התקדמות הצוות](https://help.sumit.co.il/books/he/articles/11652647)
- [SNAPSHOT] Connected-clients status: first connection, last login, last materials transfer, last income document — [דוח סטטוס לקוחות מחוברים](https://help.sumit.co.il/books/he/articles/11652576)
- [SNAPSHOT] Missing-materials loop: client button "סיימתי להעלות חומרים", a sortable "קבלת חומרים אחרונה" column, manual and scheduled reminders, WhatsApp templates — [איך מתעדכנים כשהלקוח מסיים](https://help.sumit.co.il/books/he/articles/10693930); [תזכורת לשליחת חומרים](https://help.sumit.co.il/books/he/articles/6374516); [הודעות WhatsApp ללקוחות](https://help.sumit.co.il/books/he/articles/6799316)
- [SNAPSHOT] Office-wide uniform-structure backup of all files in one action (ZIP by email, 15–30 minutes) — [גיבוי רוחבי במבנה אחיד](https://help.sumit.co.il/books/he/articles/14838817)
- [SNAPSHOT] Client-facing exposure: office can expose P&L, trial balance, VAT and advances history, ledger and bulk ledgers to the client portal, per office default or per file, closed batches only or including open — [הנגשת נתוני הנה"ח ללקוחות](https://help.sumit.co.il/books/he/articles/6421278)
- [SNAPSHOT] Client portal VAT and advances views are forecasts based on current data, not final filing figures — [דו"ח תשלומים למע"מ](https://help.sumit.co.il/he/articles/11003063)

**Webhooks / triggers**
- [SNAPSHOT] Triggers fire on create/update of cards in a folder+view and can send email/SMS, update status, or call a webhook (JSON or FORM) containing the view's fields; retry: 10-second timeout, retry after 30 seconds, 5 attempts, then the trigger is suspended; no payload signature is documented; linked fields from other folders are not included — [מבוא לטריגרים](https://help.sumit.co.il/he/articles/6324125); [שליחת Webhook](https://help.sumit.co.il/he/articles/11577644); [Webhook ל-Make](https://help.sumit.co.il/he/articles/10442304)
- [DOC] Triggers (Zapier/Make) are included from the "צמיחה" business plan; official Make and Zapier apps exist — [SUMIT business pricing table](https://app.sumit.co.il/actionsbilling/packagesiframe/); [אינטגרציה עם Make](https://help.sumit.co.il/he/articles/5840257)

**Public API coverage vs. portal-only**
- [SNAPSHOT] The public swagger ("SUMIT API - Full", v1, saved 19 Aug 2026) has 84 paths in these groups: accounting/customers, accounting/documents (create, list, getdetails, getpdf, send, cancel, addexpense, movetobooks, getdebt, getdebtreport), accounting/general (VAT rate, FX rate, settings, bank-account verification, document numbering), accounting/incomeitems, billing (payments, payment methods, recurring), creditguy (gateway, vault, billing batch), crm (data, schema, views), books/transactions/createbatch, triggers (subscribe/unsubscribe), website (companies create/getdetails/update/listquotas/installapplications, users, permissions), sms, email lists, fax, stock/list, deals, scheduled documents, customer-service tickets — [SUMIT API documentation](https://app.sumit.co.il/developers/api/)
- [SNAPSHOT] The only path under `/books/` is `/books/transactions/createbatch/` (write journal batch); there are no read paths for trial balance, P&L, ledgers, account index, bank lines, reconciliations, VAT/advances reports, cross-office tracking, tax planning or 1301 — [SUMIT API documentation](https://app.sumit.co.il/developers/api/)
- [DOC] June 2026 changelog announces a "new developer API over the bookkeeping system", first used by a payroll integration that pushes journal entries in one batch; Aug 2026 adds an API call to create businesses automatically and batch-update of journal transactions after import from file or API; July 2026 adds an email alert when nearing the monthly API-call quota; Sept 2026 opens the test environment to all customers — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- [SNAPSHOT] Read-side calls that return business data in bulk: `documents/list`, `documents/getdebtreport`, `billing/payments/list`, `stock/stock/list`, `crm/data/listentities` (+ `crm/views/listviews`, `crm/data/getentitieshtml`), `incomeitems/list`, `website/companies/listquotas` — [SUMIT API documentation](https://app.sumit.co.il/developers/api/)
- [SNAPSHOT] SUMIT support does not provide developer/debugging help; a sandbox with separate keys exists; API keys are a public+private pair, private shown once — [תמיכה למפתחים](https://help.sumit.co.il/he/articles/10501363); [ניהול מפתחות API](https://help.sumit.co.il/he/articles/15532017)

**Pricing tiers that gate analysis features (SUMIT Books, live 26 Nov 2026)**
- [DOC] Silver "כסף" from ₪590/month (files ₪19 exempt / ₪29 other single-entry / ₪39 double-entry): AI document parsing, AI reconciliation, depreciation report, P&L adjustments. Gold "זהב" from ₪1,990 (₪9/19/29): adds annual 1301 reports and "ניהול חתכים ברמת חשבון/תנועה". Diamond "יהלום" from ₪4,990 (₪7/17/27): adds "מחולל דוחות" and SSO/SAML. Premium from ₪19,990 for 999+ files. Prices exclude VAT; the office pays the higher of plan price or file costs — [SUMIT Books pricing table](https://app.sumit.co.il/actionsbilling/bookspackagesiframe/)
- [DOC] "הענקת פעולות ללקוחות" lets the office fund client-side actions at ₪10/₪9/₪7 per business by tier — [SUMIT Books pricing table](https://app.sumit.co.il/actionsbilling/bookspackagesiframe/)

**Webinars / tutorials describing under-used tools**
- [SNAPSHOT] SUMIT Books runs fixed recurring webinars: system principles (weekly), basics for new teams (weekly), training for the office's clients (weekly), income import (start of month), VAT report preparation (before each deadline), reconciliation and bank sync (after VAT deadline), and a monthly "העמקה" session covering dynamic templates, file audit, preparing a balance for audit, control reports, personal and cross-office tax planning, depreciation and adjustments — [ובינרי הדרכה קבועים - SUMIT Books](https://help.sumit.co.il/books/he/articles/10300775)
- [SNAPSHOT] SUMIT Biz runs two monthly series (basic business management; collection tools) — [ובינרי הדרכה קבועים — SUMIT Biz](https://help.sumit.co.il/he/articles/15691975)
- [DOC] July 2026: a new context-aware in-product help system (guides, troubleshooting, videos, webinars per screen); Sept 2026: webinars accessible from chat; June 2026: training videos for key screens — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- [SNAPSHOT] The office-management reports that the "team progress" matrix itself tracks as advanced/less-adopted capabilities include trial balance, 856, continuity reports, cross-office tax planning, advances sync, complex transactions and import declarations — [סטטוס התקדמות הצוות](https://help.sumit.co.il/books/he/articles/11652647)

### Inferences
- The tools SUMIT positions as "deep-dive" (and therefore likely under-used) are exactly the analytic ones: month-over-month change report, continuity reports, cross-section balances by account type, revenue comparison across periods, cross-office tax planning, reconciliation audit, and efficiency reports. These are the closest SUMIT gets to CFO-style insight and are natural benchmarks for a competing layer.
- SUMIT's analysis is ledger-centric and backward-looking. No documented cash-flow forecast, budget-vs-actual in Books, KPI library, ratio analysis, or natural-language Q&A over client data was found; the AI assistant is a support bot.
- For a third party, SUMIT's books are effectively write-only through the API (createbatch) and read-only through the portal or file exports. Matching SUMIT's reports via API means recomputing them from documents and payments (business side) or from uniform-structure/Hashavshevet exports (books side).
- The Oct 2026 "מעקב ביצוע 2.0" wall-screen and bulk approve/submit trackers raise the bar for accountant-office control planes; an office dashboard without per-stage status and bulk actions will look dated.

### Gaps
- Whether the swagger gained Books read endpoints after 19 Aug 2026 could not be confirmed without loading the JS-rendered developer page; the changelog through Oct 2026 mentions only write-side additions.
- Exact content of the June 2026 business-home dashboard and of "מעקב ביצוע 2.0" (which KPIs, how "profitability" is computed) — behind login.
- A feature literally named "דיווח חכם" was not found in the help center or changelog; "דוחות חכמים לניהול המשרד" is the title of an overview article of office reports — [דוחות חכמים לניהול המשרד](https://help.sumit.co.il/books/he/articles/6137521)
- No "BI" product or embedded BI tool is documented for SUMIT.
- SUMIT's YouTube channel and webinar recordings were not reviewed (web search returned no relevant results; video content is not text-readable). Several Books help articles are video-only.
- Changelog entries after October 2026 and before March 2026 were not re-read live (the page is ~232K characters; earlier months come from the July 2026 snapshot).

---

## 3. API pricing/quota model and efficient-read guidance (both vendors)

### Takeaway
SUMIT bills on a plan-plus-overage model with two separate monthly counters — "actions" and API calls — where included API calls are five times the plan's actions and each extra call costs 25% of the plan's extra-action price; accumulated overage above the plan price triggers an immediate collection attempt and, if it fails repeatedly, a full account block. FinBot publishes no API, quota or pricing model at all.

### Cited Findings
- [DOC] Business plans (live 26 Nov 2026, ex-VAT): פטור ₪0 / 10 actions (no overage option); התחלה ₪19 / 50 actions / ₪0.35 per extra action; צמיחה ₪99 / 400 / ₪0.25; מתקדם ₪299 / 1,500 / ₪0.23; API access from התחלה; triggers from צמיחה; above 6,000 actions contact sales; annual billing 20% cheaper; internal-bookkeeping module ₪299/month extra — [SUMIT business pricing table](https://app.sumit.co.il/actionsbilling/packagesiframe/)
- [DOC] An "action" is defined as creating a document, a credit charge and similar; a combined operation (document + charge) counts as two actions [SNAPSHOT] — [SUMIT business pricing table](https://app.sumit.co.il/actionsbilling/packagesiframe/); [איך עובד המחירון](https://help.sumit.co.il/he/articles/5507895)
- [SNAPSHOT] API calls are included at five times the number of actions; overage is charged at 25% of an action's price; storage overage ₪5 per GB per month — [איך עובד המחירון](https://help.sumit.co.il/he/articles/5507895)
- [SNAPSHOT] "Every plan includes a number of actions plus a number of API calls at no cost… there is a small additional cost for every action and/or API call above" the included amounts; each transaction attempt through the WooCommerce plugin costs one API call — [תוסף סליקה ל-WooCommerce](https://help.sumit.co.il/he/articles/5830000)
- [SNAPSHOT] Overage is normally billed at the next billing date, but when accumulated extra-action charges exceed the plan price the system performs an immediate "פריקת חוב"; "if the debt discharge fails over several attempts, the system is blocked for work"; upgrading raises the quota from that moment and credits overage already paid up to the new plan's price — [הערות מתקדמות על שיטת התמחור](https://help.sumit.co.il/he/articles/6247623)
- [SNAPSHOT] Technical throttle is separate: about 100 API calls per minute, exceeding it causes a temporary block — [מגבלות ניהול המידע במערכת](https://help.sumit.co.il/he/articles/9394082)
- [SNAPSHOT] Test track: free with no time limit, about 100 actions and about 400 API calls per month, all documents under fictitious company number 999999998 — [מסלול בדיקות במערכת SUMIT](https://help.sumit.co.il/he/articles/15291230); [DOC] the test environment was opened to all customers in Sept 2026 — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- [SNAPSHOT] In multi-business setups, a "paid" business's plan, extra actions and other charges are collected from the main business's payment method — [מבוא לעסקים משולמים](https://help.sumit.co.il/he/articles/10792013)
- [DOC] Quota visibility: `POST /website/companies/listquotas/` exists in the public API [SNAPSHOT] — [SUMIT API documentation](https://app.sumit.co.il/developers/api/); an email alert when nearing the monthly API-call quota was added in July 2026 — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- [SNAPSHOT] Webhook delivery to the integrator is push-based with 5 retries, and drafts are not final documents until filed — [מבוא לטריגרים](https://help.sumit.co.il/he/articles/6324125)
- [SNAPSHOT] Zero-API bulk paths exist in the portal: CSV/Excel export from any folder, full Excel and uniform-structure (מבנה אחיד) backup, Hashavshevet-format export, bank-line export to Excel/`bankin.dat`, and an office-wide uniform-structure backup of all files — [איך שומרים/מגבים את הנתונים](https://help.sumit.co.il/he/articles/5835260); [גיבוי רוחבי במבנה אחיד](https://help.sumit.co.il/books/he/articles/14838817); [יצוא שורות בנק ואשראי](https://help.sumit.co.il/he/articles/15156768)
- SUMIT Books accountant pricing is per plan and per file, not per API call; the pricing table does not state an API-call allowance for Books plans — [SUMIT Books pricing table](https://app.sumit.co.il/actionsbilling/bookspackagesiframe/)
- FinBot: no API pricing, quota or rate-limit information is published; the only API trace is a partner token for income-document issuance (article not readable without sign-in) — [FinBot help: Segment integration](https://finbot.helpjuice.com/he_IL/segment-finbot-intergration)

### Inferences
- Implied SUMIT numbers (computed, not quoted by SUMIT): included API calls ≈ 250 / 2,000 / 7,500 per month on התחלה / צמיחה / מתקדם; extra API call ≈ ₪0.0875 / ₪0.0625 / ₪0.0575. A 10,000-call month on the ₪99 plan would add about ₪500, which exceeds the plan price and would trigger the immediate-collection mechanism.
- Efficient-read pattern that follows from the documented model: (a) prefer list/report calls that return many records per call (`documents/list`, `getdebtreport`, `payments/list`, `listentities`) over per-document `getdetails`/`getpdf`; (b) fetch detail or PDF once per document and cache permanently, since final documents are immutable; (c) use trigger webhooks to learn about changes instead of polling; (d) check `listquotas` before paid batches; (e) stay well under ~100 calls/minute; (f) for ledger-level data (trial balance, ledgers, bank lines) use portal exports or the uniform-structure backup because no read API exists. SUMIT publishes no official bulk-read best-practice article; this guidance is derived.
- Because Books reports are portal-only, any "reuse via API" strategy for SUMIT analysis is really "recompute from raw documents plus periodic file export", and the cost driver is document-detail calls, not report calls.

### Gaps
- Whether Books-side API calls (createbatch and the June 2026 Books developer API) draw from the business plan's API counter, a Books counter, or are unmetered: not documented in the sources read.
- The exact obligo threshold, number of collection attempts before blocking, and release procedure: not published.
- Whether `documents/list` paginates and its maximum page size: not confirmed from documentation in this pass.
- Slight inconsistency between the 5× rule for paid plans and the test track's ~100 actions / ~400 calls; SUMIT does not explain it.
- FinBot commercial terms for any data access: unknown.

---

## 4. Positioning: comparable analysis features in Rivhit, iCount, Green Invoice (morning) and Priority

### Takeaway
On their public pages, Rivhit is the only one of the four that explicitly markets management reporting (real-time snapshot, P&L, cash flow, debt aging, parameterised reports); iCount and morning present reports as a secondary bookkeeping feature and lean on open APIs and add-ons; Priority is a full ERP that now markets natural-language AI reporting. FinBot and SUMIT Books sit in the accountant-office segment, where the comparison point is Rivhit's representatives suite.

### Cited Findings
- Rivhit [CLAIM]: "תמונת מצב פיננסית בזמן אמת", continuously updated P&L, cash flow ("תזרים מזומנים") and balance summaries ("ריכוז יתרות"), "דוח גיול חובות" paired with a CRM module, "דוחות מותאמים לפי פרמטרים" (customer, item, agent, period), a "דפי בנק" module, Masav module and cheque scanner, "ריווחית DOCS" with OCR creating automatic journal entries, a representatives' bookkeeping system (single and double entry), "C-Report" for audit and financial-statement preparation, and "API לבתי תוכנה" with documentation — [Rivhit home](https://www.rivhit.co.il/)
- iCount [CLAIM]: reports listed under "לנתח את העסק מלמעלה" are receipts-payments ledger, VAT, income-tax advances, ledgers, suppliers and inventory; an accessible API and a Make integration are advertised; the home page does not mention dashboards, P&L, cash flow, debt aging, bank feeds or reconciliation — [iCount home](https://www.icount.co.il/)
- morning / Green Invoice [CLAIM]: "גרפים ודוחות" showing the business's current financial picture, expense management with an expense report, accountant permissions and one-click reporting to the accountant, cash-flow and income management for companies, a developer API, and an add-ons catalogue (Wix, WooCommerce, Shopify, CRM); the features page does not mention P&L, VAT forecast, bank/open-banking connection or OCR — [morning features](https://www.greeninvoice.co.il/features/)
- Priority [CLAIM]: positions as "#1 ERP for SMBs"/mid-market with an "Analytics and Business Insights" product and "aiERP" that lets users chat with the ERP in natural language to build, analyse and summarise custom reports and forecast demand, plus an embedded AI companion and specialised agents — [Priority home](https://www.priority-software.com/he/)
- SUMIT exports to Rivhit, Priority Zoom and Hashavshevet formats, and imports full backups from Hashavshevet, Rivhit and FinBot among others, which is how offices move between these systems [SNAPSHOT] — [יצוא נתונים אל ריווחית](https://help.sumit.co.il/he/articles/5836728); [מבוא ליבוא תיקים](https://help.sumit.co.il/books/he/articles/15201887)
- Prior internal benchmark (secondary, repo document dated mid-2026) judged that none of morning, iCount or Rivhit offered a native cash-flow forecast combining bank and bookkeeping data — recorded in `docs/RESEARCH_FINANCE_SYSTEMS_BENCHMARK.md`; Rivhit's current home page does list a cash-flow report — [Rivhit home](https://www.rivhit.co.il/)

### Inferences
- Among the Israeli SMB/accountant tools reviewed, natural-language analysis over a customer's own financial data is marketed only by Priority; FinBot's and SUMIT's AI is capture/matching/support. A conversational CFO layer is a differentiator against the two main targets, not a catch-up item.
- Rivhit is the reference for owner-facing management reporting in this segment; SUMIT is the reference for accountant-office control and tax planning; FinBot is the reference for capture-with-human-QA and a white-label client app.

### Gaps
- Only home/feature pages were read for these four; help centers, pricing gates, bank-feed mechanics and API scopes were not verified. Absence of a feature on a home page is not evidence the product lacks it.
- morning's and iCount's bank-connection and OCR capabilities, and Priority's bank reconciliation and API (REST/OData), were not confirmed in this pass.
- No independent accountant reviews comparing these systems' analysis features were located; web search for Hebrew queries returned no usable secondary sources.

---

## 5. Analysis/dashboard capabilities that appear to be table stakes in 2026

### Takeaway
Across SUMIT Books, FinBot and Rivhit, the baseline is a configurable P&L and ledger set with Excel/PDF export, automated bank and card feeds with assisted reconciliation, AI document capture, an exceptions/alerts surface, a cross-client reporting-status board, and client-portal exposure of reports; forecasting, KPIs and conversational analysis are not yet baseline.

### Cited Findings
1. P&L with period columns (monthly/quarterly/annual), saved configurations and sort-code grouping — [SUMIT P&L](https://help.sumit.co.il/books/he/articles/6743723); [FinBot "הכפולה"](https://www.fin-bot.co.il/%d7%94%d7%9b%d7%a4%d7%95%d7%9c%d7%94/); [Rivhit home](https://www.rivhit.co.il/)
2. Trial balance in several layouts with drill-down to the ledger — [SUMIT trial balance](https://help.sumit.co.il/books/he/articles/6743704); [client-portal trial balance](https://help.sumit.co.il/he/articles/11002922)
3. Ledgers and bulk ledgers with Excel/PDF export from every report — [SUMIT ledgers](https://help.sumit.co.il/books/he/articles/6788987); [FinBot "הכפולה"](https://www.fin-bot.co.il/%d7%94%d7%9b%d7%a4%d7%95%d7%9c%d7%94/)
4. Debt aging for customers and suppliers as of a date — [SUMIT changelog, June 2026](https://help.sumit.co.il/books/he/articles/6413230); [Rivhit home](https://www.rivhit.co.il/)
5. Period-over-period comparison (multi-year columns; revenue vs. prior periods) — [SUMIT comparative P&L](https://help.sumit.co.il/books/he/articles/11530750); [SUMIT revenue comparison](https://help.sumit.co.il/books/he/articles/11859745)
6. Month-over-month anomaly detection on recurring items and duplicate/missing-document flags — [SUMIT change report](https://help.sumit.co.il/books/he/articles/11864254); [FinBot "AI חשבונאי"](https://www.fin-bot.co.il/ai-%d7%97%d7%a9%d7%91%d7%95%d7%a0%d7%90%d7%99/)
7. Open-banking bank and credit-card feeds with consent renewal, plus file import fallback (Excel/DAT) — [SUMIT sync intro](https://help.sumit.co.il/books/he/articles/11062052); [FinBot open banking](https://finbot.helpjuice.com/he_IL/r-hat-prc/r-hat-prc-01)
8. Assisted bank reconciliation (rule tiers and learned counter-entries) with a pending-both-sides view — [SUMIT quick reconciliation](https://help.sumit.co.il/books/he/articles/15107603); [SUMIT AI reconciliation](https://help.sumit.co.il/books/he/articles/11454256); [FinBot "הכפולה"](https://www.fin-bot.co.il/%d7%94%d7%9b%d7%a4%d7%95%d7%9c%d7%94/)
9. AI/OCR document capture that proposes the journal entry and shows source beside entry — [SUMIT recognition engines](https://help.sumit.co.il/books/he/articles/13621249); [FinBot "AI חשבונאי"](https://www.fin-bot.co.il/ai-%d7%97%d7%a9%d7%91%d7%95%d7%a0%d7%90%d7%99/); [Rivhit home](https://www.rivhit.co.il/)
10. Cross-client reporting-status tracking for VAT, advances, withholding and National Insurance with bulk actions — [SUMIT cross-office tracking](https://help.sumit.co.il/books/he/articles/15285029); [FinBot reporting management](https://finbot.helpjuice.com/he_IL/management-system)
11. Office home dashboard with document-status counters, deadlines calendar and cross-client exception alerts — [FinBot home screen](https://finbot.helpjuice.com/he_IL/r-dsh-scr/r-dsh-scr-01); [SUMIT changelog, Oct 2026](https://help.sumit.co.il/books/he/articles/6413230)
12. Missing-materials loop: client "done uploading" signal, last-received tracking, automated reminders and WhatsApp — [SUMIT reminders](https://help.sumit.co.il/books/he/articles/6374516); [FinBot "AI חשבונאי"](https://www.fin-bot.co.il/ai-%d7%97%d7%a9%d7%91%d7%95%d7%a0%d7%90%d7%99/)
13. Client-facing portal/app exposing P&L, trial balance, VAT/advances amounts and a business dashboard — [SUMIT exposure to clients](https://help.sumit.co.il/books/he/articles/6421278); [FinBot home](https://www.fin-bot.co.il/)
14. Tax-liability forecast and advances recommendation (per file and across the office) — [SUMIT company tax planning](https://help.sumit.co.il/books/he/articles/11324959); [SUMIT cross-office tax planning](https://help.sumit.co.il/books/he/articles/11577827)
15. Staff productivity/efficiency and workload reports per employee and per file — [SUMIT efficiency reports](https://help.sumit.co.il/books/he/articles/11512913); [FinBot blog, 30 Apr 2026](https://www.fin-bot.co.il/%d7%aa%d7%95%d7%9b%d7%a0%d7%94-%d7%9c%d7%a8%d7%95%d7%90%d7%99-%d7%97%d7%a9%d7%91%d7%95%d7%a0%d7%95%d7%aa/)

### Inferences
- Items 1–3, 7–10 and 13 are documented for both main targets and can be treated as hard table stakes. Items 4–6, 11–12 and 14–15 are documented in depth for SUMIT and only claimed or partially documented for FinBot; a competitor should still match them because SUMIT sets the expectation for offices.
- Not table stakes (absent or undocumented in both main targets): bank-plus-books cash-flow forecasting, budget vs. actual in the accountant product, KPI/ratio dashboards, scenario modelling, and natural-language Q&A over client data. These are where a "CFO operating system" can be ahead rather than behind.
- Where the competing system lags is likely breadth of ledger-grade report options (five trial-balance layouts, FX display modes, sort-code grouping, closed-batch filters) and bulk cross-client actions, rather than insight features.

### Gaps
- FinBot evidence for several items rests on marketing pages; hands-on verification would need a demo account.
- No usage data exists publicly on which of these features offices actually use, so "table stakes" here means "offered and documented", not "adopted".
- The list reflects Israeli accountant-office and SMB tools only; enterprise FP&A tools were out of scope.
