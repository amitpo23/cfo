# Financy "Business Systems / Integrations" connectors to accounting and invoicing systems (SUMIT first): what it reads, writes, costs, and lacks, as of late November 2026

Research date: 2026-11-29. Public sources only. No sign-in, no account, no Financy or SUMIT API call made with credentials.

Method note: this pass downloaded the raw Markdown and embedded OpenAPI 3.0 JSON of every relevant doc page, using the `.md` URLs listed in `https://docs-financy.open-finance.ai/llms.txt`, and parsed the schemas locally. Field names, enums, limits and quoted behaviour therefore come straight from the vendor's source text, not from a page summariser. That removes the "fine wording should be re-checked" caveat in the 2026-11-27 note. Each doc page carries an `updatedAt` stamp, quoted below as (upd. YYYY-MM-DD).
- The API reference pages for `/integrations` are all stamped 2026-10-21.
- The guide pages run from 2026-10-21 to 2026-11-28.
- Where a newer guide and an older reference disagree, both are reported.

Earlier notes this builds on:
- `docs/research/2026-11/notes/מתודולוגיית רצף ומקורות רשמיים/liron_eini_financy_agent_layer.md` (2026-11-27), referred to as "N27".
- `docs/research/2026-11/notes/מוכנות רצף להטמעה במשרד רואי חשבון/open_finance_capabilities.md` (2026-11-26), referred to as "N26".

Tags used below:
- **[CHANGED]** marks something that differs from those notes.
- **[NEW]** marks something they did not have.
- **[documented]**: the source is developer docs or the OpenAPI spec.
- **[vendor claim]**: the source is marketing or help-centre text.
- **[inference]**: my own reasoning.

---

## KQ1 — SUMIT through Financy: every data stream, endpoint, field, pagination, freshness, change feed, refresh, and the SUMIT API calls and quota impact

### Takeaway
Financy reads only SUMIT's sales side: tax invoices, proformas, receipts, invoice-receipts, credit notes, customers, and the receivables ageing derived from them. It reads them on a fixed schedule of about 7 updates a day plus a weekly rescan of the last 24 months, stores the result, and serves it from its own store.
- All of it is fetched with the customer's own SUMIT API key. The vendor puts the cost at about 350 SUMIT calls a month with almost no documents, and about 450 a month at about 100 documents a month.
- Manual refreshes, approved drafts and live document-link fetches come on top of that figure.
- There is no documented way to lower the cadence.
- For SUMIT, the ledger, suppliers, bills, payables, orders and inventory routes return empty pages.
- Nothing about expenses, the journal, the trial balance, VAT reports or batches is exposed.

Bottom line for the objective: at most, Financy's connector can replace the read side of a direct SUMIT integration for receivables. That covers document headers and totals, customers, and ageing. It cannot replace expenses, journal and batches, line items or VAT reporting. Its only writes are five draft types.

### Cited Findings

**What is read and how often (SUMIT page, upd. 2026-11-28)**
- Streams read: open, overdue, partly paid and paid tax invoices; proformas, which are included in receivables; receipts, invoice-receipts and credit notes; customers (described as "name and contact details"); receivables ("who owes you, how much, and since when"). — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md) [documented]
- Cadence: "Data refreshes from SUMIT about every four hours and once more before your morning briefing, plus a full rescan weekly. SUMIT bills API calls, so Financy reads it less often than other invoicing systems." — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- Must-know table: "Freshness: About every four hours, not real time"; "API calls: About 7 to 14 a day plus about 30 for the weekly rescan". — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- Plans: Starter allows one SUMIT account, Pro up to 5, Ultra up to 20. The credentials are a Company ID plus an API key, pasted on a hosted Financy page. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- The "Looks paid" flag means a matching bank transfer arrived. It is not a status change in SUMIT. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)

**SUMIT call budget, as stated by Financy (SUMIT page, upd. 2026-11-28; Hebrew help article, upd. 2026-11-04)**
- Method: Financy says it never reads documents one at a time. It lists them 500 per call, then reads what the list leaves out (which invoice a receipt or credit note settles, and the VAT split) for up to 1,000 documents per call, and only for documents it has not stored yet. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md); [Help: connecting SUMIT](https://help.open-finance.ai/he/articles/17656190-איך-מחברים-את-sumit-ל-financy)
- Per-event table, verbatim figures:
  - **Connect**: 2 calls, to check the key.
  - **First sync**: covers 24 months, month by month. 1 call per month, plus 1 more per 500 documents in that month, plus about 1 per 1,000 documents for links and the VAT split. That comes to "a few dozen" calls.
  - **Everyday update**: 7 a day. Each update is 1 call, plus 1 per 500 documents dated in the last 60 days, plus 1 when it finds new documents.
  - **New documents**: no calls of their own.
  - **Weekly rescan**: about 30 calls. That is 1 per month of the last 24 months, plus 1 for the receipts and credit notes of the last 31 days, plus "2 or more to list your customers".
  - **Refresh now**: same as an everyday update, at most once an hour.
  - **Approve and issue**: "a few calls per document you approve".

  — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- Worked example: at 100 documents a month, "about 210 everyday calls, about 90 more on the updates that find new documents, and about 130 for the weekly rescans: about 450 calls a month". A business with only a few documents "still makes about 350 calls a month". — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- Billing:
  - "SUMIT counts every API call Financy makes with your key. Your SUMIT plan includes up to five times its monthly actions in API calls; SUMIT bills each call past that on your SUMIT invoice."
  - Once the account passes its billed-actions limit, SUMIT refuses every call.
  - Financy does not charge for these calls and does not see the SUMIT bill.

  — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md) [vendor's description of SUMIT pricing]
- **[NEW]** There are two separate blocked states with their own error text:
  1. "SUMIT blocked API access for this account": the account-level billed-actions limit.
  2. "SUMIT blocked the API key because it reached the monthly call limit set on it": a per-key monthly cap the customer can set in SUMIT's API settings.

  In both cases Financy "tries again once a day for two weeks and resumes on its own". — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- SUMIT deletes API keys unused for 120 days. Financy uses the key on every sync. Disconnecting "stops all calls at once". — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- Financy does not name the SUMIT API endpoints it calls. Only the batching pattern above is published. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md) (absence noted)

