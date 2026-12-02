# SUMIT MCP and SUMIT's agent / automation surface, compared with Financy's SUMIT connector and the existing direct-API integration (as of 29 Nov 2026)

Research date: 29 Nov 2026. Public sources only. No sign-in to SUMIT or Financy, and no SUMIT API or MCP call made with any key. The only requests sent to SUMIT hosts were unauthenticated GETs/POSTs of public metadata and the public OpenAPI file; those return 401 or public JSON and cannot be metered to any account.

This file extends, and does not repeat, `docs/research/2026-11/notes/מתודולוגיית רצף ומקורות רשמיים/sumit_webinars_function_inventory.md` (27 Nov 2026), called "the 27 Nov inventory" below. That file already covers the webinar programme, the full 2026 changelog table, the 88-path diff against the Aug 2026 snapshot, plan prices and the test-track terms.

Evidence labels:
- **[LIVE]**: a public page or endpoint fetched on 29 Nov 2026.
- **[LIVE-27N]**: fetched on 27 Nov 2026 in the 27 Nov inventory, and not changed when re-checked today where noted.
- **[VIDEO-ASR]**: from YouTube auto-captions as transcribed in the 27 Nov inventory. The captions could not be re-downloaded today.
- **[REPO]**: a statement about the owner's product, taken from its code.
- **Inference**: my reasoning, not a sourced fact.

**Name collision warning.** "SumIt" (getsumit.com, a US family-office accounting product with its own MCP at `app.getsumit.com/mcp`) is an unrelated company. Search results mix the two. Nothing from getsumit.com is used in these notes.

---

## 1. What is the SUMIT MCP? (endpoint, connection, auth, tools, metering, plans, approvals, multi-company)

### Takeaway
SUMIT has an OAuth-protected endpoint at **`https://api.sumit.co.il/mcp`**. Its 401 challenge and its resource metadata follow the MCP authorization convention (a full MCP handshake was not attempted, since that would need a token). It sits behind SUMIT's own OAuth 2.0 server, and its protected-resource metadata advertises **every SUMIT scope except `full`**. Read-only, banks, customers, accounting (documents), expenses and four Books scopes (read, expense filing, matching, reporting) are offered. Apart from the 25 Nov 2026 video and two help-center lines, SUMIT has published **no documentation**: no tool list, no connection guide for Claude or ChatGPT, no pricing or metering, no plan gate. The server is not listed in the official MCP registry or in Claude's connector directory.

