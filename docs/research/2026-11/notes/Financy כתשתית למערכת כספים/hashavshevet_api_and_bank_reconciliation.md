# Hashavshevet (חשבשבת: H-ERP on-prem / H-CLOUD / H-WEB-WizCloud): read/write channels, bank-statement import and bank reconciliation automation, and Open Finance/third-party connectors (state as of 2026-11-29)

Method note: extends (does not repeat) `docs/research/2026-11/notes/מוכנות רצף להטמעה במשרד רואי חשבון/hashavshevet_integration.md` (fetched 2026-11-26; called "the prior note" below). Where something is already covered there (WizCloud auth/session, H-Connect relay, MOVEIN field list, BKMV record layout, schema, privacy law), it gets one summary line here plus a pointer to the prior note. New primary sources read in full this session (2026-11-29): the WizCloud bank-statements API page, the vendor's Bankin.dat/.prm guide, the H-WEB 2022 full guidebook (reconciliation chapters), the Masofon2 page, the H-DOKKA open-banking guide (dated 8/26), the H-DOKKA users guide, the "what's new" documents for the 2025 edition (8/25) and the 2026a edition, and the Financy/Open Finance llms.txt and Business Systems API pages. Public sources only; no sign-in and no API calls. "Vendor claim" = marketing; "documented" = technical documentation.

---

## 1. Channel map: every way into Hashavshevet, with read/write scope, prerequisites, cost and reliability

### Takeaway
There are seven usable channels. Two are live APIs: the WizCloud REST API (cloud only) and H-Connect (on-prem, relayed through the vendor). Three are file/DB paths: file interfaces run by Masofon2, read-only ODBC/SQL, and the report generator / BKMV export. Two are vendor-partner add-ons that already feed bank pages automatically: H-DOKKA (open banking, documents) and HMATCH (BiZIBOX bank pages). Every write channel lands in a staging area (a temporary batch or the bank-pages table) that a human then issues or reconciles. No channel writes reconciliation matches.

### Channel table (synthesised from the findings below; each cell is sourced in the findings)

| # | Channel | Edition | READ | WRITE | Prerequisites | Cost (public) | Reliability / caveats |
|---|---|---|---|---|---|---|---|
| 1 | WizCloud REST API v2.0.0 | H-WEB only | Only through pre-designed "External" reports (`ExportDataApi/exportData`); webhooks (Triggers) on 9 tables incl. `bankpages` and `bankjurnalmatch` | Journal: temp batch → check → issue (`jtransApi/*`). Accounts/index, sort codes, trans types, documents, receipts, **bank pages** (`BankPagesApi/importBankPage`) | A company user for the third party; a super-user issues the token; daily `createSession` gives a 24h token | No API fee documented | No documented rate limits, SLA or pagination |
| 2 | H-Connect API | On-prem Windows, 2020 SP5+ | `reports` plugin: pre-built report-generator reports | Plugins `HESHIN`, `IMOVEIN`, `KUPAIN`, `Movein`, `Itemin`. All are ingested **only** by Masofon2. No bank-pages plugin is listed | H-Connect add-on installed by the vendor; NetPassport signing; a live on-prem "station" | Contract price not public; support NIS 400 + VAT/hour | Returns "success" even when Masofon2 isn't configured; "Not in service" when the station is offline |
| 3 | File interfaces + Masofon2 (auto-import) | On-prem (also usable on H-CLOUD) | — | Accounts, items, **bank pages**, FX rates, stock, cash, **journal (MOVEIN)**, documents to temp, CRM and more | Files dropped on the server; Masofon2 batch file scheduled in Windows Task Scheduler | Interfaces free | `.err` logs; unattended; no reconciliation step |
| 4 | ODBC / direct SQL (read-only) | On-prem / H-CLOUD | Anything, ad hoc (incl. `bankpages`, `bankjurnalmatch`) | **Forbidden** by the vendor (writes must go through interfaces) | Network presence (port 1433, LAN-only), a `db_datareader` login | Free | Schema doc link was dead on 2026-11-26 |
| 5 | Report generator → Excel / BKMV uniform file | Both | Snapshot; the CPA variant includes bank-reconciliation numbers | — | Privileged user, interactive | Free | Manual, per company, per period |
| 6 | H-DOKKA (vendor + DOKKA partnership) | On-prem H-ERP documented (H-WEB unverified) | DOKKA UI shows the synced bank lines | Journal entries from captured documents (2025); **automatic bank-page sync via open banking** (8/26); expected batch → Masav payments (2026a) | DOKKA subscription; open-banking consent per bank; mapping each bank account to a Hashavshevet account key | Not public | Bank caps the number of manual syncs; daily/weekly/monthly schedule |
| 7 | HMATCH (vendor + BiZIBOX) | H-ERP (2025 edition) | — | "Downloading bank pages from all bank accounts automatically" | BiZIBOX subscription | Not public | Only a one-line mention found |

