# Hashavshevet (חשבשבת / H-ERP / H-WEB-WizCloud) — how an external system can read and write its data (state as of 2026-11-26)

Research method note: all findings below come from pages fetched on 2026-11-26. Vendor PDFs were read directly (H-Connect API booklet, BKMV 2022 guide, hardware requirements sheet, ITA uniform-format spec 1.31). Where a page could not be fetched (404 / login wall) this is stated. "Vendor claim" marks marketing statements; "documented" marks technical documentation.

Naming map used throughout (verified from vendor pages):
- **חשבשבת חלונות / H-ERP** = the on-prem Windows client-server product on MS SQL Server.
- **H-CLOUD** = the same Windows product hosted in a server farm (RDP/terminal), not a different data model.
- **H-WEB = "חשבשבת בענן" = WizCloud** = the browser SaaS product; its developer docs live at docs.wizcloud.co.il and its help pages are H-ERP-branded.
- **H-Connect** = the vendor's API add-on for the on-prem Windows product (relay through a vendor server).

---

## 1. Product landscape: editions, what large accounting firms run, and how client companies are organised

### Takeaway
There are two technically different targets: on-prem H-ERP (MS SQL Server, one installation holding many company databases, reachable only inside the firm's network or via the vendor's H-Connect relay) and H-WEB/WizCloud (SaaS, one "wizdb…" database per company, official REST API). I found no public source stating which edition large accounting firms run, nor any dedicated "accounting-office edition"; this must be asked of the firm directly.