### Cited Findings
- **Endpoint (verified by direct probe).** `GET` and `POST https://api.sumit.co.il/mcp` (and `/mcp/`) return `HTTP 401` with header `www-authenticate: Bearer resource_metadata="https://api.sumit.co.il/.well-known/oauth-protected-resource/mcp"`. That is the standard MCP authorization challenge (RFC 9728 protected-resource metadata) [LIVE] — [SUMIT MCP endpoint](https://api.sumit.co.il/mcp)
- **MCP protected-resource metadata.** `{"resource":"https://api.sumit.co.il/mcp","authorization_servers":["https://app.sumit.co.il/"],"scopes_supported":["readonly","customers","accounting","expenses","booksbasic","banks","booksreadonly","booksfileexpenses","booksmatching","booksreporting"],"bearer_methods_supported":["header"]}`. **`full` is absent** [LIVE] — [MCP resource metadata](https://api.sumit.co.il/.well-known/oauth-protected-resource/mcp)
- **REST API protected-resource metadata, for contrast.** It has the same list **plus `full`**, for resource `https://api.sumit.co.il/` [LIVE] — [API resource metadata](https://api.sumit.co.il/.well-known/oauth-protected-resource)
- **Authorization server.** Issuer `https://app.sumit.co.il/`, with `/oauth/authorize`, `/oauth/token`, `/oauth/revoke` and a JWKS. `grant_types_supported: ["authorization_code"]` only, so there are no refresh-token or client-credentials grants advertised. PKCE `S256`. `prompt` values include `select_account`. Token auth is `client_secret_post`, `private_key_jwt` or `client_secret_basic`. Scopes are the eleven above plus `openid`. There is **no `registration_endpoint`** (no dynamic client registration) and no client-ID-metadata-document flag. The same document is served as `openid-configuration` [LIVE] — [OAuth authorization-server metadata](https://app.sumit.co.il/.well-known/oauth-authorization-server); [OpenID configuration](https://app.sumit.co.il/.well-known/openid-configuration)
- **Scope meanings, from the OpenAPI security scheme `SUMITOAuth`:**
  - `full`: "equivalent to a private API key".
  - `readonly`: "explicitly supported company API operations".
  - `customers`, `accounting`, `expenses`: read and write.
  - `booksbasic`: "Access to Books API operations".
  - `banks`: "Read access to bank and credit card accounts and transactions".
  - `booksreadonly`: "Books reports, batches, tax advance calculations, and duplicate transactions".
  - `booksfileexpenses`: "expense filing, file splitting, and rejection".
  - `booksmatching`: "manual reconciliation, matching history, and pending matches".
  - `booksreporting`: "batch reporting for social security, VAT, income tax advances, and tax withholding".

  [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- **Host that does not exist.** `mcp.sumit.co.il` returns NXDOMAIN. `app.sumit.co.il/mcp`, `app.sumit.co.il/developers/mcp` and `www.sumit.co.il/mcp` return 404 [LIVE].
- **The public API reference has moved but not grown.** `app.sumit.co.il/developers/api/` now redirects to **`developers.sumit.co.il`**, a Redoc page that loads `/swagger/v1-redoc/swagger.json`. Its title is "SUMIT API - Full". It has **88 paths, identical to the 27 Nov file**, and none of them is an MCP or Books matching, filing or reporting path [LIVE] — [SUMIT API documentation](https://developers.sumit.co.il/); [Redoc spec](https://developers.sumit.co.il/swagger/v1-redoc/swagger.json)
- **SUMIT help center, API-keys article** (updated 24 Nov 2026, the day before the video). Generating a key requires ticking a box confirming that "SUMIT is not responsible for actions performed through API, MCP or AI tools", plus confirming you have read the AI-use terms. A second box states that privacy-law compliance is the customer's responsibility and that "you must use technologies that do not store the information". This is the only help-center text that names MCP in connection with access [LIVE] — [ניהול מפתחות API](https://help.sumit.co.il/he/articles/15532017)
- **SUMIT support page** (updated 17 Nov 2026). It lists "API and MCP connections" among advanced topics *not* covered by regular support: paid implementation support or an external automation expert only [LIVE] — [מערך התמיכה שלנו](https://help.sumit.co.il/he/articles/5833298)
- **The announcement video.** "הנהלת חשבונות אוטומטית", published 2026-11-25 08:58 PST, 5:29, about 214 views on 29 Nov. The **description is empty**. In the auto-captions, the last segment introduces "SUMIT MCP": a new connection that lets AI tools "such as ChatGPT" (a second tool name is garbled) talk to SUMIT directly to perform actions and retrieve information in natural language [LIVE] (metadata) and [VIDEO-ASR] (content) — [YouTube: הנהלת חשבונות אוטומטית](https://www.youtube.com/watch?v=9Vz8W4ItTZI)
- **Search coverage.** No help-center article matches "MCP", "ChatGPT", "Claude" or "OAuth" in either the business or the Books help center, other than the two above [LIVE] — [help.sumit.co.il search](https://help.sumit.co.il/he/?q=MCP). The Books-side AI article (May 2025, older) describes only in-product AI (reconciliation suggestions, file recognition, the support bot) [LIVE] — [שימוש ב-AI במערכת SUMIT](https://help.sumit.co.il/books/he/articles/11454182)
- **Registries.** The official MCP registry has no SUMIT-published server. The only "sumit" Israeli entry is the third-party `io.usefulapi/sumit` (remote `https://sumit.usefulapi.io/mcp`, "Read documents, customer debts, stock levels and VAT and exchange rates", v1.0–1.4, published 10–16 Nov 2026) [LIVE] — [MCP registry search](https://registry.modelcontextprotocol.io/v0/servers?search=sumit). Claude's connector directory search for "sumit" returned no SUMIT connector [LIVE, via the Claude MCP-registry tool]. The other wrappers found are also third-party: Digitizers/sumit-mcp (local stdio, 14 tools covering read, write and charge, with an approval step before charging) — [GitHub: Digitizers/sumit-mcp](https://github.com/Digitizers/sumit-mcp); and a Glama listing — [Glama: MCP-SUMIT](https://glama.ai/mcp/servers/27180781/MCP-SUMIT).

### Inferences
- **What an MCP token can and cannot reach.** If SUMIT's MCP tools follow the REST scope model, an MCP token **cannot obtain `full`**. That puts out of reach every REST operation whose only accepted scope is `full`, 44 paths in total, including:
  - `books/transactions/createbatch` (journal batches)
  - `triggers/subscribe` and `triggers/unsubscribe`
  - `billing/payments/charge` and `multivendorcharge`
  - the recurring-billing paths (`charge`, `cancel`, `update`)
  - payment-method set and remove
  - `creditguy` gateway transactions
  - SMS send
  - CRM entity create, update and delete
  - company, user and permission administration

  The mapping is in the scope table in section 3.
- **Writes MCP scopes still allow.** Without `full`, an MCP token can still perform consequential writes:
  - `accounting`: `documents/create`, `documents/cancel` and `documents/send`. These issue legally binding tax documents, cancel them by creating a cancellation document, and email them. Each created document is also a **paid action**.
  - `customers`: customer create and update.
  - `expenses`: `addexpense`.
  - Whatever operations stand behind `booksfileexpenses` (filing into a batch, splitting, rejecting), `booksmatching` (performing reconciliations) and `booksreporting` (saving or transmitting periodic reports). No public REST path exists for any of these, so the MCP is probably the first, and so far only, surface for them.

  For an owner whose rule is "zero autonomy in irreversible actions", an MCP grant that includes `accounting` or `booksreporting` is **not** read-only. Only `readonly`, `banks`, `booksreadonly` and `booksbasic` look structurally safe, and even those are labels, not a published tool list.
- **No documented approval gate.** SUMIT documents none inside the MCP. The 24 Nov key-terms checkbox moves responsibility for MCP and AI actions to the customer. Any approval step would come from the AI host (for example tool-approval prompts in Claude or ChatGPT) or from an intermediary such as Financy (section 7).
- **Connecting from Claude or ChatGPT.** There is no `registration_endpoint` and no advertised client-ID-metadata-document support. A generic "add custom connector by URL" in Claude, or a CIMD set-up in ChatGPT, may therefore fail unless SUMIT has pre-registered those hosts' clients or issues client credentials on request. This is unverified.
- **Multi-company.** OAuth `prompt=select_account` suggests the consent screen can pick which SUMIT account or business to authorize. Whether one MCP token can span several businesses, or a representative office's Books files (מייצג), is unknown. The `books/databases/listdatabases` path (scopes `readonly`, `booksbasic`, `booksreadonly`) lists the office's files, so a Books-scoped token plausibly sees all files the authorizing user can see.

### Gaps
- No public MCP tool list, so read/write classification per tool is impossible. The tool names, the Books operations behind the four Books scopes, and whether journal or batch reading is exposed are all unknown.
- The connection procedure for Claude, ChatGPT or Gemini is undocumented: no directory listing, no client registration route.
- **Metering is undocumented.** Nothing says whether MCP tool calls count against the monthly "API calls / automation tasks" counter, at what rate, or whether the per-key monthly call cap applies. That cap is documented for API keys only, and OAuth/MCP does not use a key.
- Plan availability is unknown. The REST API needs the התחלה plan or higher, but nothing is stated for MCP or OAuth.
- Test-track behaviour (100 actions and 400 calls per month, business number 999999998) is not stated for MCP.
- The token lifetime is unknown, and no refresh grant is advertised (`authorization_code` only).
- The video captions could not be re-fetched today, so the ASR summary from 27 Nov stands unverified word for word.

---

## 2. SUMIT's own automations and triggers: what each can do, and what it costs

### Takeaway
SUMIT runs a substantial amount of automation server-side, with no external agent:
- **Business side:** trigger webhooks, scheduled email alerts, automatic document copies, future documents and standing orders. Most need the צמיחה plan or higher.
- **SUMIT Books, new in Oct–Nov 2026:** unattended expense filing and morning automatic reconciliations. Both are per-file settings with audit queues.

None of these is exposed as an API control except `triggers/subscribe`, which requires `full`.

### Cited Findings
- **Triggers module** (plan צמיחה and up). It fires on card create, update, archive or delete in any folder, optionally limited to a saved view. Actions are send an email message, send an SMS, update the card, or **HTTP webhook (JSON)**. Webhook delivery waits 10 s for HTTP 200, retries after 30 s, and **after five failures pauses the whole trigger**. Events created while paused are re-sent on resume. SUMIT advises acknowledging immediately and processing asynchronously. Every action, successful or failed, is logged in the "פעולות אוטומציה" folder (article updated 5 Mar 2026) [LIVE] — [מבוא לטריגרים](https://help.sumit.co.il/he/articles/6324125)
- **API control of triggers.** `/triggers/triggers/subscribe/` takes `URL` (required), `Folder` (name or ID), optional `View` (stored view ID; 0 means the whole folder) and `TriggerType` ∈ {`CreateOrUpdate`, `Create`, `Update`, `Archive`, `Delete`}. Same URL, folder and event means no duplicate. Scope is **`full` only**. `unsubscribe` archives every trigger with that URL across folders, views and types [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- **Email-alerts module** ("התראות בדוא"ל", plan צמיחה and up). It sends a scheduled email summarising any saved view, as an Excel or PDF table, per-card PDFs, or the attached files. Scheduling is from a start date, every X days or X months. It is a "technical module for advanced users" with no regular support (article dated Mar 2025, older) [LIVE] — [מבוא להתראות בדוא"ל](https://help.sumit.co.il/he/articles/8426640)
- **Automatic copy of every document.** A setting in the income module sends each issued document to a fixed email address (Nov 2023, older) [LIVE] — [אפשר לשלוח עותק מכל מסמך לכתובת מייל, אוטומטית](https://help.sumit.co.il/he/articles/5846653)
- **Future documents** ("מסמכים עתידיים", plan צמיחה and up; article updated 18 Nov 2026). They automatically issue invoices, transaction accounts or payment demands on preset future dates, for example per instalment of a card deal or per post-dated cheque. Distinct from standing orders, which are recurring charges or documents [LIVE] — [מבוא ליצירת מסמכים עתידיים](https://help.sumit.co.il/he/articles/18488202). API: `scheduleddocuments/documents/createfromdocument` (scope `full`) [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- **Automatic expense filing in Books** (article updated 25 Nov 2026). This is a per-file setting, "הפעלת תיוק קבצים אוטומטי", with two parameters: a **confidence percentage** threshold and an **amount ceiling**. The AI reads the reference, allocation number, date, amount and business number. If the supplier card has a default transaction type and expense account (learned from past filings or set manually), the transaction is **saved to the batch automatically**. Items over the ceiling, or flagged (duplicate, unusual date and so on), wait for manual approval. A new table view lets the remaining files be completed and saved in sequence [LIVE] — [תיוק קבצים אוטומטי ותיוק מרוכז בטבלה](https://help.sumit.co.il/books/he/articles/17764764)
- **Automatic reconciliations in Books** (articles updated 11–24 Nov 2026). See section 4 for details. In short, they run every morning on cash/bank, customer and supplier cards and have an audit queue [LIVE] — [התאמות אוטומטיות](https://help.sumit.co.il/books/he/articles/18555743)
- **Business-side "perform actions with AI".** It is listed in the Feb 2026 changelog. The Books changelog was last edited 8 Nov 2026, and its newest month is October 2026 (reconciliation automation) [LIVE] — [SUMIT Books - עדכונים שוטפים](https://help.sumit.co.il/books/he/articles/6413230)
- **Zapier and Make.** These are the recommended way to consume triggers. Zapier's official SUMIT app has one instant trigger and seven actions (see the 27 Nov inventory) [LIVE-27N] — [Zapier: SUMIT](https://zapier.com/apps/sumit/integrations)

### Inferences
- **Cost.** Pricing counts "API calls / automation tasks" in one counter (section 6). Trigger deliveries and email-alert runs are therefore probably metered there, but SUMIT does not define what one "automation task" is. Auto-filing and auto-reconciliation are internal Books features. They are probably *not* API calls, but this is unconfirmed.
- **What an external control layer must assume.** Books posting is moving to "post first, audit later". An external control layer should read SUMIT's audit queues (automatic reconciliations "before audit", filing source automatic vs manual) instead of assuming a human touched each entry. The REST API cannot read those queues today; perhaps `booksreadonly` or `booksmatching` via MCP can.

### Gaps
- What counts as one "automation task", and whether trigger retries are each counted.
- Whether auto-filing and auto-reconciliation have any plan gate beyond the Books plan. The 2026 changelog puts AI filing 2.0 at Silver and up.

---

## 3. The new 2026 API paths and OAuth scopes: fields, limits, quota counting

### Takeaway
The live spec is unchanged since 27 Nov: 88 paths, with six new read paths (`accounting/customers/list|get`, `banks/accounts/listaccounts`, `banks/transactions/listtransactions`, `books/databases/listdatabases|getdatabase`) and scope-tagged OAuth. New on 29 Nov: the full scope→path map and the API-key management rules. Keys are now **scoped per key** (same scope names) and **must carry a monthly call cap**. Keys auto-delete after 120 days unused, and a business can hold at most 20 keys.

### Cited Findings
- **Scope→path map**, computed from the "Required scopes" block in each path's description [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json):

  | Accepted scopes | Paths |
  |---|---|
  | `full` only (44) | `books/transactions/createbatch`; all `creditguy` billing, gateway and vault writes; `crm/data` create, update, archive, delete and print; `deals/*`; mailing-list add; `fax/send`; UPAY setup; `billing/paymentmethods` get, set and remove; `billing/payments` charge, multivendorcharge and beginredirect; `billing/recurring/*`; `scheduleddocuments/createfromdocument`; `sms/*` send and add; `triggers/*`; `website/companies` create, update and installapplications; `website/permissions/*`; `website/users/*` |
  | `full` or `readonly` (16) | `creditguy/billing/getstatus`, `creditguy/gateway/gettransaction`, `crm/data/listentities`, `getentity`, `countentityusage`, `crm/schema/*`, `crm/views/listviews`, mailing-list list, `billing/payments/get`, `billing/payments/list`, SMS lists and senders, `stock/list`, `website/companies/getdetails`, `website/companies/listquotas` |
  | `full`, `readonly` or `accounting` (9) | `documents/getdetails`, `getdebt`, `getdebtreport`, `list`; `general/verifybankaccount`, `getvatrate`, `getexchangerate`, `getnextdocumentnumber`; `incomeitems/list` |
  | `full` or `accounting` (8, writes) | `documents/send`, `getpdf`, `create`, `cancel`, `movetobooks`; `general/updatesettings`, `setnextdocumentnumber`; `incomeitems/create` |
  | `full` or `customers` (3, writes) | `customers/create`, `update`, `createremark` |
  | `full`, `readonly` or `customers` (3) | `customers/list`, `get`, `getdetailsurl` |
  | `full` or `banks` (2) | `banks/accounts/listaccounts`, `banks/transactions/listtransactions` |
  | `full`, `readonly`, `booksbasic` or `booksreadonly` (2) | `books/databases/listdatabases`, `getdatabase` |
  | `full` or `expenses` (1) | `documents/addexpense` |
  | `booksfileexpenses`, `booksmatching`, `booksreporting` | **no path** |
- **OAuth calls.** "With OAuth, omit Credentials or leave its fields empty; populated API-key credentials are rejected" (stated on every path) [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- **API-key management** (article updated 24 Nov 2026) [LIVE] — [ניהול מפתחות API](https://help.sumit.co.il/he/articles/15532017):
  - There are private and public keys. Each key needs a description.
  - **A monthly call limit is mandatory per key.** After it is reached the key is refused until the next calendar month. A burst "may slightly exceed" the cap.
  - Private keys **must be given permissions** in three groups:
    - General: full access, read-only, banks.
    - Specific modules (read and write): customers, income (incl. issuing documents), expenses.
    - Bookkeeping: basic (file list and details), read-only, expense filing, reconciliations, reports.
  - The key is shown once.
  - **Keys auto-delete after 120 days unused**, with an email warning. Deletion can be cancelled by email, on screen, or by using the key.
  - At most **20 keys** per business.
  - On downgrade to פטור, keys are kept and work again after upgrading to התחלה or higher.
  - Three acknowledgements are required: the API price list, privacy-law responsibility, and SUMIT's non-responsibility for API, MCP and AI actions.
- **Bank paths** (fields in section 4). Both "require the Banks application". `listtransactions` takes one account per call, with 10–1,000 rows per page, newest first [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- **Books database paths.** `getdatabase` returns entry system (`SingleEntry`/`DoubleEntry`), linked company and customer, tax file numbers, VAT, income-tax, withholding and National Insurance intervals (enums include `MonthlyFixedAmount` for advances), the advance percentage and the fixed amount. `listdatabases` pages 10–100 [LIVE-27N, re-checked] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- **Quota counting.** "Every plan includes API calls / automation tasks equal to 5× the plan's actions; excess costs 25% of the plan's extra-action price". The counter resets monthly, also on annual plans (article updated 12 Nov 2026, re-read 29 Nov) [LIVE] — [איך עובד המחירון?](https://help.sumit.co.il/he/articles/5507895)

### Inferences
- **Least-privilege keys are now possible.** The owner's product can now hold scoped keys, for example a `readonly`+`banks`+`booksbasic` key for reads and a separate `accounting` key for document issue. Each key can carry its own hard monthly cap, which gives SUMIT-side enforcement in addition to the product's own limiter.
- **Read paths still cost a call each.** A read path is still one counted call (C), but cannot burn an action (A).

### Gaps
- Whether failed, throttled (403) or quota-refused calls count; whether `listquotas` itself counts.
- Whether Books-side calls (`createbatch`, `books/databases/*`) draw on the office's business counter or a separate one.

---

## 4. Bank reconciliation: is there a new API that reads or performs reconciliations, and how does SUMIT Books' automatic reconciliation work? (added scope)

### Takeaway
**The live public REST spec, all 88 paths as of 29 Nov 2026, contains no path that reads, creates, confirms or cancels a bank reconciliation or match.** The only bank paths are two **read-only** lists (`listaccounts`, `listtransactions`), and their transaction rows carry **no matched/reconciled flag**. Reconciliation operations exist only:
1. as the OAuth/API-key scope **`booksmatching`** ("manual reconciliation, matching history, and pending matches"), which no public path uses but which **is advertised on the MCP resource**;
2. as **in-product automation**: per-file "automatic reconciliations" that run every morning, plus text-rule counter-entry automations, with an audit queue.

### Cited Findings
- **Searching the spec.** A search of every path and schema for "reconcil", "match" and "התאמ" finds only unrelated matches (customer-matching search modes, duplicate prevention in triggers). There is no reconciliation path or schema [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- **`POST /banks/accounts/listaccounts/`.** Scopes: `full` or `banks`. It requires the Banks application. Request: Credentials only, or an OAuth bearer. Response `Accounts[]`, ordered by AccountID, with fields `AccountID`, `Name`, `AccountType` (enum 1–4), `Currency`, `BankNumber`, `BranchNumber`, `AccountNumber`, `AccountNumberSuffix`, `CreditCardLastDigits`, `ParentAccountID`, `LastSyncDate` and `RemovedFromBank`. Historical accounts are included. One response, unpaged. **Read only.** [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- **`POST /banks/transactions/listtransactions/`.** Scopes: `full` or `banks`. Request: `AccountID` (required), `DateFrom` and `DateTo` (inclusive, YYYY-MM-DD, independent), and `Paging` (StartIndex, PageSize clamped to 10–1,000; the default is 10 rows, so set PageSize explicitly). Response: `Transactions[]` and `HasNextPage`, newest first. Rows "removed by the provider" are excluded. Row fields:
  - `TransactionID`, `Date`, `ValueDate`, `Description`, `Reference`
  - `Amount` (signed), `Currency`, `Balance`, `Pending`
  - `CreditCardBankPaymentDate`, `CreditCardOriginalAmount`, `CreditCardOriginalCurrency`, `CreditCardPaymentNumber`, `CreditCardPaymentCount`

  There is **no reconciliation status, matched-entry ID or journal link. Read only.** [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- **Scope definition.** `booksmatching` = "Access to Books manual reconciliation, matching history, and pending matches". On API keys, the matching permission appears as "התאמות – מאפשרת ביצוע פעולות בתחום ניהול ההתאמות" (reconciliations: allows performing reconciliation-management operations) [LIVE] — [OAuth metadata](https://app.sumit.co.il/.well-known/oauth-authorization-server); [ניהול מפתחות API](https://help.sumit.co.il/he/articles/15532017); [MCP resource metadata](https://api.sumit.co.il/.well-known/oauth-protected-resource/mcp)
- **How SUMIT Books reconciles (portal)** (article updated 25 Nov 2026) [LIVE] — [מבוא להתאמות בנק ואשראי](https://help.sumit.co.il/books/he/articles/6220780):
  - Bank and card lines sync in automatically, with cheque images and transfer details. Card accounts get an automatic summary line.
  - Each journal line can be matched **once only**, either in bank reconciliation or in account (card) reconciliation.
  - **Quick reconciliations**: choose a card range, sort codes, account type, period and a day tolerance, preview, then approve fully or partly.
  - **Manual reconciliations**: select lines, then "execute" (Ctrl+Enter). This can create difference entries, or **issue an income document (tax invoice/receipt) per bank line** for unbilled income. That last option exists only for files linked to a business, or internal bookkeeping.
- **Automatic reconciliations** (article updated 24 Nov 2026) [LIVE] — [התאמות אוטומטיות](https://help.sumit.co.il/books/he/articles/18555743):
  - They use the quick-reconciliation logic and settings. **Every morning** the system scans and **closes identified matches automatically**.
  - They cover account types cash/bank, customers, suppliers, and customers-and-suppliers.
  - They run from **1 January of the previous year**, and only where the date gap is **≤ 45 days**.
  - Enable per file ("התאמות מהירות > הגדרות > ביצוע התאמות אוטומטיות") or across files ("הגדרות של כל התיקים", column "ביצוע התאמות אוטומטיות" = כן).
  - **Audit**: in reconciliation history, filter "סטטוס ביקורת = התאמות אוטומטיות לפני ביקורת", tick the valid matches, then "אישור ביקורת". Automatic matches can be cancelled there.
- **Reconciliation automation (counter-entry rules)** (article updated about 11 Nov 2026) [LIVE] — [אוטומציית התאמות](https://help.sumit.co.il/books/he/articles/17884120):
  - Path: "התאמות > קישורים נוספים > אוטומציית התאמות".
  - Rule = account card + identifying text (details field only) + counter account + status. Status is new/learned or "פעילה (נוספה ידנית)" (active, added manually).
  - With automatic execution on, matching lines get the counter-entry **created and reconciled automatically**. With it off, the rules remain suggestions.
- **Changelog.** October 2026 item 10: "New!!! Reconciliation automation + reconciliation audit". The 25 Nov video says that with automatic reconciliations on, the system reconciles every morning, and shows an "automatic reconciliations audit" under reconciliation history [LIVE] — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230); [VIDEO-ASR] — [YouTube](https://www.youtube.com/watch?v=9Vz8W4ItTZI)
- **Quota for the bank paths.** Each `listaccounts` or `listtransactions` call is one counted API call (class C), not a paid action. `listtransactions` covers one account per call and defaults to 10 rows, so a full pull costs accounts × pages. Always send PageSize 1000 [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json); [איך עובד המחירון?](https://help.sumit.co.il/he/articles/5507895)
- **Disambiguation.** In SUMIT's own texts, "דיווח ב-API" or "שידור API" means **online transmission to the Tax Authority**, not SUMIT's public API [LIVE] — [דיווחים מקוונים לרשויות (API)](https://help.sumit.co.il/books/he/articles/8818603)

### Inferences
- **What the owner most likely saw** ("new endpoints that update or perform bank reconciliations via the API"), in order of likelihood:
  1. The `booksmatching` scope or permission, now visible both on the API-key screen ("התאמות") and in the MCP metadata. This is real but has **no published path**, and is probably exercisable only through the MCP or unpublished endpoints.
  2. The October–November in-product reconciliation automation, which "performs reconciliations automatically" but is a portal setting, not an API.
  3. The two new read-only `/banks/*` endpoints.

  Which of these the owner saw cannot be verified from public sources.
- **What an external product can do today.** Any write to reconciliations by an external product would have to go through the SUMIT MCP (scope `booksmatching`, tool names unknown) or the portal. Through REST, a product can only pull SUMIT-held bank and card lines and compare them with its own books or Open Finance. It cannot read SUMIT's match state.
- **Bank lines in two places.** The `/banks/*` endpoints are the business-side "Banks application" store. Books bank lines (שורות בנק in a file) may be the same data or a per-file copy; the spec does not say. No `DatabaseID` parameter exists on the bank paths, so they are per-business, not per-Books-file.
- **Risk of the automatic features.** Automatic reconciliation plus auto-created counter-entries means journal entries now appear without human approval. This interacts with the owner's ingestion and reconciliation logic, which must not double-count or override SUMIT's automatic matches.

### Gaps
- No public path or tool list behind `booksmatching`, and no field-level contract for "pending matches" or "matching history".
- Quota or paid-action counting of the automatic morning reconciliation (probably none, unconfirmed), and of any MCP matching tool.
- Plan availability of automatic reconciliations: the articles state no plan gate.
- Plan gate and price of the "Banks application" that both `/banks/*` paths require: none found in public sources.

---

## 5. Payments and money movement in SUMIT: what exists, and what API or MCP exposes

### Takeaway
SUMIT moves money **inward** by API: card charges, tokenized and recurring charges, and Masav direct-debit collection from customers. **Outbound** supplier payments are file-based only. SUMIT Books generates a Masav supplier-payment TXT file, plus cheque printing, and a human uploads it to the bank or to Masav. No API path pays suppliers. Every inward money-moving REST path requires `full`, so it is **outside the advertised MCP scopes**.

### Cited Findings
- **Inward, by API (all `full` only):**
  - `billing/payments/charge` and `multivendorcharge`
  - `billing/recurring/charge`, `update`, `cancel`, `updatesettings`
  - `billing/paymentmethods/setforcustomer`
  - `creditguy/gateway/transaction`, `creditguy/billing/process`, `creditguy/vault/tokenize*`

  The payment-method type enum is `Other`/`CreditCard`/**`DirectDebit`**, and payment methods carry `DirectDebit_Bank`, `DirectDebit_Branch`, `DirectDebit_Account`, `DirectDebit_ExpirationDate` and `DirectDebit_MaximumAmount`. Reads (`billing/payments/get|list`, `creditguy/billing/getstatus`, `gateway/gettransaction`) accept `readonly` [LIVE] — [SUMIT OpenAPI file](https://api.sumit.co.il/swagger/v1/swagger.json)
- **Pricing of inward money movement:**
  - A successful card charge = 1 action (2 if a document is also created).
  - A Masav charge = 1 action (2 with a document).
  - 3DS = ₪1 per attempt.
  - Masav mandates ₪2 each; Masav return matching ₪2 each.
  - Set-up: private terminal ₪250, Masav service-bureau joining ₪600, Masav mandates module ₪250, Masav returns module ₪250.

  [LIVE] — [איך עובד המחירון?](https://help.sumit.co.il/he/articles/5507895)
- **Outbound supplier payments (Books)** (article updated 25 Nov 2026):
  - Set the institution code ("מספר קוד מוסד לקובץ תשלום (מס"ב)").
  - Then go to "קישורים נוספים > קבצי תשלומים לספקים (מס"ב)" > "הפקת קובץ", select open unreconciled supplier entries, and choose the transaction type and paying account.
  - SUMIT creates a **TXT Masav file** (downloaded), **payment journal entries**, and **reconciliation between payments and the open entries**.
  - Separate files are needed per bank. The file can be uploaded directly in the bank's system instead of connecting to Masav via SUMIT.

  [LIVE] — [הפקת קבצי תשלומים לספקים](https://help.sumit.co.il/books/he/articles/10390936). Cheque printing for supplier payments also exists [LIVE] — [הפקת שיקים לספקים](https://help.sumit.co.il/books/he/articles/11325645)
- **Business-side expenses module.** It generates supplier-payment files from payment-request or expense documents [LIVE] — [help search result 5833266: הפקת קבצי תשלומים לספקים (ניהול עסק)](https://help.sumit.co.il/he/articles/5833266)
- **Tax payments.** Books "API reporting" (transmission) can create the payment journal entry. A Tax Authority **card payment of advances via API** was in alpha pilot (Jun 2026 changelog). These are portal features, not public API [LIVE] — [SUMIT Books changelog](https://help.sumit.co.il/books/he/articles/6413230)
- **Marketplace.** `multivendorcharge` collects for multiple vendors; the help article requires each vendor's bank details and API key [LIVE] — [Marketplace במערכת SUMIT](https://help.sumit.co.il/he/articles/5832873)

### Inferences
- An AI agent connected through the SUMIT MCP (no `full`) should not be able to charge cards or run standing orders, if MCP tools mirror REST scopes. That is unverified until a tool list exists. It *can* issue documents (`accounting`).
- Outbound payment remains a human-gated, file-based flow. That fits an "owner approves every payment" doctrine. An external product can only prepare the selection; SUMIT generates the file and the journal entries.

### Gaps
- Whether any MCP tool exposes charges or Masav despite the scope list.
- Whether Masav supplier-payment file generation is reachable by any scope.

---

## 6. Pricing: API calls vs paid actions, allowances, overage, test track and MCP

### Takeaway
There are two separate monthly counters:
- **actions**: documents, successful charges, Masav charges and so on;
- **API calls / automation tasks**: 5× the plan's actions; overage costs 25% of the plan's extra-action price.

Both reset monthly. New since August: a **mandatory per-key monthly call cap** and an email alert near the monthly quota (July 2026). The test track allows 100 actions and 400 calls per month, with business number 999999998. **Nothing is published about MCP metering.**

### Cited Findings
- **The counters** (re-read 29 Nov; article updated 12 Nov 2026). Billable actions: creating any document; a successful card charge (2 if a document is also created); a Masav charge (2 with a document); a work-time record; an attendance report; a task; a chargeback report; a card-replacement report. "API calls / automation tasks priced separately": included = 5 × plan actions; overage = 25% × the extra-action price. Worked example: צמיחה has 400 actions and ₪0.25 extra, so 2,000 calls are included and call 2,001 costs ₪0.0625. The quota is counted monthly, also on annual plans [LIVE] — [איך עובד המחירון?](https://help.sumit.co.il/he/articles/5507895)
- **Plan table** (from the 27 Nov inventory), ex-VAT, monthly:

  | Plan | Price | Actions | Extra action |
  |---|---|---|---|
  | פטור | ₪0 | 10 | none |
  | התחלה | ₪19 | 50 | ₪0.35 |
  | צמיחה | ₪99 | 400 | ₪0.25 |
  | מתקדם | ₪299 | 1,500 | ₪0.23 |

  API access needs התחלה or higher; triggers need צמיחה or higher. [LIVE-27N] — [SUMIT business pricing table](https://app.sumit.co.il/actionsbilling/packagesiframe/)
- **Per-key cap.** Mandatory; the key is blocked until the next month once reached; slight overshoot is possible under bursts [LIVE] — [ניהול מפתחות API](https://help.sumit.co.il/he/articles/15532017)
- **Account-level block.** Financy's SUMIT guide (updated 28 Nov 2026) reports that once a SUMIT account "passes the limit set on billed actions", SUMIT refuses every call until the limit is raised. It distinguishes this error ("SUMIT blocked API access for this account") from the per-key cap error ("…reached the monthly call limit set on it") [LIVE, third-party description] — [Financy: Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit). SUMIT's own advanced-pricing note (Jul–Aug snapshot) describes immediate debt collection once extras exceed the plan price, and blocking after failed attempts [LIVE-27N] — [הערות מתקדמות על שיטת התמחור](https://help.sumit.co.il/he/articles/6247623)
- **Test track** (article updated 28 Oct 2026): 100 actions and 400 API calls and automations per month; documents under business number 999999998; no real terminal, Masav or Tax Authority connection; Books with demo files only [LIVE-27N] — [תצורת בדיקות במערכת SUMIT](https://help.sumit.co.il/he/articles/15291230)
- **The repo's knowledge base is outdated.** `docs/SUMIT_KNOWLEDGE_BASE.md` rule 24, "every API call = a paid action", contradicts the pricing article: calls are a separate, cheaper counter. Its "84 paths" is also stale (88) [REPO vs LIVE].

### Inferences
- **Computed included calls:** about 250 / 2,000 / 7,500 on התחלה / צמיחה / מתקדם.
- **Computed Financy load as a share of the allowance.** Financy's documented load for one SUMIT business (about 350–450 calls a month, section 7) is about **88–112% of the test track's 400 calls**, about **140–180% of התחלה's ~250**, and about **18–23% of צמיחה's 2,000**. A Financy connection alone can therefore exhaust a התחלה or test-track allowance.
- **MCP metering.** If MCP tools map to REST calls, each tool call is probably at least one counted call, and document-creating tools add an action. An MCP session that loops (an agent retrying) is the same cost risk the owner already suffered with an hourly loop. There is no per-key cap to contain it, because OAuth has no key.

### Gaps
- MCP metering, plan gate and test-track availability.
- Whether OAuth tokens can carry a monthly cap like keys.

---

## 7. How do the SUMIT MCP, Financy's SUMIT connector and the existing direct API integration compare?

### Takeaway
- **Financy** connects to SUMIT with a **company ID + API key**. It reads **only invoicing data**: documents, customers and receivables. It polls about 7 times a day (about 350–450 calls a month), and offers drafts (receipt, tax invoice, invoice-receipt, credit note, new customer) that issue only after approval in Financy. Its approval gate, an AI access tier of Off / Read only / Full access, renewed yearly, lives **in Financy, not SUMIT**. It exposes **no Books, ledger, bank lines, expenses or payments** from SUMIT.
- **The SUMIT MCP** (OAuth, no `full`) potentially reaches far more: Books read, filing, matching and reporting, banks, documents. It is undocumented and has no published approval gate.
- **The existing product** uses a private API key against about 78 REST paths, including `full`-only writes (charges, recurring billing, `createbatch`, triggers), with its own mandatory limiter.

### Cited Findings
- **Financy's SUMIT connector** (page updated 28 Nov 2026) [LIVE] — [Financy: Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit):
  - **Reads:** tax invoices (open, overdue, partly paid, paid), proformas, receipts, invoice-receipts, credit notes, customers, receivables.
  - **Matching:** "looks paid" means a matching bank transfer in Financy, not a SUMIT status.
  - **Freshness:** about every 4 hours plus once before the morning briefing; a full rescan weekly.
  - **Connect** with Company ID + API key, stored in an encrypted vault, with a "Reconnect" button for keys SUMIT deletes after 120 days.
  - **Call budget:** 2 calls at connect; a first sync of 24 months, month by month, lists 500 documents per call and reads links and VAT split 1,000 per call; everyday updates 7 per day; a weekly rescan of about 30 calls; "Refresh now" at most hourly; a few calls per approved document. About **350 calls a month** for a small business and about **450 at about 100 documents a month**. Financy "never reads your documents one at a time".
  - **Drafts:** receipt, tax invoice, invoice-receipt, credit note, new customer, issued only on "Approve and issue" in Financy. Automations can prepare recurring tax invoices but never issue.
  - **AI access tiers:** Off / Read only (default) / Full access.
  - **Plans:** Starter (1 SUMIT account), Pro (up to 5), Ultra (up to 20).
  - **Disconnect:** deletes the key at once and the stored copy within 7 days.
- **Financy AI-access tiers**, documented on the Invoice4U page; the SUMIT page says they work the same [LIVE] — [Financy: Connect Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u):
  - Read only = read plus prepare drafts.
  - Full access = AI apps issue documents and create customers **without approval**; enabled only in Settings after explicit confirmation.
  - The setting is valid for **one year**; when it expires it counts as Off.
  - Under Full access, each AI-issued document is emailed to the user and listed in an "AI app activity" log.
- **Financy hosted MCP.** `https://mcp.open-finance.ai/mcp`, OAuth to Financy. Listed in Claude's Directory as a **Community** connector. ChatGPT via Developer mode using **CIMD** client registration; Gemini auto-registers; Antigravity via `mcp-remote`. Banks are read-only ("cannot move money"). Invoicing tools include `get_receivables`, `list_invoicing_documents`, `draft_receipt` and `get_proposal`. Starter plan or higher [LIVE] — [Financy: Connect ChatGPT, Claude and Gemini](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude)
- **Financy Business Systems API** (`https://api.open-finance.ai/integrations`). For SUMIT it offers documents, customers and receivables, and drafts ✅. **Ledger, payables, suppliers and bills exist only for Priority, Rivhit and SAP B1, not SUMIT.** Scopes are `read:integration-data` and `create:integration-actions`. Drafts go through `POST /{integrationId}/proposals` and return `pending_approval` with an `approvalUrl`; an API key can never approve or cancel. `Idempotency-Key` is supported, 1–50 items per draft, and up to 20 drafts an hour per user. There is a change feed `GET /{integrationId}/changes` [LIVE] — [Financy: Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api)
- **Financy plans and fees** (context): the API is available on paid plans (Starter, Pro, Ultra). Open-banking payment fees apply on success: 0.4%, 0.3% or 0.2% with minimums and caps [LIVE] — [Financy: Getting Started](https://docs-financy.open-finance.ai/docs/getting-started)
- **The existing product** [REPO] — [sumit_integration.py](src/cfo/integrations/sumit_integration.py):
  - Authenticates with `Credentials {CompanyID, APIKey}` (a private key, not OAuth).
  - References about 78 REST paths, including `full`-only writes: `billing/payments/charge`, `multivendorcharge`, `billing/recurring/*`, `books/transactions/createbatch`, `triggers/*`, `sms/*`, `website/companies/create`, `users/create`, `permissions/set`.
  - Still references two paths **removed** from the live spec: `/creditguy/gateway/getreferencenumbers/` and `/customerservice/tickets/create/`.
  - Does **not** yet call the six new read paths (`customers/list|get`, `banks/*`, `books/databases/*`).
  - Refuses at network time if `request_limiter is None`.

### Inferences
- **Comparison matrix** (inference from the findings above):

  | Dimension | SUMIT MCP | Financy SUMIT connector | Existing direct API |
  |---|---|---|---|
  | Auth | OAuth (code + PKCE), SUMIT scopes, no `full` | SUMIT API key held by Financy; the AI host gets an OAuth token to Financy | Private API key (scope as generated; how pre-scoping legacy keys are treated is unknown) |
  | SUMIT data reach | Potentially documents, customers, expenses, banks, Books files, Books read, filing, matching, reporting (tools unpublished) | Business-side invoicing only: documents, customers, receivables | All 88 REST paths the key's scopes allow, none of the Books matching, filing or reporting operations |
  | Writes | `accounting` (issue, cancel, send documents), customers, expenses, plus unknown Books writes | Drafts only; issue after approval in Financy, or autonomous under Full access | Everything incl. charges, recurring billing, journal batches, triggers |
  | Approval gate | None documented (AI host prompts only) | Financy-side, per account, yearly renewal, AI activity log | The product's own (owner approval doctrine) |
  | Cost control | Unknown metering; no per-key cap | Fixed polling about 350–450 calls a month per business, counted on the customer's SUMIT bill | Product's limiter plus (new) SUMIT per-key monthly cap |
  | Multi-company | Unknown (`select_account` exists) | Up to 1, 5 or 20 SUMIT accounts by Financy plan | One key per business |
  | Books / representative side | Likely, via Books scopes | No | `createbatch` + `books/databases/*` only |
- **For a redesign:**
  - Financy adds little SUMIT reach beyond what the owner already pulls, plus bank-transfer matching. Its value is the bank side and the approval UX.
  - The SUMIT MCP is the only route that might expose Books reconciliation, filing and reporting operations to an agent. It is undocumented and unmetered in public, and its scopes are broad enough to issue tax documents.
  - A conservative design would use scoped API keys with per-key caps for the six new read paths, keep `full` keys only for owner-approved writes, and treat SUMIT MCP as a read-only experiment (`readonly`, `banks`, `booksreadonly`) on the test track once SUMIT publishes metering.
- **Financy's polling and the owner's sync rule.** Financy's fixed about-7-times-a-day polling contrasts with the owner's hard 20-hour sync gate. Running both against the same SUMIT business would roughly add Financy's 350–450 calls a month to the owner's own usage, on the same counter.

### Gaps
- What scope Financy requests on the SUMIT key (full vs read-only plus income). Financy's guide only says "create an API key".
- Whether Financy has migrated or will migrate to SUMIT OAuth.
- Whether the existing product's key was generated before scoping existed, and so behaves as full. The help article does not say how legacy keys are treated.