**Local comparison for quota impact (local KB, August 2026; older than this research)**
- Rezef's SUMIT knowledge base records two points that sit awkwardly with Financy's "5× monthly actions" description:
  - "every API call = a paid action from the monthly allowance";
  - the test track carries "~100 actions + ~400 API calls a month", a 4:1 ratio.

  — local `docs/SUMIT_KNOWLEDGE_BASE.md` rules 24 and 28א (not re-verified against SUMIT's live pricing page in this pass)
- Rezef's own code-level global SUMIT budget window is 360 calls a month, according to the project memory of 2026-08-19. — local memory `sumit-test-track-migration.md`

**Endpoints usable for a SUMIT integration (Business Systems guide, upd. 2026-11-25; OpenAPI reference, upd. 2026-10-21)**
- Base URL: `https://api.open-finance.ai/integrations`. It uses the same OAuth2 client-credentials token as the rest of the Financy API, and the token must be minted with a `userId`. — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- `GET /integrations/` lists the user's integrations, oldest first, without paging. `GET /integrations/{id}` returns one integration. — [List integrations](https://docs-financy.open-finance.ai/reference/listintegrations.md); [Get an integration](https://docs-financy.open-finance.ai/reference/getintegration.md)
  - Fields: `auth.state` (active / expiring / reauth_required / revoked), `auth.reason` (invalid_key / plan_no_api / revoked_by_provider / idle_key_deleted / ip_restricted), `auth.attention` (the only "ask the user" signal), per-stream `sync` health, `credential.maskedTail`, `refresh.manual`, `refresh.nextRefreshPossibleAt`, `externalAiApps` (off / read / full), `providerEnvironment` (production / qa / sandbox), and `accountHolder.customerId`, which identifies the provider business the integration reads.
- `GET /{integrationId}/documents` — [List documents](https://docs-financy.open-finance.ai/reference/listintegrationdocuments.md)
  - Filters:
    - `status` ∈ open, partially_paid, paid, partially_credited, credited, cancelled, closed, unknown;
    - `type` ∈ invoice, receipt, invoice_receipt, credit_note, proforma, quote, order, delivery_note, other;
    - `counterpartyId`, `issuedFrom`, `issuedTo`, `receivableOnly`, and `number` (exact match).
  - Paging: `limit` 1–200, default 50; cursor-based.
  - Each document carries:
    - `id` (`idoc_…`), `providerId`, `provenance.syncedAt`, `provenance.adapterVersion`, `modifiedAt`, `deleted`, `deletedAt`;
    - `type`, `number`, `issueDate`, `dueDate`, `dueDateSource` (provider / derived_pay_terms / none);
    - `counterparty.id`, `counterparty.providerId`, `counterparty.name`;
    - `currency`, and `amounts.{grossMinor, netMinor, vatMinor, grossIlsMinor, settledMinor, creditedMinor, withholdingMinor}`;
    - `vatSource` (provider / derived), `status`, `statusSource` (provider / derived_amounts / derived_debt_allocation);
    - `links[]` with `rel` ∈ settles / credits / cancels / converts, plus `targetId` and `amountMinor`;
    - **[NEW]** `allocation.{number, status, message}`, the Tax Authority allocation number, with status ∈ allocated / declined / missing / not_required / unknown;
    - `receivable.{isReceivable, kind, remainingMinor, state, effectiveDueDate}`;
    - `operationRef`, present when Financy issued the document from a draft.
  - The list and single-document schemas have **no line-item array**, so documents come back as headers and totals only.
- `GET /{integrationId}/documents/{documentId}` returns one document. A deleted document returns `NOT_FOUND`. — [Get a document](https://docs-financy.open-finance.ai/reference/getintegrationdocument.md)
- `GET /{integrationId}/customers` supports a `q` search. — [List customers](https://docs-financy.open-finance.ai/reference/listintegrationcustomers.md)
  - **[NEW]** A customer record's own fields are only `name`, `businessTaxId` and `active`, plus provenance. The schema has no e-mail, phone or address, even though the guide page says "name and contact details".
- `GET /{integrationId}/receivables` covers one integration. `GET /integrations/receivables` covers all integrations, or up to 20 named in `integrationIds`. — [Receivables across integrations](https://docs-financy.open-finance.ai/reference/getreceivables.md)
  - Parameters: `asOf` (defaults to today, Asia/Jerusalem), `format` (concise / detailed), `customerLimit` (1–200, default 20), `includeProforma`.
  - Totals are never summed across currencies, and proformas are counted apart.
- `GET /{integrationId}/changes` is a change feed for documents and customers only. — [Sync documents and customers](https://docs-financy.open-finance.ai/reference/listintegrationchanges.md)
  - The first call delivers every record as `added`. After that, `added`, `modified` and deleted changes follow, with the full current record. Keep calling while `hasMore` is true.
  - Page size `limit` is 1–500, default 100.
  - Restart on `410 CURSOR_EXPIRED` (more than 35 days of changes) or `409 CHANGES_RESTART_REQUIRED`.
- `POST /{integrationId}/refresh` queues a sync "at most once per 60 minutes per integration". It returns `429 REFRESH_COOLDOWN`, or `501 NOT_IMPLEMENTED` when `refresh.manual` is false. — [Refresh an integration](https://docs-financy.open-finance.ai/reference/refreshintegration.md)
- The response envelope on every list is `items`, `nextCursor`, `freshness.dataAsOf`, `freshness.stale` and `meta.untrustedFields`. — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
  - `stale` becomes true once the data is more than 26 hours old.
  - `dataAsOf: null` means the stream never synced, or the connector lacks that stream.
  - A page can be short, or even empty, while `nextCursor` is non-null.
  - Items come back "in key order, not by date".
  - Amounts are integers in minor units (agorot).
- A route for a stream the connector lacks "answers `200` with an empty page and `freshness.dataAsOf: null`, not an error". For SUMIT this applies to `/ledger`, `/bills`, `/suppliers`, `/payables`, `/orders`, `/inventory`, `/settlements` and `/card-transactions`, because the connector table lists SUMIT as "Documents, customers, receivables" only. — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- `GET /operations/{operationId}/document-link` returns "the provider's link to the document an operation issued (a PDF on the provider's own site), fetched live". — [Get the issued document's link](https://docs-financy.open-finance.ai/reference/getintegrationoperationdocumentlink.md)
- Disconnecting (`DELETE`) deletes the stored credential at once, and synced data is purged by `dataPurgeBy`, 7 days later. — [Disconnect an integration](https://docs-financy.open-finance.ai/reference/deleteintegration.md)

### Inferences
- **Quota impact is the deciding fact for this team.** Financy's own floor is about 350 calls a month, about 450 at 100 documents a month. Financy alone would therefore use roughly the whole ~400-call monthly allowance of SUMIT's test track recorded in the local knowledge base. Rezef's own budget accounting would not see those calls.
  - The 360-call window is Rezef's own limiter, not SUMIT's allowance.
  - Calls Financy makes with the customer's key do not go through Rezef's `SumitRequestLimiter`. They sit outside the structural enforcement of the CLAUDE.md hard rule.
  - Only a fresh provider-side quota measurement would show them.
  - Running both readers on the same SUMIT account would roughly double the calls.
- The one documented cost lever is SUMIT's per-key monthly call limit, set in SUMIT's API settings. Giving Financy its own key with a cap set on the SUMIT side would bound its spend. The trade-off: once the cap is hit, Financy's data goes stale or blocked, and Financy then retries daily for two weeks.
- The ~450 figure is not an upper bound. Calls come on top of it from four sources:
  1. API callers may trigger `POST /refresh` once an hour per integration, up to about 720 extra "everyday-update-sized" calls a month if abused;
  2. approve-and-issue costs "a few calls per document";
  3. `document-link` is "fetched live", so it most likely costs one SUMIT call per request;
  4. while SUMIT is blocking the key, Financy retries daily for 14 days.

  No documented setting reduces the 7-a-day schedule.
- Replacing Rezef's own reads of sales documents and customers with Financy's copy would cap that slice at roughly 350–450 calls a month. Every Financy read after that is served from Financy's store at no SUMIT cost; the docs say reads come from stored data, though they never state "zero SUMIT calls per API read" in so many words. The expensive SUMIT work stays with Rezef: expense intake, journal and batches, document detail beyond headers, PDFs other than Financy-issued ones, and VAT.
- The "5× monthly actions" description, from Financy, differs from the local KB's "every call = a paid action" and 4:1 test-track ratio. SUMIT's own pricing article should be re-checked before using either number in a cost model.
- From the "list 500 per call, then detail up to 1,000 per call" pattern, Financy probably uses a SUMIT document-list endpoint with month windows plus a batch detail call. Which SUMIT endpoints these are cannot be confirmed from public text.

### Gaps
- Financy does not name the exact SUMIT endpoints called, nor publish whether `GET /documents/{id}`, `/receivables` or `/changes` ever trigger a live SUMIT call. The text implies they do not.
- The number of SUMIT calls behind "approve and issue" ("a few") and behind `document-link` is not quantified.
- No line items, payment-method detail on receipts (unlike AccountBook), or customer contact fields are in the SUMIT schema, so any need for them cannot be met through Financy.
- History depth after the first 24-month sync: the weekly rescan covers 24 months, but whether older documents are ever kept is not stated.

---

## KQ2 — Matrix for the other connectors (Morning, iCount, Invoice4U, Invoice Maven, AccountBook, Yesh Invoice, Priority, SAP Business One, Rivhit, Pelecard, Cardcom): GL, payables, suppliers, beta status

### Takeaway
Fourteen connector IDs exist in the API enum. They break down as follows:
- **Invoicing connectors**: all are AR-only (documents, customers, receivables) and available from Starter.
- **ERPs** (Priority, SAP Business One, Rivhit): the only connectors with suppliers, bills, payables, monthly GL balances, orders and inventory. They need Pro and are all beta. Rivhit's ledger has P&L accounts only.
- **Clearing connectors** (Pelecard, Cardcom): beta. Clearing connectors return card transactions, and Cardcom also returns payouts.
- No connector exposes journal lines, a trial-balance endpoint, VAT reports or expense documents.

### Cited Findings

**Connector enum and catalog**
- The enum used across all schemas is `invoice4u, morning, sumit, icount, sandbox, priority, rivhit, pelecard, invoicemaven, accountbook, sapb1, yeshinvoice, cardcom, iec`. — [List documents (OpenAPI)](https://docs-financy.open-finance.ai/reference/listintegrationdocuments.md)
- `GET /integrations/connectors` returns, per connector: `status` (live / beta), `category` (invoicing / erp / clearing), `access.state` (available / connected / upgrade_required / provisioning / limit_reached / not_entitled / unavailable), `access.maxIntegrations`, `access.activeIntegrations`, `capabilities.streams`, `capabilities.actions.{create_credit_note, create_customer, create_receipt, create_tax_invoice, create_invoice_receipt}` ∈ supported / beta / not_supported, and `connectionMethod.kind` ∈ user_api_key / oauth / partner_callback / delegated_aggregation / user_side_runner / credential_scraping. — [List business-system connectors](https://docs-financy.open-finance.ai/reference/listintegrationconnectors.md)

**Per-system matrix**

Legend: R = read stream; β = beta; — = not offered. Sources are listed below the table.

| System (page upd.) | Docs | Customers | AR ageing | Suppliers | Bills | AP ageing | GL monthly | Orders | Inventory | Card txns / payouts | Drafts | Cadence | Source-API cost documented | Plan | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SUMIT (11-28) | R | R | R | — | — | — | — | — | — | — | Yes (disputed, see KQ3) | ~4 h + pre-briefing + weekly | Yes, ~350–450 calls/mo | Starter+ | live (no beta label) |
| Morning (10-21) | R | R | R | — | — | — | — | — | — | — | Yes | ~hourly + weekly | Not stated; needs Morning **Best** plan or higher for API | Starter+ | live |
| iCount (10-21) | R | R | R | — | — | — | — | — | — | — | Yes | ~hourly + weekly | Not stated; token "with no expiry" | Starter+ | **beta** |
| Invoice4U (10-25) | R | R | R | — | — | — | — | — | — | — | Yes | ~hourly + weekly | Not stated; key must have no IP restriction | Starter+ | live |
| Invoice Maven (11-01) [NEW page] | R (incl. payment requests, quotes, orders, delivery notes) | R (name, tax ID, e-mail) | R | — | — | — | — | — | — | — | Yes per guide; omitted in reference | schedule + weekly; provider serves 20 docs/min, so first sync is slow | Not stated; needs active Invoice Maven subscription | Starter+ | live |
| AccountBook (11-01) [NEW page] | R (incl. receipts' payment lines: method, amount, date, card last-4) | R | R | — | — | — | — | — | — | — | **No** (read-only) | ~hourly + weekly; first sync 3 mo, invoices 24 mo | Not stated; uses AccountBook **username/password**; single-business users only | Starter+ | **beta** |
| Yesh Invoice (11-22) [NEW page] | R | R | R | — ("Expenses and suppliers are not read yet") | — | — | — | — | — | — | **No** | ~4 h + weekly; first 3 mo + open invoices, then 24 mo | Not stated | Starter+ | **beta** |
| Priority (11-09) | R (final tax invoices, invoice-receipts, receipts) | R | R (tax invoices) | R β | R β | R β | R β (P&L + balance sheet) | R β | R β | — | No | ~hourly + weekly | Not stated | Pro+ | **beta** |
| SAP Business One (11-03) | R (A/R invoices, credit memos) | R | R | R | R (A/P invoices, credit memos) | R | R (summed from journal entries; closing worked back from today's balance) | R | R (average cost) | — | No | ~hourly + weekly | Not stated | Pro+ | **beta** |
| Rivhit (11-28) | R (incl. proformas, quotes) | R | R | R β | R β | R β | R β, **P&L accounts only** | R β | R β | — | No | **3/day** (twice + pre-briefing) + weekly | **Yes**: ~1,300 actions/mo in the example; module ₪199+VAT includes 2,000; ₪0.062+VAT per extra action | Pro+ | **beta** |
| Pelecard (11-25) | — | — | — | — | — | — | — | — | — | Card txns only; no payouts or fees | No | ~hourly + weekly; 3 mo then up to 12 | Not stated | Pro+ | **beta** |
| Cardcom (11-25) | — | — | — | — | — | — | — | — | — | Card txns; payouts only where Cardcom clears; chargebacks not read | No | ~hourly + weekly; 3 mo then up to 12 | Not stated; Cardcom has no read-only key | Pro+ | **beta** |

Sources:
- [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- [SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- [Morning](https://docs-financy.open-finance.ai/docs/morning.md)
- [iCount](https://docs-financy.open-finance.ai/docs/icount.md)
- [Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u.md)
- [Invoice Maven](https://docs-financy.open-finance.ai/docs/invoicemaven.md)
- [AccountBook](https://docs-financy.open-finance.ai/docs/accountbook.md)
- [Yesh Invoice](https://docs-financy.open-finance.ai/docs/yeshinvoice.md)
- [Priority](https://docs-financy.open-finance.ai/docs/priority.md)
- [SAP Business One](https://docs-financy.open-finance.ai/docs/sap-business-one.md)
- [Rivhit](https://docs-financy.open-finance.ai/docs/rivhit.md)
- [Pelecard](https://docs-financy.open-finance.ai/docs/pelecard.md)
- [Cardcom](https://docs-financy.open-finance.ai/docs/cardcom.md)

**ERP-specific schema facts**
- Ledger (`GET /{id}/ledger`): one row per account per calendar month, with fields `account.{code, name, kind, group.{code, name}}`, `period` (YYYY-MM), `currency`, `debitMinor`, `creditMinor` and `closingMinor` (debit positive). `kind` ∈ asset / liability / equity / income / expense / unknown. Filters: `periodFrom`, `periodTo`, `kind`, `accountCode`. — [List ledger balances](https://docs-financy.open-finance.ai/reference/listintegrationledger.md); [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- Guide text: "A P&L sums the `income` and `expense` ledger accounts over months. A balance sheet reads the closing balances of the rest. Rivhit's ledger holds its P&L accounts only, so it has no balance sheet yet." — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- Bills support filters `status`, `supplierId`, `issuedFrom`, `issuedTo` and `openOnly`. Orders support `side`, `status`, `orderedFrom` and `orderedTo`. Inventory supports `q` and `inStockOnly`. — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- Paid-status semantics: these vary by system.
  - Rivhit treats an invoice as paid once it is closed against a receipt. Otherwise Financy applies the receipts on the customer card oldest-first.
  - SAP B1 does not read incoming payments as separate receipts, nor down-payment invoices.
  - Priority on-premise requires HTTPS on port 443, reached from IP `108.128.168.217`. After three refused sign-ins in an hour, Financy pauses for an hour.

  — [Rivhit](https://docs-financy.open-finance.ai/docs/rivhit.md); [SAP Business One](https://docs-financy.open-finance.ai/docs/sap-business-one.md); [Priority](https://docs-financy.open-finance.ai/docs/priority.md)
- Rivhit cost detail **[CHANGED from N27's ~1,200]**:
  - connect: 3 actions;
  - first sync: about 100 actions, plus 1 per supplier and 1 per customer with an open invoice;
  - everyday: 3 updates a day of 5 actions each, plus extras;
  - weekly rescan: 102 actions, plus 1 per supplier and 1 per open-invoice customer, up to 120 customers a week.

  The example (20 suppliers, 30 open-invoice customers): about 540 everyday + about 650 weekly + about 130 manual refreshes = "about 1,300 actions a month", plus about 150 in the first month. — [Rivhit](https://docs-financy.open-finance.ai/docs/rivhit.md) (upd. 2026-11-28)

**Clearing schema facts**
- Settlements (`GET /{id}/settlements`) — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
  - Fields: `status` (expected / settled), `paymentDate`, `branch` (merchant number), `payoutAccount` (last 4 digits), `currency`, and `amounts.{grossMinor, commissionMinor, vatMinor, discountMinor, chargingFeeMinor, advanceRepaymentFeeMinor, netMinor}`. A `null` amount means unknown, not zero.
  - Usage rules from the guide: never add `expected` and `settled` together; a settled payout is already in the bank balance.
- Card transactions (`GET /{id}/card-transactions`) can be filtered by `kind` (charge / refund / other), `dateFrom` and `dateTo`. — [Pelecard](https://docs-financy.open-finance.ai/docs/pelecard.md); [Cardcom](https://docs-financy.open-finance.ai/docs/cardcom.md)

**Conflicts in the sources about ERP and clearing scope**
- **ERP scope.** The OpenAPI reference pages (upd. 2026-10-21) still describe the ERP routes as "ERP (Priority, Rivhit; Pro plan and above)". The guide (11-25), the core concepts page (11-25) and the SAP page (11-03) add SAP Business One. — [List ledger balances](https://docs-financy.open-finance.ai/reference/listintegrationledger.md) vs [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- **Pro plan contents.** The help-centre plans article (upd. 2026-11-25) lists the Pro ERP as "Priority and Rivhit (beta, read-only)" without SAP. The public pricing card for Pro mentions no ERP at all, only "clearing data from Pelecard and Cardcom (beta)". — [Help: plans](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy); [financy.open-finance.ai pricing](https://financy.open-finance.ai/#pricing)
- **Clearing connectors.** The GitHub README (CLI 0.4.2, repo last pushed 2026-11-13) still lists a clearing integration "Isracard Business" that no current doc page mentions. — [financy README](https://github.com/open-finance-ai/financy)

### Inferences
- For a CFO product, the ERP connectors are the only Financy route to GL, AP or supplier data. All three are beta, and the reference docs lag the guides by about a month. Treat SAP B1 coverage as newer and less proven than Priority.
- Morning, iCount, Invoice4U and the other invoicing systems publish no source-side API cost. That is not evidence the cost is zero, only that the vendor does not meter it, or Financy does not say.
- Invoice Maven cannot link a receipt to an invoice through its API, so a Financy-issued receipt leaves the invoice open in Invoice Maven itself. That limits draft usefulness there. — [Invoice Maven](https://docs-financy.open-finance.ai/docs/invoicemaven.md)

### Gaps
- Per-connector values of `capabilities.streams` and `capabilities.actions`, meaning which actions are "beta" for which system, are only returned live by the catalog endpoint. They are not published statically.
- Source-API call counts for Morning, iCount, Invoice4U, Invoice Maven, AccountBook, Yesh Invoice, Priority, SAP B1, Pelecard and Cardcom are not documented.
- The IEC (household electricity) connector is out of scope and was not read.

---

## KQ3 — Write side: draft "proposals", approval URL, who approves, idempotency, limits; any journal-entry or expense write to SUMIT?

### Takeaway
The only write path is a draft ("proposal") of one of five actions: credit note, receipt, tax invoice, invoice-receipt, or customer. It goes into an invoicing system and is issued only after the human user approves it on a Financy page, unless that user has switched the system to "Full access" for external AI apps.
- There is no action for journal entries, expenses, supplier invoices or batches, for SUMIT or any other system.
- The sources disagree on whether SUMIT drafts are supported (four-way conflict below). Treat SUMIT issuance as documented but unverified.

### Cited Findings

**Endpoint and request body (`POST /integrations/{integrationId}/proposals`; reference upd. 2026-10-21)**
- `action` enum: `create_credit_note`, `create_receipt`, `create_tax_invoice`, `create_invoice_receipt`, `create_customer`. There is no other action. — [Create a draft](https://docs-financy.open-finance.ai/reference/createintegrationproposal.md)
- Item fields per action:
  - **credit note**: `targetDocumentId`, `amountMinor` (absent = credit what remains), `reason` (1–120 chars), `recipients` (up to 3 e-mails; absent = no e-mail).
  - **receipt**: `targetDocumentId`, `amountMinor`, `withholdingMinor`, `payment.{method ∈ bank_transfer / cash / cheque / card / other, date, reference}`, `recipients`.
  - **tax invoice / invoice-receipt**: `counterpartyId`, which must be an existing active customer, otherwise create one first; `lines[].{description, quantity, unitPriceMinor}`; `pricesIncludeVat`; `dueDate`; `payment`, which is required for an invoice-receipt; `recipients`.
  - **customer**: `name`, `businessTaxId` (9 digits), `email`, `payTermsDays` ∈ 0 / 30 / 45 / 60 / 90 / 120.
  - Optional `clientReference` (1–120 chars).

  — [Create a draft](https://docs-financy.open-finance.ai/reference/createintegrationproposal.md)
- Limits:
  - 1–50 items per draft (`422 PROPOSAL_TOO_LARGE`);
  - all or nothing: "when any item does not resolve or prepare, nothing is stored";
  - 20 drafts per user per hour (`429 PROPOSAL_THROTTLED`);
  - the draft expires 24 hours after creation unless approved.

  — [Create a draft](https://docs-financy.open-finance.ai/reference/createintegrationproposal.md)
- Idempotency: an `Idempotency-Key` header of up to 255 chars, "scoped to your API client and user". The same key with the same body returns the first answer, refusals included, with `Idempotent-Replayed: true`. The same key with a different body returns `409 IDEMPOTENCY_KEY_REUSED`. `409 IDEMPOTENCY_IN_PROGRESS` also exists. — [Create a draft](https://docs-financy.open-finance.ai/reference/createintegrationproposal.md)
- Content refusals: `422 PROPOSAL_INVALID`, `CREDIT_EXCEEDS_REMAINING` and `CREDIT_VAT_RATE_UNSUPPORTED`. `details.items` names each refused item with a `reason`, e.g. `not_found`, `not_creditable` or `inactive`. — [Create a draft](https://docs-financy.open-finance.ai/reference/createintegrationproposal.md)
- Other enum values present without descriptions include `ALLOCATION_NUMBER_NOT_CONNECTED`, `TARGET_IN_OTHER_PROPOSAL`, `STALE_DATA`, `PARTIAL_CREDIT`, `REMAINING_BASED_ON_KNOWN_LINKS`, `RECIPIENT_NOT_ON_CUSTOMER_RECORD` and `PROPOSAL_HASH_MISMATCH`. They appear only in the error enum, so their exact triggers are unpublished. — [Create a draft (OpenAPI enum)](https://docs-financy.open-finance.ai/reference/createintegrationproposal.md)

**Response, lifecycle and approval**
- A `201` returns `proposal` with these fields — [Create a draft](https://docs-financy.open-finance.ai/reference/createintegrationproposal.md):
  - `status: pending_approval`;
  - `hash`, the "hash of the frozen draft, which the approval in Financy is bound to";
  - `expiresAt`;
  - `items[].preview`, "exactly what the user is shown to approve, derived from the frozen provider request";
  - `items[].warnings`;
  - `totals`;
  - `approvalUrl`;
  - `approval.{approvedAt, surface ∈ financy_chat / hosted_page / mcp, mode ∈ human / delegated}`. `delegated` means "issued from an AI app under Full access, with no approval in Financy".
- Statuses: `pending_approval`, `approved`, `executing`, `completed`, `partially_failed`, `failed`, `expired`, `cancelled`. — [Create a draft](https://docs-financy.open-finance.ai/reference/createintegrationproposal.md)
- Who approves: only the Financy user, inside Financy. "An API key can never approve or cancel one." A link-session with an approval purpose returns `403 APPROVAL_SURFACE_NOT_ALLOWED`. — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [Create a link](https://docs-financy.open-finance.ai/reference/createintegrationlinksession.md)
- Execution tracking: `GET /operations/{id}` returns `state` ∈ pending / executing / succeeded / failed / unknown / unresolved. "`unknown`: the provider's answer was lost and is being reconciled; never retry it yourself." The `attempts`, `result` and `error` fields are also returned. — [Get an operation](https://docs-financy.open-finance.ai/reference/getintegrationoperation.md)
- `GET /operations/{id}/document-link` returns a live link to the issued PDF on the provider's site. — [Get the issued document's link](https://docs-financy.open-finance.ai/reference/getintegrationoperationdocumentlink.md)
- Full access for external AI apps (per system, set by the user in Settings → MCP connection) — [Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u.md); [Help: SUMIT](https://help.open-finance.ai/he/articles/17656190-איך-מחברים-את-sumit-ל-financy)
  - Effect: AI apps "also issue documents and create customers … without approval in Financy"; e-mail goes only to an address already on the customer record.
  - Lifetime: the setting is valid for one year.
  - Audit: every AI-issued document is e-mailed to the user and listed under "AI app activity".
- The setting "does not limit API keys" (`GET /integrations/{id}/consent`). API keys remain draft-only regardless. — [Get an integration's AI-apps setting](https://docs-financy.open-finance.ai/reference/getintegrationconsent.md)
- MCP and CLI draft tools: `draft_receipt`, `draft_invoice`, `draft_invoice_receipt` and `draft_credit_note`. No customer-draft tool is listed, though the REST API has `create_customer`. — [CLI & AI agents](https://docs-financy.open-finance.ai/docs/cli.md)
- Automations "can prepare a recurring tax invoice for your approval. They never issue documents and never prepare receipts." — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- An issued document is legally binding, and a mistake can only be reversed with a credit note. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- ERPs and clearing connectors are never written to (`503 WRITES_DISABLED`). The guide lists AccountBook, Yesh Invoice, Priority, Rivhit, SAP Business One, Pelecard and Cardcom as taking no drafts. — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)

**Conflict: which systems accept drafts (dated)**
1. The Business Systems guide (upd. 2026-11-25) lists **five** systems: Invoice4U, Morning, SUMIT, iCount and Invoice Maven. Several other sources support SUMIT drafts specifically:
   - The CLI doc (upd. 2026-11-25) says drafts "work for all of them but AccountBook and Yesh Invoice". Its hosted-connector table names Invoice4U, Morning, SUMIT, iCount and Invoice Maven.
   - The SUMIT page (upd. 2026-11-28) and the Hebrew SUMIT help article (upd. 2026-11-04) describe SUMIT drafts. They do not list the other systems.

   — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [CLI & AI agents](https://docs-financy.open-finance.ai/docs/cli.md); [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md); [Help: SUMIT](https://help.open-finance.ai/he/articles/17656190-איך-מחברים-את-sumit-ל-financy)
2. The `createIntegrationProposal` reference (upd. 2026-10-21) says "Drafts are available for Invoice4U, Morning, SUMIT and iCount", which is **four**. Its `WRITES_DISABLED` list omits SAP B1, AccountBook and Yesh Invoice. — [Create a draft](https://docs-financy.open-finance.ai/reference/createintegrationproposal.md)
3. The GitHub README for CLI 0.4.2 (repo pushed 2026-11-13) says "Drafts work with Invoice4U and Morning; SUMIT and iCount are read-only for now." — [financy README](https://github.com/open-finance-ai/financy); npm `financy` latest = 0.4.2 per [registry](https://registry.npmjs.org/financy/latest)
4. The homepage FAQ, which is marketing text, says the API key gives read-only access "and if you connected Invoice4U, also preparing drafts awaiting your approval". Elsewhere on the same page it says all four invoicing systems can draft. — [financy.open-finance.ai](https://financy.open-finance.ai/)

### Inferences
- The newest and most specific sources say SUMIT drafts work. The README and homepage lag. SUMIT draft execution, including VAT, numbering and allocation-number behaviour, should still be treated as unverified until tested on a SUMIT test-track company. The error enum's `ALLOCATION_NUMBER_NOT_CONNECTED` suggests drafts can fail when the SUMIT account is not linked to the Tax Authority allocation service.
- The draft design (frozen hash-bound preview, idempotency key, all-or-nothing, operations with an `unknown` "never retry" state, 24 h expiry) is a sound pattern Rezef can copy. Delegating issuance, however, moves the approval surface and the audit trail into Financy's UI.
- "Full access" lets any connected AI app issue binding tax documents with `approval.mode = delegated`. That contradicts Rezef's "zero autonomy on irreversible actions" doctrine. Any integration should check `externalAiApps` and the org policy and refuse if the value is `full`.
- **Financy cannot replace Rezef's SUMIT write needs.** There is no journal entry, expense, supplier invoice, batch or payment write, and no write at all to ERPs.

### Gaps
- No public mapping of Financy drafts to SUMIT document types, numbering series, branches, VAT rates (`CREDIT_VAT_RATE_UNSUPPORTED` hints at limits) or e-invoice allocation requests.
- Whether creating a draft costs Financy credits is not stated anywhere.
- The "AI app activity" log has no documented API.

---

## KQ4 — Authentication and tenancy: per-user tokens, `userId`, link sessions, one API client for many businesses (accounting firm), B2B platform vs Financy plans

### Takeaway
Financy's integrations API accepts only "the Financy organization's own API key". It does not accept a B2B-platform key. Every call needs a token minted for one `userId`, and a business system can be connected only by that same Financy user typing the credentials on a hosted Financy page. The constraints for an accounting firm:
- One Financy org can hold at most 20 SUMIT integrations (Ultra) and 30 corporate bank accounts.
- The firm's clients would have to sit inside the firm's own Financy org and user.
- Anything larger is an unpublished "Enterprise" negotiation.
- The B2B platform docs contain no business-systems routes.

### Cited Findings
- Token request: `POST https://api.open-finance.ai/oauth/token` with `clientId`, `clientSecret` and `userId`, all three required. The example `expiresIn` is 86,400 s. "The token is per user (`userId`)." The values are shown in the Financy app under Settings → API access. — [Authentication](https://docs-financy.open-finance.ai/docs/authentication.md) (upd. 2026-10-22)
- "The resulting token acts on behalf of that one user… Use a separate token per user. Your organization (`orgId`) is carried in the token's claims." — [Core concepts](https://docs-financy.open-finance.ai/docs/core-concepts.md) (upd. 2026-11-25)
- Integrations "belong to a user, so every call that touches one needs a token minted with `userId` (`403 USER_ID_REQUIRED` otherwise)". "Only the Financy organization's own API key is admitted." — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [List integrations](https://docs-financy.open-finance.ai/reference/listintegrations.md)
- Scopes: `read:integrations`, `create:integrations`, `delete:integrations`, `read:integration-data`, `create:integration-actions`. The org key carries all five by default. An admin can narrow them per connector and per action, and set an IP allowlist (`403 FORBIDDEN_BY_POLICY`, `IP_NOT_ALLOWED`). — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- Policy (`GET /integrations/policy`) — [Get the organization's integrations policy](https://docs-financy.open-finance.ai/reference/getintegrationpolicy.md)
  - Fields: `connectors` (per-connector `enabled` and per-action switches), `defaultClientAccess` ∈ entitlement / none ("what an API client without its own grant gets"), and `memberRestrictions` ("Per user id, the only connectors that user may use").
  - Behaviour: "It can only narrow access, never widen it."
- `GET /integrations/access` reports what the caller can do now, after the plan, availability, scopes, client grant and policy are applied. — [Get what the caller can do](https://docs-financy.open-finance.ai/reference/getintegrationaccess.md)
- Link sessions: `POST /integrations/link-sessions` with `purpose` (connect / reconnect), `connectorId`, optional `integrationId` and `returnTo`. They return a hosted URL that "expires after 10 minutes and must be opened by the same Financy user the token names". The limit is 10 links per user per hour, and reconnect is not available for every connector (`501`). "Credentials never pass through the API." — [Create a connect or reconnect link](https://docs-financy.open-finance.ai/reference/createintegrationlinksession.md)
- Rate limit: 600 requests a minute per API client, "all user ids of the key together". — [List documents](https://docs-financy.open-finance.ai/reference/listintegrationdocuments.md)
- Integration caps per system per organisation: Starter 1, Pro 5, Ultra 20 (`403 INTEGRATION_LIMIT_REACHED`). — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- Corporate bank-account caps: Free 3, Starter 6, Pro 10, Ultra 30; Enterprise "above 30 corporate accounts" or "above 1,000 payments a month". Private accounts, including those of exempt or licensed dealers, are unlimited. — [financy.open-finance.ai pricing](https://financy.open-finance.ai/#pricing) (accessed 2026-11-29)
- Bank connections cannot be created by API on Financy. "Programmatic creation is available on the Open Finance B2B platform — contact us." — [Core concepts](https://docs-financy.open-finance.ai/docs/core-concepts.md); [Getting started](https://docs-financy.open-finance.ai/docs/getting-started.md)
- The B2B platform index (`docs.open-finance.ai/llms.txt`) has no business-systems, SUMIT or invoicing-connector routes. Its only "Integrations" guide is Salesforce OAuth2. Its accounting-adjacent routes are PCN (VAT) file uploads for loan-CRM customers. — [B2B platform llms.txt](https://docs.open-finance.ai/llms.txt)
- Hosted MCP connector tokens (scope `mcp:read`) "identify the Financy user who connected an AI client… and cannot select another `userId`". — [Core concepts](https://docs-financy.open-finance.ai/docs/core-concepts.md); [CLI & AI agents](https://docs-financy.open-finance.ai/docs/cli.md)
- **Contradiction: second user.**
  - The help centre (upd. 2026-11-02) says another user with their own login cannot be added to a Financy account. Sharing means using the same credentials.
  - The policy API exposes per-user `memberRestrictions`, and the MCP guide mentions Claude Team/Enterprise "members". Those members belong to the AI client's workspace, not to Financy.

  — [Help: two people on one account](https://help.open-finance.ai/he/articles/17887510-איך-שני-אנשים-משתמשים-באותו-חשבון-financy); [policy reference](https://docs-financy.open-finance.ai/reference/getintegrationpolicy.md); [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)
- A separate profile needs a different e-mail and its own subscription. — [Help: private and business in one profile](https://help.open-finance.ai/he/articles/17885896-חשבונות-פרטיים-ועסקיים-באותו-פרופיל-צריך-מנוי-נוסף) (from N27; not re-fetched)
- Partner programme: a referral commission of 20% of subscriptions and 50% of payment fees for one year. No white-label or multi-client console is mentioned. — [Help: partner programme](https://help.open-finance.ai/he/articles/17655396-תוכנית-השותפים-של-financy-הצטרפות-עמלות-ומשיכה) (from N27, dated 2026-10-18; not re-fetched)

### Inferences
- Under public terms, one API client can serve many businesses only if they all sit inside one Financy organisation and, in practice, one Financy user. That means 20 SUMIT files and 30 corporate bank accounts at most on Ultra. The firm, not each client, would be the Financy customer of record, and all clients would share one approval surface, one AI-apps setting per integration and one credit pool.
- A per-client structure (one Financy org per client) means one subscription, one API key and one interactive Financy login per client, plus the client's own action to connect SUMIT through a link session. That is operationally heavy for dozens of clients.
- `INTEGRATION_EXISTS_FOR_OTHER_USER`, `ACCOUNT_ALREADY_CONNECTED` and `ACCOUNT_HOLDER_MISMATCH` appear in the error enum without descriptions. They suggest a given SUMIT company may be attachable to only one Financy user, so a firm org and a client org could not both connect the same SUMIT company. This is unconfirmed.
- Rezef today uses the B2B platform for banks. The Business Systems API is not on that contract publicly, so adopting it would be a second contract and a second identity model.

### Gaps
- Whether the Business Systems API, or a multi-tenant variant of it, can be licensed under the B2B platform or Enterprise contract. Nothing public answers this.
- The exact meaning of the "member" model (`memberRestrictions`) given the help centre's single-login statement.
- Descriptions of the account-holder and duplicate-connection errors.

---

## KQ5 — Current plans and prices, what a credit buys, integrations per system per plan

### Takeaway
The pricing page (accessed 2026-11-29) confirms the brief:
- Free ₪0; Starter ₪49; Pro ₪199; Ultra ₪999 per month.
- ₪44.10, ₪179.10 and ₪899.10 are the per-month equivalents when billed annually, a 10% discount.
- Ultra carries 6,000 credits and 30 corporate accounts.
- Every paid card says "accounting system connection: Invoice4U, Morning, SUMIT or iCount".

Credits pay only for Financy's own AI chat, on-demand bank refresh and AI dashboard edits. API reads of bank data and automation runs are explicitly free. Whether integration reads, integration refreshes, drafts or MCP calls cost credits is not stated.

### Cited Findings

**Pricing page, financy.open-finance.ai (static HTML, accessed 2026-11-29)** — [financy.open-finance.ai #pricing](https://financy.open-finance.ai/#pricing) [vendor claim]

| Plan | Monthly | Annual (per-month shown) | Credits/mo | Corporate accounts | Other listed items |
|---|---|---|---|---|---|
| Free | ₪0 | — | 100 | 3 | No API key, no payments |
| Starter | ₪49 | ₪44.10 (₪529.20/yr) | 500 | 6 | 6 active automations; API key; accounting-system connection (Invoice4U, Morning, SUMIT or iCount); **[NEW]** international accounts add-on ₪49/mo for up to 5 foreign banks; payments 0.4%, min ₪0.50 |
| Pro (recommended) | ₪199 | ₪179.10 (₪2,149.20/yr) | 1,200 | 10 | Up to 5 foreign banks included; 10 active automations; payments 0.3% (min ₪0.50, max ₪3.50); accounting-system connection; Pelecard and Cardcom clearing data (beta). **No ERP mentioned** |
| Ultra | ₪999 | ₪899.10 (₪10,789.20/yr) | 6,000 | 30 | Up to 15 foreign banks included; payments 0.2% (min ₪0.50, max ₪2.70); accounting-system connection; Pelecard and Cardcom (beta). The automation count is not stated on the card |
| Enterprise | Contact | — | — | >30 | >1,000 payments/mo; volume-based fees |

- Included in all plans: unlimited private accounts, daily automatic balance refresh, 12 months of history, budgets and alerts, weekly summary, and more. — [pricing](https://financy.open-finance.ai/#pricing)
- FAQ definition of a credit **[NEW]**: credits are for chatting with Financy's AI. "A direct question costs one credit; an analysis that crosses several sources costs 3–5." Credits renew monthly. Automation runs do not consume credits and keep running at zero balance. — [pricing FAQ](https://financy.open-finance.ai/)
- The FAQ also says dashboard building or editing through Financy uses credits, while templates and manual editing are free. — [pricing FAQ](https://financy.open-finance.ai/)

**Help centre plans article (upd. 2026-11-25)**
- Lists Free, Starter (₪49), Pro (₪199) and Enterprise. **It has no Ultra tier**, and it describes Enterprise as "above 10 corporate accounts". Pro is described as including "ERP connection: Priority and Rivhit (beta, read-only)". — [Help: plans, prices and credits](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy)
- Credits are used for "AI chats" and "on-demand refresh (20 credits for all connections together)". A dashboard build is typically about 5 credits. The allowance resets every 30 days, and extra credits can be bought. — [Help: plans](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy)
- "API reads (connections, accounts, balances and transactions) and payments do not cost credits. The automatic daily refresh doesn't either." — [Help: plans](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy)

**Help: API credits article (upd. 2026-11-02)**
- Only on-demand refresh (`POST https://api.open-finance.ai/chat/chat/connections/refresh`, 20 credits per call for all connections) and AI chats cost credits, drawn from the org's single pool. — [Help: Financy API, what costs credits](https://help.open-finance.ai/he/articles/17885876)
  - Responses: `accepted` (charged); `already_running` (not charged); `402 insufficient_credits`; `409 no_refreshable_connections`.
  - Refresh cadence: automatic refresh starts at 07:00 (06:00 in winter). Free and Starter get 1 a day, Pro and Ultra 4. Starter can add refresh slots at ₪49/month each, up to 4 a day.

**Integrations per system per plan**
- Starter 1, Pro 5, Ultra 20 per system per organisation. Invoicing connectors come from Starter; ERP and clearing from Pro. — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)

**Conflicts**
- The pricing page (Ultra ₪999, Enterprise >30) disagrees with the help plans article updated the same week (no Ultra, Enterprise >10). N26 and N27 had Ultra only from docs and a third-party review. **[CHANGED]** Ultra is now confirmed on the vendor's own pricing page.
- The CLI doc's connector table still says "Plan: Starter or Pro" for MCP and CLI. The MCP guide says "Starter, Pro, or Ultra". — [CLI & AI agents](https://docs-financy.open-finance.ai/docs/cli.md); [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)
- **Invoicing connectors on Starter.** The pricing card and FAQ name four invoicing systems. The docs put seven on Starter: those four plus Invoice Maven, AccountBook and Yesh Invoice. — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- Automations: the pricing card shows Starter 6 and Pro 10, which matches N27. The Ultra cap is not confirmed on the pricing card. N27 had 10, taken from the docs and help centre.

### Inferences
- For one SUMIT-using business, Financy's SUMIT connector costs ₪49/month (Starter, monthly billing), plus about 350–450 SUMIT calls on the customer's SUMIT bill.
- For a firm consolidating clients, Ultra at ₪999/month caps out at 20 SUMIT files and 30 corporate bank accounts. Beyond that, pricing is unpublished.
- Because integration-read metering is undocumented, a cost model can only assume "no credits" with a caveat. The vendor could change it unilaterally.

### Gaps
- Whether `/integrations/*` reads, `POST /integrations/{id}/refresh`, draft creation or hosted-MCP tool calls consume credits or are separately rate-limited. The documentation is silent. This must not be read as "free".
- The price of extra credit packs.
- Enterprise terms, SLA, and per-integration pricing above Ultra.
- Ultra's automation cap on the current pricing card.