### Cited Findings
- On-prem H-ERP runs on MS SQL Server installed at the customer; installation is on a local machine/server "or a server in the cloud" (documented, H-Connect booklet p.2: "תוכנת חשבשבת עובדת עם שרת MS SQL server המותקן אצל הלקוח") — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- Each installation holds many databases, and an unlimited number of companies can be opened per installation; a company is identified by its English file name in the "ספריית החברות" screen (documented, booklet p.2 diagram text "לכל התקנה מספר רב של בסיסי נתונים" and p.3 "בכל התקנת חשבשבת ניתן לפתוח מספר לא מוגבל של חברות") — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- Current on-prem server requirements: Windows Server 2019+, MS SQL Server 2019 or newer, Hebrew collation CI_AS, 32–64 GB RAM, port 1433 must be open on the server for stations, terminal server needs a separate dedicated server, >25 stations requires infrastructure consultation; workstations Windows 11+ (documented) — [H-ERP hardware/software requirements PDF](https://downloads.h-erp.co.il/files/General/HashERPNetwork.pdf)
- H-CLOUD is described as running the Windows H-ERP software in a server farm with automatic backup and remote access; stations connect via RDP, recommended over a business line such as IPVPN (documented/vendor) — [H-ERP hardware/software requirements PDF](https://downloads.h-erp.co.il/files/General/HashERPNetwork.pdf)
- H-WEB is described by the vendor as the full web version of Hashavshevet for browser/mobile/tablet; an H-MOBILE app also exists (vendor claim) — [H-ERP English H-WEB page](https://h-erp.co.il/h-erp-eng/)
- In WizCloud the database name of a company starts with "wizdb" and is found by hovering over the company in the company list; the API's company listing returns `Company_File_Name` values such as `wizdb555n1`, `wizdb555n2` — i.e. one database per company (documented) — [WizCloud docs: Connecting](https://docs.wizcloud.co.il/docs/connecting-to-wizcloud); [WizCloud docs: Export Companies List](https://docs.wizcloud.co.il/docs/companies)
- The WizCloud API token help page is H-ERP-branded (links to h-erp.co.il, phone 03-5631919, LinkedIn slug "hashavshevet-wizsoft") and says the API "complements the existing interfaces in H-ERP" — confirming WizCloud = Hashavshevet's cloud product — [WizCloud help: API token](https://home.wizcloud.co.il/help/apidocument/)
- The uniform-file export tool is titled "חשבשבת ERP / WEB - יצוא קבצים במבנה אחיד גרסה 7.30", i.e. the same export exists for both the Windows and the web product — [H-ERP BKMV 2022 guide PDF](https://downloads.h-erp.co.il/files/QA/BKMV/BKMV2022.pdf)
- Vendor documents refer to yearly editions (2025 edition, 2026 edition with service packs, e.g. "2026 SP2.1") — [H-ERP 2026 SP2.1 update PDF](https://downloads.h-erp.co.il/files/general/Up2026SP2.1.pdf); [H-ERP 2025 improvements PDF](https://downloads.h-erp.co.il/files/improvements/HashERP2025.pdf)
- Market size claim: "Leading Israeli accounting software (50K+ customers)" (third-party marketing page, unverified figure) — [Apideck Hashavshevet page](https://www.apideck.com/accounting-software/hashavshevet.md)
- AWS Marketplace listing "H-ERP WEB" by seller Hashavshevet Ltd.: SaaS, "not deployed on AWS", registration fee USD 2,750, Accounting USD 310/month and Inventory USD 390/month each including 10K transactions; vendor claims compliance "including Sarbanes Oxley and GDPR"; hosting region / data residency not stated (vendor listing, undated, ©2012-2026) — [AWS Marketplace: H-ERP WEB](https://aws.amazon.com/marketplace/pp/prodview-hn7wcg4qsa2ik)

### Inferences
- On-prem: company = separate SQL Server database inside one SQL instance (supported by the "many databases per installation" statement, the company "file name" identifier, and the restore guide that creates a company via MS SQL tools). A firm with hundreds of client files therefore has hundreds of databases on one or a few SQL instances — convenient for an on-prem read agent (one connection, `USE <company_db>` per query), but schema versions may differ between companies not yet upgraded.
- A large firm doing bookkeeping/audit for many clients most plausibly runs on-prem H-ERP (possibly on terminal servers or H-CLOUD) for its own-managed files, while some clients run their own Hashavshevet (on-prem or H-WEB) and only hand over a BKMV/"export to CPA" file. Both situations must be supported; this is an inference, not a sourced fact.
- "Wizsoft" as the developer name: the only evidence found in this session is the LinkedIn slug "hashavshevet-wizsoft" and vendor domains wizcloud.co.il / wizground.com. The corporate relationship (Wizsoft → Hashavshevet Ltd. / H-ERP brand) was not confirmed from a primary source.

### Gaps
- No source found for which edition large / Big-4-class Israeli accounting firms actually run, how many companies they hold, or whether a dedicated "חשבשבת לרואי חשבון" edition or multi-company office licence exists. Searches returned nothing specific. Must be obtained from the firm's IT in discovery.
- Israeli list prices for on-prem licences, per-station/per-company fees, and H-WEB NIS pricing were not found (only the USD AWS listing).
- Whether older MDB/Access-backend installations still exist in the field in 2026 was not verified; current vendor requirements mention only MS SQL Server 2019+.
- The on-prem restore guide (hsrestore.pdf) was seen only as a search snippet, not read in full.

---

## 2. WizCloud (H-WEB / חשבשבת בענן) REST API

### Takeaway
An official, publicly documented REST API exists (docs.wizcloud.co.il, version 2.0.0, plus Swagger 1.0.0 and a NodeJS package). Auth is a per-user token issued by the company's super-user, exchanged daily for a 24-hour session token. Writes are rich (journal batches, index/accounts, documents, receipts, bank pages). Reads are NOT free-form: every read is the execution of a report pre-designed in the WizCloud report planner and issued "External", parametrised at call time — plus change-webhooks ("Triggers") on core tables. No rate limits or API pricing are documented.

### Cited Findings
- Base URL pattern `https://{WizcloudApiServer}/{apiPath}`; example server `lb1.wizcloud.co.il`; three connection values: `WizcloudApiServer`, `WizcloudApiPrivateKey` (token), `WizcloudApiDBName` (starts with "wizdb") — [WizCloud docs: Getting Started](https://docs.wizcloud.co.il/docs/getting-started); [WizCloud docs: Connecting](https://docs.wizcloud.co.il/docs/connecting-to-wizcloud)
- Auth flow: `GET https://{WizcloudApiServer}/createSession/{WizcloudApiPrivateKey}/{WizcloudApiDBName}` returns `wizAuthToken`, sent in the Authorization header of subsequent requests; the token expires after 24 hours; the REST page says call it "once a day" — [WizCloud docs: Getting Started](https://docs.wizcloud.co.il/docs/getting-started); [WizCloud docs: REST API](https://docs.wizcloud.co.il/docs/rest-api)
- Token issuance: the third party must be created as a user of the company (the docs speak of the user's Gmail account being listed as a company user), given appropriate permissions, and only a super-user ("משתמש על") can generate the token in the "ניהול אסימוני הרשאות" window; each user's token is unique and issued once — [WizCloud help: API token](https://home.wizcloud.co.il/help/apidocument/); [WizCloud docs: Connecting](https://docs.wizcloud.co.il/docs/connecting-to-wizcloud)
- Login hosts listed: lb-login.wizcloud.co.il (Google login and Microsoft SSO) — [WizCloud help: API token](https://home.wizcloud.co.il/help/apidocument/)
- One token can span several companies: `CompanyListToTokenApi/TokenCompanies` returns for the token each `Company_File_Name` (DB name), `Company_Name`, `Comp_Vatnum` — [WizCloud docs: Export Companies List](https://docs.wizcloud.co.il/docs/companies)
- Endpoint list on the REST page (v2.0.0, all POST except createSession; as summarised from the page — verify against Swagger before coding): `jtransApi/tmpBatch`, `jtransApi/chkBatch`, `jtransApi/newBatch`, `jtransApi/issueBatch`, `IndexApi/importIndex`, `BankPagesApi/importBankPage`, `SortCodeApi/importSortCodes`, `TransTypesApi/importTransTypes`, `ExportDataApi/exportData`, `invApi/createDoc`, `invApi/getDoc`, `invApi/delDocument`, `invApi/issueDocument`, `docsApi/createRecipt`, `docsApi/createInvRecipt`, `CompanyListToTokenApi/TokenCompanies`, `TriggersApi/setURL|deleteURL|updateURL|getURL` — [WizCloud docs: REST API](https://docs.wizcloud.co.il/docs/rest-api)
- Stated import scope: journal transactions, item records, account records, documents (invoices, delivery notes, orders, quotations…), bank statements, sort codes, transaction types; stated export scope: "any data in the database" via a report designed in the report designer, output JSON — [WizCloud docs: Intro](https://docs.wizcloud.co.il/docs/intro)
- READ mechanism: `ExportDataApi/exportData` takes `datafile` (an encrypted string identifying the report structure) and optional `parameters` (objects with `p_name`, `id`, `type`, `name`, `defVal`, `opName`, `opOrigin`); the report is designed in the WizCloud Report Planner and issued with the "External" option, which generates a text file containing `datafile`/`parameters`; at call time only `defVal` is changed (e.g. replace sentinels -999999999/999999999 with range bounds); `?target=pdf` returns PDF; response has `statusCode` 200/500, `repdata`, and errors "Params not found or not match" / "Data not found" / "No Permission" — [WizCloud docs: Export Report Data](https://docs.wizcloud.co.il/docs/reportdata)
- WRITE — journal: `tmpBatch` inserts rows into a new/existing temporary batch (flags `insertolastb`, `batchNo`, `check`, `issue`); `chkBatch` validates; `issueBatch` moves the batch to permanent storage only if no errors; row fields include `TransDebID`, `TransCredID` (max 15), `Description` (250), `Referance`/`Ref2`/`Ref3`, `TransType` (3), `CurrencyCode`, `CostCode`, `ValueDate`/`DueDate`/`DatF3` (dd/mm/yyyy), `SuF`, `SuFDlr`, `Branch`, `Osek874`, `TaxApiNumber`, `PdfFileUrl`, plus `moves[]` with `AccountKey`, `DebitCredit` (Debit=1, Credit=0), `Suf`, `SufDlr`; no max rows per request is stated — [WizCloud docs: Import Journal](https://docs.wizcloud.co.il/docs/journal)
- Import sub-pages: Journal, Indexes, Extra Data Names, Extra Data, Documents, CRM Records, Company Definition, Sort Codes, Trans Types, Bank Statements, Files — [WizCloud docs: Import Journal](https://docs.wizcloud.co.il/docs/journal)
- Triggers (webhooks): notify a registered URL on insert/update/delete in tables `stock`, `stockmoves`, `accounts`, `items`, `jurnaltrans`, `jurnaltransmoves`, `bankpages`, `receiptjurnalmatch`, `bankjurnalmatch`; payload has base64 `data`, `table`, `db_name`, `company_info` (`private_company`, `company_vatnum`), `fields_changed`, `date_time`, `action`, `origin`, `user`, and `signature` = MD5(`data` + token); temporary stock documents do not fire; no retry/delivery guarantees documented — [WizCloud docs: Triggers](https://docs.wizcloud.co.il/docs/triggers)
- "Export Billing" (`/billingApi/getAllConid|getNowConid|getLateConid`) returns a customer's billing-contract connections and payment delays (a feature of the product's billing module), NOT API usage metering — [WizCloud docs: Export Billing](https://docs.wizcloud.co.il/docs/billing)
- Versions: docs "Latest (2.0.0)" and "1.0.0"; Swagger for 1.0.0 at app.swaggerhub.com/apis-docs/Wizcloud/Api/1.0.0 — [WizCloud docs: Getting Started](https://docs.wizcloud.co.il/docs/getting-started)
- Vendor positioning: the API gives third parties bidirectional, real-time export/import subject to permissions — [WizCloud help: API token](https://home.wizcloud.co.il/help/apidocument/)
- Third-party wrappers exist: an npm package `@accounter/hashavshevet-mesh` (GraphQL mesh over the Hashavshevet API, alpha builds published through 2026) and a Make.com app "H-Web by Callbox" — [npm: @accounter/hashavshevet-mesh](https://www.npmjs.com/package/@accounter/hashavshevet-mesh); [Make: H-Web by Callbox](https://apps.make.com/hweb-d6plxn)

### Inferences
- For a "query on demand" CFO layer on H-WEB clients, the practical design is: define a small canonical report set once (chart of accounts/index, trial balance, journal moves by date range, account card/כרטסת, open items, bank pages), issue each as "External", store the `datafile` strings, and call `exportData` with date/account parameters. Ad-hoc queries are not possible without a pre-built report.
- Triggers on `jurnaltrans`/`jurnaltransmoves`/`accounts` allow cache invalidation or incremental sync without polling — useful to keep API calls low.
- Because the token is tied to a named user with permissions, the firm can scope the external system to read-only by giving that user report-only permissions (the docs mention "No Permission" errors but do not enumerate permission types).
- The table names exposed in Triggers (`jurnaltrans`, `jurnaltransmoves`, `accounts`, `items`, `stock`, `stockmoves`) match the on-prem table names found elsewhere, suggesting the cloud and Windows products share a schema lineage.

### Gaps
- No documented rate limits, quotas, payload-size limits, pagination, or SLA. Unknown how large a `repdata` response may be.
- No documented price for API access or any "API module" fee for H-WEB; not confirmed whether API is included in every H-WEB subscription.
- Whether a report `datafile` string issued in one company can be reused against another company's DB (critical for a firm with many clients) is not documented.
- Whether tokens can be restricted to read-only and what the permission matrix is — not documented on the fetched pages.
- HTTP verb for some endpoints, error-code catalogue, and exact header format were not shown on the fetched pages; the Swagger file was not fetched.
- README of `@accounter/hashavshevet-mesh` could not be read (unpkg returned only a version listing), so its exact operation list is unverified.

---

## 3. On-prem Hashavshevet: direct SQL/ODBC, schema, file interfaces, report generator, H-Connect API, and what the vendor permits

### Takeaway
The vendor officially permits third parties to READ on-prem data directly via ODBC (or via report→Excel) and publishes a table/field description, but explicitly forbids direct WRITES: all writes must go through its import interfaces (text/ODBC/Excel files run by the "Masofon2" auto-import tool, or the H-Connect API which itself only feeds Masofon2). A vendor API for on-prem (H-Connect) exists since version 2020 SP5: it is a relay through a vendor cloud server with signed requests, and its read path is again "run a pre-built report-generator report".

### Cited Findings
**Direct read / write policy**
- Reading: "data can be read directly through ODBC, or by producing a report in Hashavshevet and saving it to Excel"; table and field descriptions are linked from the page — [H-ERP: support for software houses (print view)](https://h-erp.co.il/?page_id=1326&print=print)
- Writing: direct updates by foreign software are prohibited; reasoning given is the Tax Authority bookkeeping rules — "כל תוכנת ERP אחראית לעדכון הנתונים שלה"; data must be sent through interfaces which Hashavshevet opens, checks and applies — [H-ERP: support for software houses (print view)](https://h-erp.co.il/?page_id=1326&print=print)
- Database engine MS SQL Server with "hundreds" of tables — [H-ERP: support for software houses (print view)](https://h-erp.co.il/?page_id=1326&print=print)
- Interfaces are free to use; a free demo version with a sample company exists; paid interface-writing support is NIS 400 + VAT per hour (or part), paid in advance — [H-ERP: support for software houses](https://www.h-erp.co.il/תמיכה-בבתי-תוכנה/)

**Schema**
- Table names confirmed from primary/near-primary sources: `jurnaltrans`, `jurnaltransmoves`, `accounts`, `items`, `stock`, `stockmoves`, `bankpages`, `receiptjurnalmatch`, `bankjurnalmatch` (WizCloud trigger table list) — [WizCloud docs: Triggers](https://docs.wizcloud.co.il/docs/triggers)
- A 2006 Hebrew SQL Server forum thread queries `<db>.dbo.JURNALTRANSMOVES` with columns `ACCOUNTKEY`, `SUF`, `DEBITCREDIT` (bit), `DueDate`, summing `SUF * CASE DEBITCREDIT WHEN 0 THEN 1 ELSE -1 END` grouped by account (OLD: 2006; column types may have changed) — [Google Groups: microsoft.public.il.hebrew.sqlserver](https://groups.google.com/g/microsoft.public.il.hebrew.sqlserver/c/6aWDuUSRPy4)
- The official schema page "מבנה מסד נתונים חשבשבת H-ERP" and a PDF "NewDB2019C.pdf" appear in search results (snippet: JurnalTrans = journal-entry headers, JurnalTransMoves = journal movements joined by TransID; Stock header ↔ StockMoves via StockID; items via ItemKey) but BOTH returned 404/redirect-to-404 when fetched on 2026-11-26 — treat names/joins as likely-correct but unverified first-hand — [H-ERP schema page (404 at fetch time)](https://www.h-erp.co.il/%D7%AA%D7%9E%D7%99%D7%9B%D7%94-%D7%91%D7%91%D7%AA%D7%99-%D7%AA%D7%95%D7%9B%D7%A0%D7%94/has_database/); [NewDB2019C.pdf (redirected to 404)](https://downloads.h-erp.co.il/files/HasDB/NewDB2019C.pdf)
- A public open-source toolkit for Hashavshevet analytics connects with Microsoft ODBC Driver 17/18 for SQL Server, recommends a dedicated SQL user with `db_datareader` only and SELECT-only queries, runs schema discovery and a manual table mapping, and notes the code must run on a machine inside the network because cloud tools cannot reach the server; it has a fallback path based on "H-BI" CSV/XLSX exports (early-stage repo, no releases) — [GitHub: Hashavshevet extraction toolkit](https://github.com/kahilaasi-del/-)

**File interfaces (import)**
- Interface families published for software houses: account cards, items, price lists, serial items, product trees, journal entries, sales/purchase documents, receipts/cash, bank statements (incl. credit-card files), exchange rates, CRM activities, scanned-document links; delivered as ASCII files or an ODBC update interface (also from Excel/XML), with optional automatic run — [H-ERP: support for software houses](https://www.h-erp.co.il/תמיכה-בבתי-תוכנה/)
- Journal interface MOVEIN: data file `MOVEIN.DOC` + parameter file `MOVEIN.PRM` (line 1 = record length, lines 2–35 = field positions); fields include transaction-type code (3), reference 1/2/3 (9), reference date, value date, cost centre (8), currency (5), details (250), debit account 1/2 and credit account 1/2 (15 each), ILS and FX amounts, quantity, branch, business ID number (9), allocation number (250); records land in a batch (מנה) in the temporary store; rules: balanced debit/credit, dates within the company's date range, account-key length must match numeric index definition — [H-ERP: MOVEIN journal import](https://www.h-erp.co.il/%D7%AA%D7%9E%D7%99%D7%9B%D7%94-%D7%91%D7%91%D7%AA%D7%99-%D7%AA%D7%95%D7%9B%D7%A0%D7%94/movein/)
- H-Connect plugin names mirror the file interfaces: `HESHIN` (accounts), `IMOVEIN` (documents), `KUPAIN` (receipts), `Movein` (journal moves), `Itemin` (items), `Reports` (pull data) — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- Stock-movements interface IMOVEIN uses `IMOVEIN.DOC` + `IMOVEIN.PRM` with field positions on lines 2–87 (seen in search snippet of vendor PDF) — [H-ERP: stockfromtext.pdf](https://downloads.h-erp.co.il/files/mimshak/stockfromtext.pdf)
- Journal entries can also be imported from Excel or from an ODBC table — [H-ERP: journal from Excel PDF](https://downloads.h-erp.co.il/files/mimshak/jurnalfromexcel.pdf); [H-ERP: ODBC table import](https://www.h-erp.co.il/%D7%AA%D7%9E%D7%99%D7%9B%D7%94-%D7%91%D7%91%D7%AA%D7%99-%D7%AA%D7%95%D7%9B%D7%A0%D7%94/jurnalodbc/)
- Masofon2.exe ("ייבוא נתונים אוטומטי"): defines which interfaces are imported automatically without opening the program, generates a batch file that can be run by Windows Task Scheduler, writes timestamped `.err` logs (optionally emailed), supports ODBC (.WPR), text (.DOC + parameter file) and Windows (.HPR, between Hashavshevet companies) methods, options such as "update existing records", "create missing accounts/items (key only)", "block duplicate documents"; settings in Masofon.ini. It is import-only — no scheduled report export is described — [H-ERP: Masofon2](https://www.h-erp.co.il/masofon/)

**H-Connect API (on-prem)**
- Scope: "ממשק API מגרסת 2020 SP5 ומעלה … לתוכנת החשבשבת בגרסת חלונות"; alternative stated: keep using the existing file interfaces unchanged — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- Architecture: the API does not talk directly to the customer's server but to a dedicated server of Hashavshevet (relay); requests are `POST https://ws.wizground.com/api` with JSON body `{station, plugin, company, message:{netPassportID, pluginData[]}, signature}` — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- Customer-side prerequisites: install the H-Connect add-on; register the vendor ("ספק") and the authorised plug-in per company database in "הגדרות H-Connect" (company, vendor NetPassport ID, plug-in type); configure "מסופון 2" for the plug-in; define reports for data retrieval. The Station ID is taken from "כלים מתקדמים >> פרטי התחברות ל-Mobile" — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- Vendor-side prerequisites: one-time registration at netpassport.io (per software vendor, not per end customer), download key pair, and sign the `message` of every call (read or write) with the private key (npm `net-passport` or a signing EXE for Windows/macOS/Linux) — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- Service enrolment: register at forms.h-erp.co.il/HConnectSignContract.asp; then a Hashavshevet installer contacts the customer to install the add-on; programmer e-mail service at hatmaot@h-erp.co.il is free; phone/Zoom implementation support NIS 400 + VAT per hour — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- WRITE path: API data is saved as files on the customer's server under `hash>>rep>>hconnect` (e.g. `c:\hash7\Hconnect\compId_interface_netPassportId_*.dat`, comma-delimited, `.prm` parameter file) and is ingested ONLY by Masofon2, described as "the only way to ingest interfaces" and the gatekeeper for data validation; if Masofon2 is not configured the API returns success but nothing is posted — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- READ path ("API GET"): build a report in the report generator; on the server run `hrep <companyId> <reportId>` in `C:\hash7\H-Mobile\H-Mobile-1.0.8\Hconnect` to obtain `encrypt_reportData` (encrypted report structure) and `params_data`; send them with plugin `reports`; parameters are changed only through `defVal`; date parameters are mm/dd/yy; a report can be parametrised only if it was built with parameters in Hashavshevet — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- Error catalogue includes "Not in service" (station offline), "your net passport is not correct", and "you are not allowed to use [moduleType] module — אין הרשאה בחשבשבת למודול המבוקש", indicating per-module authorisation/licensing — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)

**Legacy cross-vendor file convention**
- SAP Business One's Israeli localisation documents exporting `MOVEIN.DAT` + `MOVEIN.PRM` (+ `.ERR`) as a standard exchange format — i.e. the movein/prm convention is a de-facto Israeli interchange format — [SAP Help: B1 export](https://help.sap.com/saphelp_sbo900/helpdata/en/45/06da06d8696c30e10000000a114a6b/content.htm)
- A bank's business site instructs customers to keep the `.prm` file in the same folder as the `.dat` file and load both into the accounting system — [Bank Leumi business page](https://www.leumi.co.il/biz/1954)

### Inferences
- Three realistic on-prem READ routes, in order of power: (a) read-only SQL login (`db_datareader`) via ODBC against each company DB — fastest, ad-hoc, officially tolerated for reading, but needs network presence and schema knowledge; (b) H-Connect `reports` plug-in — vendor-blessed, works through the vendor relay without opening inbound firewall ports, but limited to pre-built reports per company and dependent on a live "station"; (c) report generator → Excel / BKMV export — manual or semi-manual.
- Because the vendor's own stance is "read via ODBC is fine, write only via interfaces", a read-only federated query agent is consistent with the published policy; a Big-4-class firm will still want this in writing from the vendor (support-contract and warranty implications are not addressed on the public pages).
- Any WRITE-back (e.g. posting a journal batch) should target the temporary batch (מנה) via MOVEIN/H-Connect so that a human in the firm issues it — this matches both the vendor rule and a "no autonomy on irreversible actions" operating principle.
- The H-Connect read call is asynchronous-ish by design (relay → station → report run), so latency is bounded by the on-prem station being online; "Not in service" must be handled as a normal state.
- The H-Connect booklet's install paths reference "H-Mobile-1.0.8" and the document was uploaded 2021-05; details (paths, hrep CLI) may have changed in the 2025/2026 editions.

### Gaps
- The official table/field document could not be opened (404) — exact column names, keys, and the 2026 schema version are unverified. Obtain the current "מבנה מסד נתונים" document from the vendor or inspect `INFORMATION_SCHEMA` in a demo company.
- No public EULA text was found; whether read-only ODBC by a third party affects support/warranty, and whether any "ODBC module"/"report generator" licence is required, is unverified.
- No evidence found of a COM/OLE automation interface ("WizAPI"/"Hash API") — neither confirmed nor ruled out.
- "ייצוא לרו"ח" as a `Journal.mdb`-style export was not found in current documentation; the current documented CPA hand-off is the BKMV file with the "ייצוא לרו"ח – הנה"ח בלבד" option (see section 6). HESHIN.DAT/MOVEIN.DAT naming: current vendor pages use `.DOC` data files + `.PRM`; `.DAT` naming appears in H-Connect output files and third-party/legacy docs.
- H-Connect pricing (contract fee, per-call fee), rate limits, max payload and whether it is still the recommended on-prem API in the 2026 edition were not found.
- Whether Masofon2/report generator can be scheduled to EXPORT reports to files unattended was not found (Masofon2 page covers import only).

---

## 4. How existing third-party tools connect to Hashavshevet in practice

### Takeaway
Public evidence is thin and mostly negative: I found no vendor that documents a live, direct Hashavshevet connector. What is documented is file-based exchange (movein/prm files, Excel/CSV), the vendor's own interfaces, direct SQL read by BI-style tools running inside the network, and — for the cloud product only — the WizCloud REST API used by wrappers.

### Cited Findings
- DOKKA's public support index has a "Hashavshevet" section showing 0 articles, alongside generic "Excel/CSV-based integrations" articles ("How to Set up DOKKA with Non-direct Integration", "How to Download Bookkeeping Entries without a Direct Integration"); the specific article URL redirects to a login wall — [DOKKA support portal](https://support.dokka.com)
- Datarails' integrations catalogue contains a "Hashavshevet" tile ("Israeli accounting and ERP software") with a text placeholder instead of a logo and no technical description of the connection method (marketing catalogue entry) — [Datarails integrations](https://www.datarails.com/integrations/hashavshevet/)
- Apideck (unified accounting API) lists Hashavshevet as "on our radar" — not supported (page updated 2026-11-26) — [Apideck Hashavshevet page](https://www.apideck.com/accounting-software/hashavshevet.md)
- A public skill/guide for agent tooling states: the cloud version exposes a public REST API (docs.wizcloud.co.il), the ITA-mandated OPENFORMAT/BKMV export is the documented vendor-neutral path, Hashavshevet does not publish byte layouts for internal `.dat/.hsh/.mdb` files, and legacy fixed-width column maps are "unverified best-guess heuristics" — [skills.sh: hashavshevet-data-tools](https://www.skills.sh/skills-il/accounting/hashavshevet-data-tools)
- Open-source practice for on-prem analytics: ODBC Driver 17/18 + read-only `db_datareader` user, executed inside the LAN, with a CSV-export fallback ("H-BI" exports) — [GitHub: Hashavshevet extraction toolkit](https://github.com/kahilaasi-del/-)
- Open-source practice for the cloud product: `@accounter/hashavshevet-mesh` GraphQL wrapper over the Hashavshevet API — [npm: @accounter/hashavshevet-mesh](https://www.npmjs.com/package/@accounter/hashavshevet-mesh)
- Other vendors document the Hashavshevet MOVEIN format for their own exports (e.g. a POS/invoicing vendor hosts "ממשק קלט תנועות יומן להנהלת החשבונות בחשבשבת חלונות") — [caspit.biz MOVEIN.PDF](https://www.caspit.biz/images/Hash/MOVEIN.PDF)
- Partners named on the vendor's software-house page: VIPOST, youleap, Wiseflow, Accupos, Dun & Bradstreet — [H-ERP: support for software houses](https://www.h-erp.co.il/תמיכה-בבתי-תוכנה/)
- For Power BI against any on-prem SQL Server, Microsoft requires an on-premises data gateway for refresh from the cloud service; Import or DirectQuery modes are available — [Microsoft Learn: Power Query SQL Server connector](https://learn.microsoft.com/en-us/power-query/connectors/sql-server)

### Inferences
- The dominant integration pattern around on-prem Hashavshevet is still file-based push INTO Hashavshevet (movein/heshin/imovein + prm, run manually or by Masofon2) — every source that documents an integration documents this direction. Live READ integrations by SaaS vendors are either done with an agent inside the network (SQL) or not at all.
- BI on Hashavshevet in practice = direct SQL read from inside the network (Power BI Desktop / gateway, or a local ETL), since no vendor connector is documented.
- The repository this research serves already has a working "export to Hashavshevet" flow producing movein-style files from another bookkeeping system (internal project knowledge, no public URL) — consistent with the file-push pattern.

### Gaps
- No public technical documentation found for how Yomanai (יומנאי), FinBot, Fibi, Panorama, Zebra, "WizBI"/"Hashavshevet BI", Data-Cube, or bank-reconciliation add-ons connect to Hashavshevet. Searches in Hebrew and English returned nothing specific; these claims should be treated as unverified until checked with each vendor.
- "H-BI" is referenced by a third-party repo as an export source, but no vendor page describing an H-BI module was retrieved.
- DOKKA's actual Hashavshevet method (sync tool vs file) could not be confirmed — the article is behind a login.

---

## 5. Federated / query-on-demand feasibility, on-prem gateway, security & compliance, and a 1-week pilot

### Takeaway
Query-on-demand is feasible on all three tracks but with different shapes: H-WEB via REST report calls from the cloud; on-prem via either the vendor relay (H-Connect, no inbound ports, report-only) or a small read-only agent inside the firm's network (SQL 1433 is LAN-only). Neither API documents rate limits or latency, so these must be measured in the pilot. Privacy-law obligations for an external processor tightened in August 2025 (Amendment 13); a Big-4-class firm will require a formal outsourcing/data-security engagement.

### Cited Findings
- On-prem network facts: SQL port 1433 must be open on the server for workstations; hosted setups are reached by RDP over business lines such as IPVPN — [H-ERP hardware/software requirements PDF](https://downloads.h-erp.co.il/files/General/HashERPNetwork.pdf)
- Cloud-hosted tooling cannot reach the Hashavshevet SQL Server; extraction must run on a machine with network access to it — [GitHub: Hashavshevet extraction toolkit](https://github.com/kahilaasi-del/-)
- H-Connect avoids direct access to the customer's server by relaying through a Hashavshevet-company server, with two-sided authorisation (customer registers the vendor ID + plug-in per company; vendor signs every message) — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- WizCloud session token lasts 24h; change notifications are available via Triggers with MD5(data+token) signature — [WizCloud docs: Getting Started](https://docs.wizcloud.co.il/docs/getting-started); [WizCloud docs: Triggers](https://docs.wizcloud.co.il/docs/triggers)
- Amendment 13 to the Israeli Privacy Protection Law was passed in August 2024 and entered into force in August 2025 (most sources: 14 August 2025); it introduces among others a duty to appoint a privacy protection officer in certain organisations, on which the Privacy Protection Authority published an opinion in July 2026 — [Meitar: Amendment 13 overview (HEB)](https://meitar.com/wp-content/uploads/2024/09/Amendment-13-to-the-Privacy-Protection-Law-Approved-by-the-Knesset-Major-Points-of-the-Amendment-and-Its-Implications-HEB.pdf); [gov.il: PPA publication July 2026](https://www.gov.il/BlobFolder/news/news-15-07-26/he/media_06-07-26.pdf)
- Regulation 15 of the Privacy Protection (Data Security) Regulations 2017 governs engaging an external party (outsourcing); a municipal implementation guide exists for it — [Tel Aviv municipality: guide for engaging an external party](https://www.tel-aviv.gov.il/Documents/מדריך%20אבטחת%20מידע%20להתקשרות%20עם%20גורם%20חיצוני.pdf)
- Vendor claim for H-ERP WEB: meets security and privacy standards "including Sarbanes Oxley and GDPR"; hosting region not stated; "not deployed on AWS" — [AWS Marketplace: H-ERP WEB](https://aws.amazon.com/marketplace/pp/prodview-hn7wcg4qsa2ik)
- Write safety: both products stage imported journals in temporary batches that are checked and only then issued to permanent storage — [WizCloud docs: Import Journal](https://docs.wizcloud.co.il/docs/journal); [H-ERP: MOVEIN journal import](https://www.h-erp.co.il/%D7%AA%D7%9E%D7%99%D7%9B%D7%94-%D7%91%D7%91%D7%AA%D7%99-%D7%AA%D7%95%D7%9B%D7%A0%D7%94/movein/)

### Inferences
- Architecture options for on-prem, ranked by firm-security acceptability:
  1. **Outbound-only read agent inside the firm's network** (Windows service/container next to the SQL server): read-only SQL login limited to whitelisted company DBs, parameterised SELECT templates only, outbound TLS to the CFO system (no inbound firewall rule), per-query audit log, row/time limits, results streamed not persisted. This is the same pattern as Microsoft's on-premises data gateway and is the only route that gives true ad-hoc query without copying the database.
  2. **H-Connect reports**: zero firm-side custom software beyond the vendor add-on; good for a fixed report set; latency/availability depend on the station; data transits the vendor relay (a point the firm's CISO will ask about).
  3. **Scheduled BKMV / report exports dropped to a secure folder**: lowest risk, highest staleness; good fallback and good reconciliation source.
- Concurrency/latency: direct SQL aggregation (trial balance from `jurnaltransmoves`) on a single company DB is typically sub-second to seconds on the vendor-recommended hardware, but heavy cross-company fan-out during working hours competes with bookkeepers on the same instance — the agent should throttle, use `READ UNCOMMITTED`/snapshot reads if the DBA allows, and prefer off-peak for wide scans. This is engineering judgement, not a sourced measurement.
- Compliance expectations to plan for (inference from the legal framework above and normal practice at large audit firms): written data-processing/outsourcing agreement under Regulation 15; least-privilege read-only credentials owned by the firm; no client data leaving Israel/EU without approval; encryption in transit and at rest; access logging; ability to revoke instantly (delete SQL login / revoke token / remove H-Connect vendor row); security questionnaire and likely ISO 27001/SOC 2 evidence request; client-consent or engagement-letter coverage for third-party processing of client books.
- Realistic 1-week pilot (on 2–3 non-sensitive or demo companies):
  - Day 1: discovery — edition/version, SQL instance topology, number of company DBs, who owns Masofon2/H-Connect; obtain the vendor demo company and schema document.
  - Day 2: read-only SQL login on the demo + 1–2 real companies; schema discovery (`INFORMATION_SCHEMA`), confirm `Accounts`/`JurnalTrans`/`JurnalTransMoves` semantics and debit/credit sign convention.
  - Day 3: three canonical queries — chart of accounts with sort codes, trial balance for a date range, account card (כרטסת) for one account — each reconciled to the same report printed from Hashavshevet (independent check 1) and to a BKMV export's B110/B100 totals (independent check 2).
  - Day 4: wrap the queries in an outbound-only agent with audit logging and a hard query whitelist; measure latency and load; in parallel, if any client is on H-WEB, issue one External report and call `exportData`.
  - Day 5: security review with the firm's IT (credentials, logs, kill switch), and a written findings memo. Write-back (temporary batch via MOVEIN/H-Connect) should be explicitly OUT of pilot scope.

### Gaps
- No measured latency, throughput, or concurrency figures exist publicly for WizCloud API, H-Connect, or direct SQL on Hashavshevet — must be measured.
- WizCloud hosting location / data residency and its certifications (ISO 27001, SOC 2) were not found on the fetched pages.
- The specific security requirements a Big-4-class Israeli firm imposes on vendors (questionnaires, ISO 27001 mandate, pen-test evidence) were not sourced — they are inferred.
- The full text of Regulation 15 and how Amendment 13 changed processor obligations was not read in this session (only secondary references); legal review needed before contracting.
- Whether data routed through the H-Connect relay (ws.wizground.com) is stored or only transits, and where that server is hosted, is not documented.

---

## 6. Uniform file (מבנה אחיד / OPEN FORMAT 1.31: INI.TXT + BKMVDATA.TXT) as a vendor-neutral read path

### Takeaway
The uniform file is a legally mandated, fixed-width, per-business export that every registered Israeli accounting package must be able to produce; it carries the full journal (B100), the chart of accounts with opening balance and debit/credit totals (B110), document headers/lines/receipt lines (C100/D110/D120) and inventory items (M100). It is the most reliable vendor-neutral snapshot and reconciliation source, but it is a manual, per-company, per-period batch export — not an on-demand query path.

### Cited Findings
- Spec: "הוראות להפקת קבצים במבנה אחיד", version 1.31, dated 10.05.2009, Israel Tax Authority computerised-audit department — [ITA uniform format spec v1.31 PDF](https://www.gov.il/BlobFolder/service/registration-software-designed-managing-computerized-accounting-system/he/Service_Pages_Income_tax_horaot-131.pdf)
- Legal basis stated in the spec: an amendment to the Income Tax (bookkeeping) instructions published 2 August 2006 requires that every computerised accounting software subject to registration be able to produce a file of the listed items and of double-entry transactions — [ITA uniform format spec v1.31 PDF](https://www.gov.il/BlobFolder/service/registration-software-designed-managing-computerized-accounting-system/he/Service_Pages_Income_tax_horaot-131.pdf)
- Output: two files — `INI.TXT` (production summary) and `BKMVDATA.TXT` (business data, to be zipped as BKMVDATA); the module is called "ממשק פתוח / OPEN FORMAT" and sits at most one step from the main menu or as a separate program — [ITA uniform format spec v1.31 PDF](https://www.gov.il/BlobFolder/service/registration-software-designed-managing-computerized-accounting-system/he/Service_Pages_Income_tax_horaot-131.pdf)
- Record types and fixed lengths: INI.TXT — A000 (466) + per-type count records B100/B110/C100/D110/D120/M100 (19 each); BKMVDATA.TXT — A100 opening (95), B100 "תנועות בהנהלת חשבונות" (317), B110 "חשבון בהנהלת חשבונות" (376), C100 document header (444), D110 document line (339), D120 receipt/deposit line (222), M100 inventory item (298), Z900 closing (110) — [ITA uniform format spec v1.31 PDF](https://www.gov.il/BlobFolder/service/registration-software-designed-managing-computerized-accounting-system/he/Service_Pages_Income_tax_horaot-131.pdf)
- Directory convention: `<drive>:\OPENFRMT\<first 8 digits of VAT number>.<YY>\<MMDDhhmm>\` — [ITA uniform format spec v1.31 PDF](https://www.gov.il/BlobFolder/service/registration-software-designed-managing-computerized-accounting-system/he/Service_Pages_Income_tax_horaot-131.pdf)
- Encoding: Windows = ISO-8859-8-i (logical Hebrew); DOS = CP-862; dates YYYYMMDD; times hhmm; every record ends with CR+LF (not counted in length); each BKMVDATA record carries a running record number; each production has a random 15-digit primary identifier repeated in INI (field 1004), A100 (1103), Z900 (1153) — [ITA uniform format spec v1.31 PDF](https://www.gov.il/BlobFolder/service/registration-software-designed-managing-computerized-accounting-system/he/Service_Pages_Income_tax_horaot-131.pdf)
- Sign conventions: B100 amounts are positive with a separate debit/credit indicator (field 1366), negatives reduce; B110 opening balance (field 1414): debit positive, credit negative; multi-year software cuts journal entries by value date and/or entry date, documents by document date — [ITA uniform format spec v1.31 PDF](https://www.gov.il/BlobFolder/service/registration-software-designed-managing-computerized-accounting-system/he/Service_Pages_Income_tax_horaot-131.pdf)
- ITA simulator accepts only v1.31 files, requires at least 2,000 records and max 4 MB (limits of the registration simulator, not of the format) — [gov.il: uniform file simulator](https://www.gov.il/he/service/file-review-simulator)
- Hashavshevet export: menu "כללי > תוכניות עזר > קבצים במבנה אחיד BKMV" or "דוחות > קבצים במבנה אחיד BKMV"; choose company, target drive, date range; option "ייצוא לרו"ח – הנה"ח בלבד" for CPA hand-off; option to export batch 9998 (income carry-forward); only a "מורשה על" user may produce it when users are defined; output folder contains BKMVDATA.txt, ini.txt, Readme.txt (+ html message); optional zip-by-email — [H-ERP BKMV 2022 guide PDF](https://downloads.h-erp.co.il/files/QA/BKMV/BKMV2022.pdf)
- What the CPA variant contains per Hashavshevet: accounts file with opening balance, total debit, total credit; all journal movements, each as a one-sided movement including the counter-account; bank-reconciliation numbers and card-analysis matches of the transferred movements. The sample Readme shows B100 = 1,564, B110 = 147 and zero C100/D110/D120/M100 — i.e. the CPA variant is GL-only — [H-ERP BKMV 2022 guide PDF](https://downloads.h-erp.co.il/files/QA/BKMV/BKMV2022.pdf)
- Currency codes must be mapped to ISO codes in Hashavshevet before export or the export fails with "יש לעדכן קודי מטבע" — [H-ERP BKMV 2022 guide PDF](https://downloads.h-erp.co.il/files/QA/BKMV/BKMV2022.pdf)
- Other ERPs document the same Israeli open-format output: SAP Business One help (record table A100/B100/B110/C100…) and Oracle Fusion Financials "Open Format Files" — [SAP Help: B1 open format](https://help.sap.com/saphelp_sbo900/helpdata/EN/6e/f62bf5b2964484841b27c3be622b17/content.htm); [Oracle: Open Format Files](https://docs.oracle.com/en/cloud/saas/financials/25c/faugf/open-format-files.html)
- Software registration with the ITA requires attaching the simulator's pass output — i.e. every registered package has demonstrably produced a valid v1.31 file — [gov.il: accounting software registration](https://www.gov.il/he/service/registration-software-designed-managing-computerized-accounting-system)

### Inferences
- Because production is a legal prerequisite for software registration, Hashavshevet (confirmed), SAP B1 (confirmed), Oracle (confirmed) and — by legal requirement, not individually verified here — Rivhit, Priority, iCount, SUMIT, FinBot and any other registered Israeli bookkeeping software can export it. A single BKMV parser therefore gives the CFO system a read path across all of a firm's clients regardless of their package.
- Best use: (1) onboarding/backfill snapshot per company-year, (2) independent reconciliation check against live queries (B110 totals vs. computed trial balance; B100 count/sum vs. journal), (3) fallback when no live connection is permitted.
- Limits for on-demand use: manual UI operation, per company, per date range; requires a privileged user; no incremental/delta mode; GL-only when the CPA option is ticked; documents and stock only when produced in full mode; no account-card "matching" semantics beyond what Hashavshevet adds in its CPA variant; spec dates from 2009 so newer concepts (e.g. invoice allocation numbers) are not represented.

### Gaps
- Field-level layouts for each record (pages 10–21 of the spec) were not transcribed in this session; they are in the cited PDF.
- "הוראת ניהול ספרים 36" as the exact section number was not verified — the spec itself cites only the 2 August 2006 amendment to the bookkeeping instructions.
- Individual confirmation that Rivhit, Priority, iCount, SUMIT and FinBot expose the export (menu paths, any API for it) was not obtained.
- Whether Hashavshevet can produce BKMV unattended (command line / scheduled) was not found; the documented path is interactive.

---

## 7. Official partner / developer programme, contact routes, and costs

### Takeaway
There is no formal paid "developer programme" visible; the vendor runs a "תמיכה בבתי תוכנה" (support for software houses) track with free interface specs, a free demo, paid hourly consulting, an H-Connect service contract for the on-prem API, and self-service token issuance for the cloud API.

### Cited Findings
- Software-house support page: interface specifications are free; free demo version with sample company; consulting/testing support NIS 400 + VAT per hour or part, prepaid; contact by e-mail guyt@h-erp.co.il or the software-house contact form; sales phone 03-5631919 — [H-ERP: support for software houses](https://www.h-erp.co.il/תמיכה-בבתי-תוכנה/)
- H-Connect (on-prem API): sign the service contract at forms.h-erp.co.il/HConnectSignContract.asp; vendor installer then installs the add-on at the customer; free programmer e-mail support at hatmaot@h-erp.co.il; paid phone/Zoom support NIS 400 + VAT per hour; third-party vendor registers once at netpassport.io — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- WizCloud API: no partner enrolment described — the customer's super-user creates a user for the third party and issues the token; docs at docs.wizcloud.co.il; general contact info@h-erp.co.il / 03-5631919 — [WizCloud help: API token](https://home.wizcloud.co.il/help/apidocument/)
- General company contact: Beit Hillel 3, Tel Aviv; info@H-erp.co.il; tel 03-5631919 — [H-ERP API booklet PDF](https://h-erp.co.il/wp-content/uploads/2021/05/API-חוברת-חדשה-ממשק_-011-3.pdf)
- Named integration partners on the vendor page: VIPOST, youleap, Wiseflow, Accupos, Dun & Bradstreet — [H-ERP: support for software houses](https://www.h-erp.co.il/תמיכה-בבתי-תוכנה/)
- Only public price list found: AWS Marketplace USD pricing for H-ERP WEB (registration 2,750; accounting 310/month; inventory 390/month; 10K transactions included each) — [AWS Marketplace: H-ERP WEB](https://aws.amazon.com/marketplace/pp/prodview-hn7wcg4qsa2ik)

### Inferences
- The cheapest and fastest vendor engagement for a pilot is: download the free demo + interface specs, e-mail the software-house contact asking for (a) the current DB structure document (the public link is dead), (b) written confirmation that read-only ODBC by a third party is permitted under the customer's licence, (c) H-Connect commercial terms and current-version install paths, (d) WizCloud API rate limits and whether report `datafile` strings are portable across companies.
- Budget a few prepaid consulting hours (NIS 400 + VAT each) for interface verification.

### Gaps
- H-Connect contract price (one-time/monthly/per-company) is not public.
- No public partner agreement, certification, or marketplace listing process was found.
- Whether the vendor offers a sandbox/test tenant for H-WEB API development (analogous to the on-prem demo company) was not found.