### Cited Findings
- WizCloud REST v2.0.0 endpoint list: session `GET /createSession/{key}/{db}` ("Once a day"); `jtransApi/tmpBatch|chkBatch|newBatch|issueBatch`; `IndexApi/importIndex`; `BankPagesApi/importBankPage`; `SortCodeApi/importSortCodes`; `TransTypesApi/importTransTypes`; `ExportDataApi/exportData`; `invApi/createDoc|getDoc|delDocument|issueDocument`; `docsApi/createRecipt|createInvRecipt`; `CompanyListToTokenApi/TokenCompanies`; `TriggersApi/setURL|deleteURL|updateURL|getURL`. The page lists no reconciliation/matching endpoint and states no rate, size or count limits. A separate "Field Limits" page exists (`/docs/field-limits`, not read). Swagger exists only for 1.0.0 — [WizCloud docs: REST API](https://docs.wizcloud.co.il/docs/rest-api)
- Auth, token issuance, External-report read model, journal-row fields and Triggers payload/signature are already documented in the prior note §2 — [WizCloud docs: Getting Started](https://docs.wizcloud.co.il/docs/getting-started); [WizCloud docs: Export Report Data](https://docs.wizcloud.co.il/docs/reportdata); [WizCloud docs: Import Journal](https://docs.wizcloud.co.il/docs/journal); [WizCloud docs: Triggers](https://docs.wizcloud.co.il/docs/triggers)
- WizCloud Triggers cover tables `stock`, `stockmoves`, `accounts`, `items`, `jurnaltrans`, `jurnaltransmoves`, `bankpages`, `receiptjurnalmatch`, `bankjurnalmatch` — [WizCloud docs: Triggers](https://docs.wizcloud.co.il/docs/triggers)
- The H-WEB guidebook's API chapter says the token is issued in "ניהול אסימוני הרשאות". It describes the API as an addition to the interfaces that worked in Hashavshevet for Windows, with the advantage of "two-way work in real time" — [H-WEB 2022 full guidebook PDF](https://downloads.h-erp.co.il/files/HWEB/H-WEB2022FullGuideBook.pdf) (2022 edition)
- H-Connect: relay `POST https://ws.wizground.com/api`. Plugins: HESHIN/IMOVEIN/KUPAIN/Movein/Itemin/Reports. Writes are saved as files and ingested only by Masofon2; reads go through `hrep` encrypted report definitions. Full details in the prior note §3 — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf) (2021)
- Masofon2 auto-import types include "חשבונות, פריטים, דפי בנק, שערי מט"ח, חשבונות פוטנציאליים, תנועות מלאי, תנועות קופה, תנועות הנהלת חשבונות" plus service, CRM, document headers, cost centres and more. For bank pages, the bank account key in Hashavshevet is entered in the definition. It runs from a generated batch file without opening the program and can be scheduled. The page mentions no reconciliation/matching step — [H-ERP: Masofon2](https://www.h-erp.co.il/masofon/)
- Vendor policy: reading via ODBC or report→Excel is allowed; direct writes by foreign software are forbidden; data must go through interfaces. Interfaces are free; consulting costs NIS 400 + VAT per hour — [H-ERP: support for software houses (print view)](https://h-erp.co.il/?page_id=1326&print=print); [H-ERP: support for software houses](https://www.h-erp.co.il/תמיכה-בבתי-תוכנה/)
- The 2025 edition's "H products" list names: HPROTECT (online alerts on customers at financial risk, with BDI); **"HMATCH להורדת דפי הבנק מכל חשבונות הבנק באופן אוטומטי בשיתוף BiZIBOX"**; and HMOBILE (dated 8/25) — [H-ERP: What's new in 2025 edition PDF](https://downloads.h-erp.co.il/files/improvements/HashERP2025.pdf)
- H-DOKKA is described as a Hashavshevet–Dokka collaboration that "allows automatic recording of journal entries in Hashavshevet for documents captured in Dokka". From the 2025 edition, each journal entry carries a "link to Dokka document" field, and the field was added to report generators — [H-ERP: What's new in 2025 edition PDF](https://downloads.h-erp.co.il/files/improvements/HashERP2025.pdf)
- Market claim of an AWS Marketplace H-ERP WEB listing (USD 2,750 registration; USD 310/month accounting) — see prior note §1 — [AWS Marketplace: H-ERP WEB](https://aws.amazon.com/marketplace/pp/prodview-hn7wcg4qsa2ik)

### Inferences
- For an external system, the only **live, two-way, vendor-blessed** channel is the WizCloud API, and only for clients on H-WEB. For on-prem clients the practical write path is "drop files + Masofon2" (or H-Connect, which ends in the same Masofon2 queue). The practical read path is a read-only SQL agent inside the network, or H-Connect reports.
- Every write channel stops at a staging boundary: a temporary batch (מנה זמנית) for journals, and the bank-pages table for bank lines. This maps directly onto an "AI proposes → human issues" workflow and onto the "no autonomy on irreversible actions" rule.

### Gaps
- No public price for H-Connect, H-DOKKA or HMATCH; no documented API rate limits for WizCloud.
- The WizCloud "Field Limits" page and the Swagger 1.0.0 file were not read.
- Whether H-DOKKA and HMATCH are offered on H-WEB as well as on on-prem H-ERP is not stated in the sources read.

---

## 2. Bank-statement import and bank reconciliation: what can be automated from an external system

### Takeaway
**Importing bank statements can be fully automated on both tracks.** In the cloud, use `BankPagesApi/importBankPage`, which has a balance guard. On-prem, write `Bankin.dat` + `Bankin.prm` and let Masofon2 import them unattended. Partner add-ons (H-DOKKA open banking, HMATCH/BiZIBOX) already do this as a product. **The reconciliation itself (the matching between bank-page lines and journal moves) has no documented external write path on any track.** It is a UI function, "התאמות בנק בהמלצת מחשב (אוטומטיות)", that a user launches and reviews. Matches are stored with a match number that external systems can read (WizCloud trigger on `bankjurnalmatch`, or ODBC on-prem) but not create. So an external system can feed the bank side, post the missing journal entries to a temporary batch, and monitor match status. A human still issues the batch and runs or approves the match.

### Cited Findings
**Cloud (H-WEB/WizCloud): bank-page import API**
- `BankPagesApi/importBankPage` (NodeJS `importBankPageRecords`), body `rows[]`. Required row fields: `AccountKey` (string ≤15, the bank account key), `CreditDebit` (Debit=1, Credit=0), `SuF` (amount, float). Optional: `Reference` (integer, default 0), `Details` (string ≤50), `DatF` (date). Responses: `statusCode` 200/500, `errors` "OK / Errors: … / No Permission" — [WizCloud docs: Bank statements](https://docs.wizcloud.co.il/docs/bankstatements/)
- Balance guard: `finalbalance[]` with `AccountKey` + `Balance`. If the submitted balance does not match the balance already in the company, "new transactions (for the incorrect account) will not be imported" — [WizCloud docs: Bank statements](https://docs.wizcloud.co.il/docs/bankstatements/)
- Documentation inconsistency: the field table says `DatF` is `dd-mm-yyyy`, but the example uses `31/10/2019` (dd/mm/yyyy). The example also sends numbers as strings, and places `finalbalance` at the top level beside `rows`, while the table lists it as a row field. Verify against the Swagger file or a sandbox before coding — [WizCloud docs: Bank statements](https://docs.wizcloud.co.il/docs/bankstatements/)
- The REST page lists **no** reconciliation/matching endpoint; the only bank endpoint is `importBankPage` — [WizCloud docs: REST API](https://docs.wizcloud.co.il/docs/rest-api)
- Match results are observable: Triggers fire on insert/update/delete in `bankpages` and `bankjurnalmatch` (and `receiptjurnalmatch`) — [WizCloud docs: Triggers](https://docs.wizcloud.co.il/docs/triggers)

**On-prem (H-ERP): Bankin file interface**
- There are two ways to load bank pages "for bank and credit-card reconciliation": manual typing, or automatic import of a bank file through an interface. The Hashavshevet-format interface uses two files, `Bankin.dat` (data; line 1 = record length, then fixed-width records) and `Bankin.prm` (field positions, "from to;" per field, `0 0` for omitted fields). Files go in the shared `Rep` folder or the `Hash7` program folder. Menu: כללי > ממשקים – יבוא נתוני הנה"ח ו-CRM > יבוא דפי בנק, with format "חשבשבת". The user enters the Hashavshevet bank account key. On success the file is renamed `BANKIN.BAK`. The guide's example data is from 2020 — [H-ERP: Bank pages in Hashavshevet format PDF](https://downloads.h-erp.co.il/files/mimshak/hashbank.pdf)
- Bankin fields (max length / type): אסמכתא reference (9, Long); תאריך date (10, dd/mm/yyyy); פרטים details (50, String); סכום חובה debit amount (9.2, Double); סכום זכות credit amount (9.2, Double); יתרה מצטברת running balance (9.2, Double) — [H-ERP: Bank pages in Hashavshevet format PDF](https://downloads.h-erp.co.il/files/mimshak/hashbank.pdf)
- "When you choose not to transfer a running balance, no check is performed that the current bank page continues the previously imported one", so the running balance is the on-prem continuity guard (the counterpart of the cloud `finalbalance`) — [H-ERP: Bank pages in Hashavshevet format PDF](https://downloads.h-erp.co.il/files/mimshak/hashbank.pdf)
- The import screen offers a bank / credit-card company list plus "חשבשבת". Some banks deliver one file; Leumi delivers a data file + parameter file. Choosing "חשבשבת" imports movements exported from another Hashavshevet user (customer/supplier) — [H-WEB 2022 full guidebook PDF](https://downloads.h-erp.co.il/files/HWEB/H-WEB2022FullGuideBook.pdf)
- Per-bank vendor PDFs exist (Leumi: `bankin.prm` must sit beside the main file, and the new version supports multi-account pages with skip/remap; Discount; Hapoalim and Zahav: the file is named "Hash7"). These were **seen only as search snippets**, not read in full — [H-ERP: Leumi PDF](https://downloads.h-erp.co.il/files/mimshak/leumi.pdf); [H-ERP: Discount PDF](https://downloads.h-erp.co.il/files/mimshak/discount.pdf)
- Masofon2 includes "דפי בנק" among its unattended import types (account key set in the definition) — [H-ERP: Masofon2](https://www.h-erp.co.il/masofon/)
- The H-Connect plugin list (HESHIN, IMOVEIN, KUPAIN, Movein, Itemin, Reports) contains no bank-pages plugin — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)

**The reconciliation engine (UI)**
- Menu "התאמות בנק וניתוח כרטיסים" contains: התאמות בנק בהמלצת מחשב (אוטומטיות) / קליטה וצפייה בדפי בנק / יבוא דפי בנק / התאמות בנק ידניות / מפוצלת / איתור ומחיקת התאמת בנק — [H-WEB 2022 full guidebook PDF](https://downloads.h-erp.co.il/files/HWEB/H-WEB2022FullGuideBook.pdf)
- Automatic-match parameters: account key; currency (journal moves carry ILS and FX amounts); which of the 3 journal reference fields to match against the bank page's single reference; priority field (reference/date/details; the default "automatic" chooses by data frequency); **allowed date difference in days** (beyond it, no match is recorded); value-date range (recommended: open start date so leftovers from the previous match are included; end date = last bank-page date) — [H-WEB 2022 full guidebook PDF](https://downloads.h-erp.co.il/files/HWEB/H-WEB2022FullGuideBook.pdf)
- Reference matching uses the **last 4 digits** of the chosen reference field. Details matching prefers rarer words, e.g. "July" in "July bill" vs "July payment". An optional second stage matches on **amounts only**, with a warning that it may produce wrong matches. Amount-only candidates are shown for the user to pick until the amount is completed — [H-WEB 2022 full guidebook PDF](https://downloads.h-erp.co.il/files/HWEB/H-WEB2022FullGuideBook.pdf)
- After "start match", the program shows **recommendations**. The user can save and exit, save and continue to amount-only, exit without saving, or delete marked matches. Wrong matches are reopened via "איתור ומחיקת התאמת בנק" — [H-WEB 2022 full guidebook PDF](https://downloads.h-erp.co.il/files/HWEB/H-WEB2022FullGuideBook.pdf)
- **Group mode**: the match can be run on all accounts within a sort-code range. In this mode the interactive pages (where the user chooses between alternatives) are **not shown**. They are shown only when the range contains a single account — [H-WEB 2022 full guidebook PDF](https://downloads.h-erp.co.il/files/HWEB/H-WEB2022FullGuideBook.pdf)
- Recording: each bank-page row has a "התאמה" (match) field into which the program writes the **match number**. Right-clicking it shows the match and allows correcting the linked book entry. Rows also carry a sequential movement number and a computed running balance — [H-WEB 2022 full guidebook PDF](https://downloads.h-erp.co.il/files/HWEB/H-WEB2022FullGuideBook.pdf)
- The same engine is used for credit-card, large-customer and large-supplier reconciliation: "import the data you want to match as if it were bank pages" — [H-WEB 2022 full guidebook PDF](https://downloads.h-erp.co.il/files/HWEB/H-WEB2022FullGuideBook.pdf)
- FX constraint: Hashavshevet for Windows is multi-year, so internal matches cannot be recorded in both ILS and FX on the same account card; the recommended workaround is exchange-rate differences by matches — [H-WEB 2022 full guidebook PDF](https://downloads.h-erp.co.il/files/HWEB/H-WEB2022FullGuideBook.pdf)
- The CPA-variant BKMV export includes "bank-reconciliation numbers and card-analysis matches of the transferred movements" (see prior note §6) — [H-ERP BKMV 2022 guide PDF](https://downloads.h-erp.co.il/files/QA/BKMV/BKMV2022.pdf)
- Vendor claim (CEO byline, co-branded "בשיתוף חשבשבת" content, 2024-04-01): the ERP includes AI-based tools such as reading documents into journal entries, automatic bank reconciliations (framed as fraud and error prevention), and flagging customers likely to pay late — [Calcalist (co-branded)](https://www.calcalist.co.il/smbc/article/rjbxcfdka) (OLD: 2024, marketing)

### Inferences
- **What can be automated end-to-end from outside:**
  1. Push bank lines (API or Bankin + Masofon2), with the balance guard on, so gaps and duplicates are rejected rather than silently imported.
  2. Compute the proposed matches and the missing entries (fees, interest, standing orders, card settlements) outside.
  3. Post the missing entries as a **temporary** journal batch (cloud `tmpBatch` without `issue`; on-prem MOVEIN to temp via Masofon2).
  4. A human issues the batch and runs the vendor's automatic match (group mode can cover many bank accounts in one launch).
  5. Read back `bankjurnalmatch`/`bankpages` (trigger or SQL) to confirm the residual unreconciled set equals what the external engine predicted. That is an independent check.
- Writing match numbers directly into `bankjurnalmatch` via SQL would violate the vendor's no-direct-write rule, and on the cloud there is no endpoint for it. Treat it as **not possible**.
- The engine's 4-digit reference matching and date tolerance mean the external system should put the bank reference into the same journal reference field (e.g. Ref1/אסמכתא) used in the match setup. That maximises auto-match yield.

### Gaps
- No documentation found for any command-line or scheduled trigger of the automatic reconciliation (on-prem or cloud). Neither confirmed nor ruled out.
- Whether H-Connect can carry bank pages (e.g. a generic plugin feeding a Masofon2 bank-pages definition) is not documented. It is an untested inference only.
- Exact table/column layout of `bankpages`/`bankjurnalmatch` on-prem was not verified (schema document 404 at the prior fetch).
- The 2022 H-WEB guidebook is the newest reconciliation documentation found. The 2025/2026 "what's new" documents contain no change to the matching engine, but a newer edition may differ.

---

## 3. Third-party connectors, and does Open Finance / Financy connect to Hashavshevet?

### Takeaway
**Open Finance/Financy does not list Hashavshevet** as a supported business system (12 systems; Hashavshevet, WizCloud and H-ERP are absent; no roadmap mention). Its only write is invoicing-document drafts, never journal entries or reconciliations. But the vendor's own August 2026 H-DOKKA guide uses **"אופן פיננס סנדבוקס" (Open Finance Sandbox)** as the example bank in its open-banking connection flow. That suggests DOKKA's licensed AIS layer may be Open Finance, which would make an **indirect Open Finance → DOKKA → Hashavshevet bank-pages** path. No vendor statement confirms it. Beyond H-DOKKA (bank pages + journal entries from documents) and HMATCH/BiZIBOX (bank pages), connectors push files (movein/heshin) or are read-only.

### Cited Findings
**Open Finance / Financy**
- Financy llms.txt lists accounting/invoicing integrations SUMIT, Priority, Rivhit, iCount, Morning, Invoice4U, Invoice Maven, AccountBook, Yesh Invoice and SAP Business One. Hashavshevet, חשבשבת, H-ERP and WizCloud do not appear — [Financy docs llms.txt](https://docs-financy.open-finance.ai/llms.txt)
- Business Systems API: 12 systems. Invoicing: Invoice4U, Morning, SUMIT, iCount, Invoice Maven, AccountBook, Yesh Invoice. ERP: Priority, Rivhit, SAP Business One. Card clearing: Pelecard, Cardcom. Drafts are writable only for Invoice4U, Morning, SUMIT, iCount and Invoice Maven, via `POST /integrations/{integrationId}/proposals` (credit notes, receipts, tax invoices, invoice-receipts, customers). A draft is issued only after user approval in Financy, and the API key cannot approve. The ledger route is read-only `GET`. No endpoints for journal entries or reconciliations; no Hashavshevet mention — [Financy: Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- The B2B docs (docs.open-finance.ai) llms.txt mentions no Hashavshevet or any accounting/ERP integration. The closest items are Salesforce OAuth2, financial reports, "send financial data by email" and "share financial report with an agent" — [Open Finance B2B docs llms.txt](https://docs.open-finance.ai/llms.txt)
- H-DOKKA open-banking guide (dated 8/26): "דוקה וחשבשבת מציגים יכולות חדשות בעזרת הבנקאות הפתוחה — ניתן כעת לסנכרן אוטומטית את תנועות הבנקים אל חשבשבת בעזרת H-DOKKA". In the connection walkthrough the example bank is "(בדוגמה להלן אופן פיננס סנדבוקס)" — [H-ERP: H-DOKKA open banking guide PDF](https://downloads.h-erp.co.il/Files/HDokka/HDOKKAOB.pdf)

**H-DOKKA open banking (vendor-hosted, 8/26)**
- Flow: the business first obtains open-banking consent at each bank ("each bank has slightly different procedures"). A DOKKA admin then goes to Settings > דפי בנק > בנקאות פתוחה חיבורים > add connection. The signatory path asks for business/private, ID/passport number of the connecting user, company number, bank/card company, and sharing period (12 months default; 3 or 6 optional) — [H-ERP: H-DOKKA open banking guide PDF](https://downloads.h-erp.co.il/Files/HDokka/HDOKKAOB.pdf)
- Representative path: "לא, עלי להעביר את הבקשה" is "for representatives who are not signatories". The request goes to the signatory by e-mail or WhatsApp (valid 24h); status changes from "המתנה לחיבור" to "פעיל" after approval — [H-ERP: H-DOKKA open banking guide PDF](https://downloads.h-erp.co.il/Files/HDokka/HDOKKAOB.pdf)
- Mapping: each connected bank account is mapped to a Hashavshevet account card whose main account is "בנקים" ("קוד חשבון במערכת הנהלת חשבונות") — [H-ERP: H-DOKKA open banking guide PDF](https://downloads.h-erp.co.il/Files/HDokka/HDOKKAOB.pdf)
- Sync: scheduled daily, weekly (Sundays) or monthly (1st), at a chosen hour. "At the set times the system syncs the data with the banks and updates the bank pages in Hashavshevet accordingly". Manual sync is a permission, and "the bank limits the number of manual syncs". Imported lines appear under הנהלת חשבונות > התאמות וניתוח כרטיסים > קליטת דפי בנק — [H-ERP: H-DOKKA open banking guide PDF](https://downloads.h-erp.co.il/Files/HDokka/HDOKKAOB.pdf)
- Only licensed, regulator-compliant entities may access the business's bank data; access can be time-limited and revoked at any time — [H-ERP: H-DOKKA open banking guide PDF](https://downloads.h-erp.co.il/Files/HDokka/HDOKKAOB.pdf)
- DOKKA users: admin, bookkeeper and basic roles. The first admin is created only by DOKKA's team. Bookkeepers can be restricted from capturing documents or editing transactions — [H-ERP: H-DOKKA users guide PDF](https://downloads.h-erp.co.il/files/hdokka/HDokka_Users.pdf)
- 2026a edition: "customers who capture supplier invoices into Hashavshevet via H-Dokka to an expected batch (מנה צפויה) can now produce Masav payments based on the expected movements captured from Dokka" — [H-ERP: What's new in 2026a PDF](https://downloads.h-erp.co.il/files/improvements/HashERP2026.pdf)
- DOKKA's own support index has a Hashavshevet section with 0 public articles (prior note §4) — [DOKKA support portal](https://support.dokka.com)

**Other connectors**
- HMATCH: automatic bank-page download from all bank accounts, in partnership with BiZIBOX (2025 edition list of H products) — [H-ERP: What's new in 2025 edition PDF](https://downloads.h-erp.co.il/files/improvements/HashERP2025.pdf)
- BiZIBOX for accountants: "imports them into the accounting software at the touch of a button", "via an interface" (format unspecified). It "examines open and unreconciled transactions" and tracks missing invoices. It is view-only towards the bank ("transactions are not enabled"). Hashavshevet is not named on the page, no price is listed, and Hebrew only — [bizibox: for accountants](https://bizibox.biz/en/accountants)
- Morning (Green Invoice) exports income to Hashavshevet as a ZIP with movein (doc + prm, flexible-parameter method), movein.dat (detailed method) and heshin files. It needs the account-key report and journal/account indexes from the CPA. **Seen as a search-result summary, page not fetched** — [Morning help: connect to H-ERP](https://www.greeninvoice.co.il/help-center/connect-to-h-erp)
- File-push pattern used by other vendors (SAP B1 MOVEIN.DAT/PRM, caspit MOVEIN spec, Leumi .prm beside .dat); Datarails tile; Apideck "on our radar"; open-source ODBC toolkit and `@accounter/hashavshevet-mesh` — see prior note §4 — [SAP Help: B1 export](https://help.sap.com/saphelp_sbo900/helpdata/en/45/06da06d8696c30e10000000a114a6b/content.htm); [Apideck Hashavshevet page](https://www.apideck.com/accounting-software/hashavshevet.md)

### Inferences
- The "Open Finance Sandbox" example in a vendor-authored August 2026 guide is reasonable evidence that DOKKA integrated with Open Finance's AIS sandbox. **Unconfirmed**: a DOKKA–Open Finance relationship was searched for directly and nothing was found. If true, a firm already on H-DOKKA gets Open-Finance-sourced bank pages in Hashavshevet without Rezef writing anything. Rezef's role would then be reading and reconciling, not feeding.
- No connector found posts **reconciliation matches** into Hashavshevet. They all stop at bank pages (H-DOKKA, HMATCH) or journal entries/temporary batches (H-DOKKA documents, movein exporters).
- **One feed per bank account**: if H-DOKKA or HMATCH already syncs an account's bank pages, a second feed from an external system (API or Bankin) would double-import. The `finalbalance`/running-balance guard may catch it, but only if the balance is sent. Discovery must record, per bank account, which feed is live.

### Gaps
- No public statement from DOKKA, Hashavshevet or Open Finance confirming that Open Finance is DOKKA's AIS provider.
- HMATCH: only a one-line mention. Delivery method (Bankin file vs. API), edition support and pricing are unknown.
- H-DOKKA pricing, and whether it works with H-WEB or only with on-prem H-ERP, is not stated.
- No public technical documentation found for Yomanai, FinBot, Panorama or other bank-reconciliation add-ons connecting to Hashavshevet (unchanged from the prior note).

---

## 4. Uniform file (BKMV) and 2025–2026 Hashavshevet changes

### Takeaway
The uniform file (INI.TXT + BKMVDATA.TXT, spec 1.31) remains the vendor-neutral, per-company snapshot and reconciliation source; layout details are in the prior note §6. The 2025 and 2026a editions added representative-oriented tax transmission (advance-tax payments via API, direct PCN874 transmission and VAT payment), H-DOKKA document→journal links and expected-batch→Masav, and HMATCH bank pages. **No new public cloud API version, MCP server, or AI-agent interface for Hashavshevet was found.**

### Cited Findings
- Uniform file spec 1.31 and the Hashavshevet BKMV export, including the CPA variant "ייצוא לרו"ח – הנה"ח בלבד" with GL-only B100/B110 and bank-reconciliation numbers — see prior note §6 — [ITA uniform format spec v1.31 PDF](https://www.gov.il/BlobFolder/service/registration-software-designed-managing-computerized-accounting-system/he/Service_Pages_Income_tax_horaot-131.pdf); [H-ERP BKMV 2022 guide PDF](https://downloads.h-erp.co.il/files/QA/BKMV/BKMV2022.pdf)
- 2025 edition (8/25): transmission of advance-tax reports for representatives directly to SHAAM "באמצעות API" with online payment; system details (SQL version, OS) in the database screen; "H products" list (HPROTECT/BDI, HMATCH/BiZIBOX, HMOBILE); H-DOKKA journal entries carry a Dokka document link; VAT-account matching from previous PCN874 runs; mirror-text handling in all interfaces; ODBC option for service-transaction import; document import to temp based on a base document — [H-ERP: What's new in 2025 edition PDF](https://downloads.h-erp.co.il/files/improvements/HashERP2025.pdf)
- 2026a edition: new "מספר מייצג" (9-char representative number) company field and a "הגדרות למייצגים" window; "תשלום דו"ח מע"מ" (actual payment to the Tax Authority, Pcn874 or regular), with an optional journal entry (bank vs. VAT clearing) at transmission; **direct transmission of PCN874 from Hashavshevet to the Tax Authority**, requiring a Tax Authority token (optional; manual reporting remains); H-DOKKA expected batch → Masav payments; supplier-payments report (cheques + Masav) — [H-ERP: What's new in 2026a PDF](https://downloads.h-erp.co.il/files/improvements/HashERP2026.pdf)
- The 2026 update notice (SP2.1) links to backup guidance and a separate "what's new" file; no API/DOKKA/AI content was readable in it — [H-ERP 2026 SP2.1 update PDF](https://downloads.h-erp.co.il/files/general/Up2026SP2.1.pdf)
- WizCloud docs still show REST "Latest (2.0.0)", with Swagger only for 1.0.0 — [WizCloud docs: REST API](https://docs.wizcloud.co.il/docs/rest-api)

### Inferences
- The vendor's 2025–2026 direction is **in-product automation for representatives**: tax transmission and payment, document capture via DOKKA, bank feeds via partners. It is not opening new external APIs. An external CFO layer should expect Hashavshevet itself to transmit VAT and own the bank feed at many firms. The external layer's value is review, verification and proposals, not transport.
- Because Hashavshevet can now transmit PCN874 and pay VAT itself, irreversible actions sit inside Hashavshevet under the firm's own users. That is consistent with keeping any external system read/propose-only.

### Gaps
- The 2025 SP3 delta document (`HashERP2025-SP3.pdf`) and the 2026 SP2.x deltas were not read.
- No source found on any Hashavshevet MCP server, LLM agent API, or 2026 change to the WizCloud API. Absence of evidence, not confirmed absence.

---

## 5. Recommended architecture for an accounting firm running Hashavshevet (read path, write path, what stays manual)

### Takeaway
Read through the least-privileged live channel available per client. On-prem: a read-only SQL agent inside the network, or H-Connect reports. H-WEB: External reports + Triggers. BKMV serves as an independent cross-check. Write only to staging: temporary journal batches, and bank pages only where no partner feed exists. Keep batch issuance, running and approving the reconciliation match, VAT transmission and payments manual inside Hashavshevet.

### Cited Findings
- Write staging exists on both tracks: cloud `tmpBatch` → `chkBatch` → `issueBatch` (issue only if no errors); on-prem MOVEIN records land in a batch in the temporary store — [WizCloud docs: Import Journal](https://docs.wizcloud.co.il/docs/journal); [H-ERP: MOVEIN journal import](https://www.h-erp.co.il/%D7%AA%D7%9E%D7%99%D7%9B%D7%94-%D7%91%D7%91%D7%AA%D7%99-%D7%AA%D7%95%D7%9B%D7%A0%D7%94/movein/)
- Masofon2 is the on-prem gatekeeper for all imports (including H-Connect writes) and logs errors to `.err` files — [H-ERP: Masofon2](https://www.h-erp.co.il/masofon/); [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- Bank-page import guards: cloud `finalbalance`; on-prem running balance (without it, no continuity check) — [WizCloud docs: Bank statements](https://docs.wizcloud.co.il/docs/bankstatements/); [H-ERP: Bank pages in Hashavshevet format PDF](https://downloads.h-erp.co.il/files/mimshak/hashbank.pdf)
- Reconciliation runs as reviewed recommendations in the UI and writes a match number on bank-page rows — [H-WEB 2022 full guidebook PDF](https://downloads.h-erp.co.il/files/HWEB/H-WEB2022FullGuideBook.pdf)
- Match/bank tables are observable via Triggers (`bankpages`, `bankjurnalmatch`) — [WizCloud docs: Triggers](https://docs.wizcloud.co.il/docs/triggers)
- Direct writes by foreign software are forbidden; ODBC read is allowed — [H-ERP: support for software houses (print view)](https://h-erp.co.il/?page_id=1326&print=print)

### Inferences (recommended design)
- **Discovery per client file**:
  1. Edition (on-prem / H-CLOUD / H-WEB) and version.
  2. Which bank-page feed is live per bank account (H-DOKKA open banking, HMATCH/BiZIBOX, manual Bankin, none).
  3. Whether Masofon2 / H-Connect is installed and who owns it.
  4. Which journal reference field the firm uses in its automatic-match setup.
  5. Who holds super-user rights for token issuance.
- **Read path**:
  - H-WEB: a fixed set of External reports (accounts, trial balance, journal moves by date, bank pages, open bank-match items) + Triggers on `jurnaltrans(moves)`, `bankpages`, `bankjurnalmatch` for incremental sync.
  - On-prem: an outbound-only read-only SQL agent (preferred for ad-hoc queries), or H-Connect `reports` where no agent is allowed.
  - All clients: periodic BKMV import as the independent reconciliation check (B110 vs. computed trial balance).
- **Bank side**: if a partner feed exists, do **not** feed bank pages; read them. If none exists, feed Open Finance (or bank-file) lines via `importBankPage` with `finalbalance` (cloud) or Bankin.dat/.prm with running balance + Masofon2 (on-prem). One source per account.
- **Proposals**: the external engine matches bank lines to journal moves outside Hashavshevet. Unexplained bank lines (fees, interest, standing orders, card settlements, unrecorded receipts) become **proposed journal entries**. Ambiguous ones go to a decision queue, not a guess.
- **Write path**:
  1. Approved proposals → temporary batch (cloud `tmpBatch` + `chkBatch`, never `issue`; on-prem MOVEIN file → Masofon2 to temp).
  2. A bookkeeper reviews and issues the batch in Hashavshevet.
  3. The bookkeeper runs "התאמות בנק בהמלצת מחשב" (group mode across bank sort codes where appropriate) and approves the recommendations.
  4. The external system reads `bankjurnalmatch`/`bankpages` back and verifies that the residual unmatched set equals its prediction (independent check). Mismatches are flagged.
- **Must stay manual**: issuing batches (permanent posting); running and approving reconciliation matches and deleting wrong matches; VAT/PCN874 transmission and VAT/advance payments (now in-product in 2026a); Masav payment files; granting tokens, H-Connect registrations and open-banking consents (signatory action at the bank).
- **Not possible / not allowed**: writing match numbers or posting directly via SQL; issuing reconciliations via API (no endpoint).

### Gaps
- No measured latency or throughput for importBankPage, Masofon2 cycles or H-DOKKA sync; must be measured in a pilot.
- Whether the firm's support contract tolerates an external read agent, and the commercial terms of H-Connect / H-DOKKA / HMATCH, must be obtained from the vendor (contact routes in prior note §7).
- Whether an External report `datafile` can be reused across companies (important for many-client firms) is still undocumented (prior note §2).
