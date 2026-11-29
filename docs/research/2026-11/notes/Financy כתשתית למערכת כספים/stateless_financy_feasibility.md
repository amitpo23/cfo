# Stateless orchestration on Financy (Open Finance) + SUMIT vs. an own thin data store — feasibility, economics and risks for an Israeli SMB / accounting-firm CFO system (as of late November 2026)

Research date: 2026-11-29. Public sources only; no sign-in, no API calls with credentials, no client names in queries. This note builds on two earlier local notes and does not repeat their full content: `docs/research/2026-11/notes/מוכנות רצף להטמעה במשרד רואי חשבון/ai_native_accounting_architecture.md` (2026-11-26, "AI-native accounting" note) and `docs/research/2026-11/notes/מתודולוגיית רצף ומקורות רשמיים/liron_eini_financy_agent_layer.md` (2026-11-27, "Financy agent-layer" note). It also uses `docs/research/2026-11/notes/מוכנות רצף להטמעה במשרד רואי חשבון/open_finance_capabilities.md` (2026-11-26) for consent and licensing background. Facts re-verified in this session are marked **[re-fetched 2026-11-29]**. Facts carried over from the earlier notes keep those notes' citations.

Labels: **[vendor]** = vendor marketing or help text; **[documented]** = developer docs / API reference; **[secondary]** = third-party summary; **[estimate]** = my calculation, with the assumptions stated.

---

## 1. Hard limits that decide feasibility — and what happens to history without an own store

### Takeaway
On their own, the limits do not block a read-only Q&A agent for **one** business: reads are free and capped at 600 requests/min. Together they rule out a no-store **system of record**. Data is a mutable vendor snapshot. Change history covers only 35 days. There is no as-of query. Data is purged within 7 days of disconnect, and bank access lapses on consent expiry and may be revoked after 6 months of non-use. SUMIT exposes only sales documents, customers and AR ageing (no ledger). So last year's figures exist only while one consent chain stays unbroken, and no past answer can be reproduced.

### Cited Findings
**Throughput and paging**
- The rate limit is "600 requests a minute **per API key**" **[re-fetched 2026-11-29, documented]**. The earlier note phrased it as "per API client across all user IDs". In both readings one key that serves every tenant shares a single 600/min ceiling. — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- Page size runs from 1 to 200 (default 50). Each user can get 10 connect links an hour (each valid 10 minutes) and prepare 20 drafts an hour (1–50 items per draft). **[re-fetched, documented]** — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)

**Freshness and refresh**
- Business-system data is stale when it is "more than 26 hours old". An integration can be refreshed once an hour (`REFRESH_COOLDOWN`); some connectors return `501`. **[re-fetched, documented]** — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [refresh reference](https://docs-financy.open-finance.ai/reference/refreshintegration.md)
- Bank data is "a snapshot from the last fetch, not fetched live on each request". Automatic refresh runs once a day on Free and Starter and four times a day on Pro and Ultra. Starter can buy extra daily slots at ₪49/month each. An on-demand refresh costs a flat 20 credits and takes about 1–2 minutes. **[documented]** — [Core concepts](https://docs-financy.open-finance.ai/docs/core-concepts.md); [Connections](https://docs-financy.open-finance.ai/docs/connections.md)
- SUMIT data via Financy is "not real time": up to about 4 hours old, on roughly 7 syncs a day plus a weekly rescan. **[documented]** — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)

**History, retention, deletion**
- The change feed (documents and customers only) keeps 35 days of changes; older cursors return `410 CURSOR_EXPIRED`. **[re-fetched, documented]** — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- No as-of parameter exists. Listings filter on the record's own dates (e.g. `issuedFrom`, `paymentFrom`). The change feed can rebuild current state but cannot reconstruct past states. The only documented `asOf` is on receivables ageing. **[re-fetched, documented]** — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [receivables reference](https://docs-financy.open-finance.ai/reference/getreceivables.md)
- When a business system is disconnected, its credential is deleted at once, the data disappears immediately and the retained copy is purged within 7 days. Reconnecting starts from scratch. The index also mentions a `dataPurgeBy` 7-day field. — [Invoice4U page](https://docs-financy.open-finance.ai/docs/invoice4u.md); [Rivhit](https://docs-financy.open-finance.ai/docs/rivhit.md); [Financy llms.txt](https://docs-financy.open-finance.ai/llms.txt)
- The terms of use (updated 02.08.2026) say data is deleted on consent withdrawal or when no longer needed. They also say access to all or part of the data may be revoked after six months without use, including not logging in to the site or app. **[re-fetched, vendor]** — [Open-Finance.ai terms of use](https://www.open-finance.ai/terms-of-use)
- History depth: about one year back on a new bank consent. SUMIT's first sync covers 24 months, Rivhit 24 months, Pelecard/Cardcom up to 12 months. — [Synchronizing transactions](https://docs.open-finance.ai/docs/synchronizing-transactions.md); [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md); [Rivhit](https://docs-financy.open-finance.ai/docs/rivhit.md)
- Bank consent "typically" expires after 90–180 days and the bank must then be relinked. Other sources state 3/6/12 months or up to about 3 years, so consent duration is in conflict across sources. — [Financy MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md); conflict documented in local `open_finance_capabilities.md`
- Card records are provisional (`BOOKED` may be replaced under a different `id`), and documents carry `deleted` / `deletedAt` flags. — [Synchronizing transactions](https://docs.open-finance.ai/docs/synchronizing-transactions.md); [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)

**Identity, connection creation, plan caps**
- One token acts for one `userId`; an integrations token without `userId` returns `403 USER_ID_REQUIRED`. An MCP token cannot select another user. — [Authentication](https://docs-financy.open-finance.ai/docs/authentication.md); [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- Bank connections can be created only in the Financy UI; programmatic creation exists only on the separate B2B platform, "by contacting" the company. Business systems connect through a hosted 10-minute link session where the user signs in and types credentials. — [Connections](https://docs-financy.open-finance.ai/docs/connections.md); [link-session reference](https://docs-financy.open-finance.ai/reference/createintegrationlinksession.md)
- **Plan caps conflict between sources (see §3).** The official help article, re-fetched today, lists Free (3 business accounts), Starter (6), Pro (10) and Enterprise (more than 10), with no Ultra. A secondary review lists Ultra at 30. The dev docs refer to "20 on Ultra" integrations per system. **[re-fetched]** — [Help: plans](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy); [financa.co.il review](https://financa.co.il/financy-סקירה-וחוות-דעת-האם-זו-הדרך-החדשה-לנה/); [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)

**What the data model lacks**
- SUMIT via Financy exposes sales documents, customers and AR ageing only. It has no expenses, suppliers, journal, accounts, VAT reports or batches. No connector exposes a trial balance or journal lines; ERP "ledger" data is monthly per-account balances only (Priority/SAP B1 beta; Rivhit P&L only). — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md); [ledger reference](https://docs-financy.open-finance.ai/reference/listintegrationledger.md)

### Inferences
- **What happens to last year's transactions without an own store** (assembled from the facts above):
  - Bank lines older than about 12 months before the consent date were never fetched.
  - Lines inside the window survive only while the consent is renewed without a gap and the account is used at least every 6 months.
  - A lapse, disconnect or plan downgrade can lose the history, with a purge within 7 days for business systems.
  - Reconnecting re-fetches only about 1 year of bank data and 24 months of SUMIT data.
  - Annual work (comparatives, annual report, year-over-year analysis) therefore depends on an unbroken vendor relationship, not on anything the product controls.
  - Even with an unbroken consent, "what did the data say on the day we filed / approved" cannot be answered, because only current state plus 35 days of changes exists.
- The 26-hour stale flag and the 4×/day bank cron set a freshness ceiling a no-store design cannot beat. A store adds nothing on freshness either. A store wins on history, reproducibility and joins, not on currency.
- Throughput is not the binding limit for a single business: 600/min ≈ 120,000 rows/min at 200 per page. It becomes binding when one key serves many tenants and every chat turn re-pages history (see §3).

### Gaps
- Whether "600/min per API key" is also counted per organisation, and whether hosted-MCP reads are metered or rate-limited, is not documented.
- No versioning or deprecation policy and no public changelog for the Financy API was found (the Business Systems API page says nothing on versioning). **[re-fetched]**
- Retention after consent *expiry* (as opposed to revocation) is not specified.

---

## 2. Multi-tenant fit: can one firm run dozens or hundreds of client businesses through Financy? Contracts, consent and licensing

### Takeaway
**Not on self-serve Financy: the terms forbid it outright, before any technical limit applies.** The 02.08.2026 terms of use confine Financy to the subscriber's own personal or business use. They forbid connecting your clients' or any end users' accounts and state that Financy is not infrastructure for financial-information services to third parties. Professionals may connect a client's account only with a valid power of attorney plus the holder's explicit consent. A licensed financial-information provider needs a separate written commercial agreement, and a licence alone grants no such right. A firm-scale product therefore needs a negotiated contract (B2B platform or Enterprise) and, depending on structure, its own licensing analysis. Building on Financy does not by itself remove the licensing question.

### Cited Findings
**Terms of use (Open-Finance.ai, last updated 02.08.2026) [re-fetched 2026-11-29]** — [terms of use](https://www.open-finance.ai/terms-of-use)
- Scope covers the website and all services, including the Financy AI app, open-banking services and WhatsApp/client-journey offerings. No separate API or B2B terms appear on the page.
- Use is restricted to your own use ("לשימושך האישי או העסקי שלך בלבד").
- The subscriber undertakes not to use Financy "לצורך חיבור חשבונותיהם של לקוחותיך" (to connect the accounts of your clients).
- "שירות Financy אינו מהווה תשתית למתן שירותי מידע פיננסי לצדדים שלישיים" (Financy is not infrastructure for financial-information services to third parties).
- An accountant, lawyer or other professional may connect an account only with "ייפוי כוח או בהרשאה תקפה" (a power of attorney or valid authorisation), plus the account holder's explicit, informed consent to the connection and to processing.
- A licensed provider may use Financy only where it has signed a separate written commercial agreement with Open Finance; "רישיון כשלעצמו, ללא הסכם כאמור, אינו מקנה זכות שימוש" (a licence alone, without such an agreement, grants no right of use).
- Commercial use of the site is prohibited. Copying, distributing or publishing any part of the information needs prior written permission. Nothing specific is said about building competing or derived products, reselling or caching.
- The operator may change content, services and terms at its sole discretion "וללא התחייבות למתן הודעה מוקדמת" (without committing to prior notice). Continued use counts as acceptance.
- Service is "AS IS" with no SLA. Governing law is Israeli, with exclusive jurisdiction in Tel Aviv. Data residency is not addressed.

**Platform / commercial channel**
- The B2B platform (docs.open-finance.ai) offers programmatic consent journeys, including business accounts (`psuCorporateId`, `allowBusiness`) and WhatsApp link delivery. Its public index has no pages on accounting-system integrations, MCP, pricing or white-label, and no public B2B pricing was found. — [platform llms.txt](https://docs.open-finance.ai/llms.txt); local `open_finance_capabilities.md`
- Financy's partner programme (18 Oct 2026) is a referral scheme: 20% of subscriptions and 50% of payment fees for one year. White-label and multi-client management are not mentioned. — [Help: partner programme](https://help.open-finance.ai/he/articles/17655396-תוכנית-השותפים-של-financy-הצטרפות-עמלות-ומשיכה)
- A separate profile requires a different e-mail address and its own subscription. — [Help: private and business accounts](https://help.open-finance.ai/he/articles/17885896-חשבונות-פרטיים-ועסקיים-באותו-פרופיל-צריך-מנוי-נוסף)

**Consent model (per business, per bank)**
- No representative consent exists. Each company, through an authorised signatory and after a bank-side pre-authorisation step, approves access per bank and re-approves on expiry. — [Bank of Israel open-banking Q&A, 31 Dec 2023](https://boi.org.il/media/0vsju2fr/%D7%A9%D7%90%D7%9C%D7%95%D7%AA-%D7%95%D7%AA%D7%A9%D7%95%D7%91%D7%95%D7%AA-31122023.pdf) (older; via local `open_finance_capabilities.md`); [FamilyBiz help centre](https://intercom.help/FB_help/he/articles/9545551-%D7%94%D7%A7%D7%9E%D7%AA-%D7%94%D7%A8%D7%A9%D7%90%D7%94-%D7%9C%D7%91%D7%A0%D7%A7%D7%90%D7%95%D7%AA-%D7%A4%D7%AA%D7%95%D7%97%D7%94-%D7%91%D7%97%D7%A9%D7%91%D7%95%D7%9F-%D7%97%D7%91%D7%A8%D7%94-%D7%91%D7%A0%D7%A7-%D7%94%D7%A4%D7%95%D7%A2%D7%9C%D7%99%D7%9D)

**Licensing**
- Open Finance Ltd states it holds an Israel Securities Authority licence for financial-information services and payment initiation, granted 28.02.2023 (registry not checked). — [Help: security, privacy, licensing](https://help.open-finance.ai/he/articles/16007980-אבטחת-מידע-פרטיות-ורישוי-ב-open-finance)
- The Financial Information Service Law is התשפ"ב-2021 (enacted 4 Nov 2021, in force 14 Jun 2022). A wiki summary states that "עיסוק במתן שירות מידע פיננסי מחייב קבלת רישיון" (engaging in a financial-information service requires a licence from the Securities Authority). **[secondary: wiki summary, not the statute]** — [המכלול: חוק שירות מידע פיננסי](https://www.hamichlol.org.il/%D7%97%D7%95%D7%A7_%D7%A9%D7%99%D7%A8%D7%95%D7%AA_%D7%9E%D7%99%D7%93%D7%A2_%D7%A4%D7%99%D7%A0%D7%A0%D7%A1%D7%99)
  - The same summary says a licensee may pass a client's financial information, with the client's explicit written consent and only as needed, to a financial institution, to "a representative (e.g. an accountant or tax adviser) who has given a written undertaking", or to another service provider.
  - It lists sanctions of up to ₪5 million in monetary penalties and up to two years' imprisonment.
  - It defines "financial information" as information held by a data source about the client's activity there, excluding analysis the source itself produces.
- Search results surfaced a Capital Market Authority procedure for "approval" (instead of a licence) for already-licensed financial-service providers (credit, deposit-and-credit, payment initiation) and an exemption for institutional bodies. **These were search hits only and were not read.** — [gov.il notice 2022-9-22](https://www.gov.il/BlobFolder/dynamiccollectorresultitem/2022-9-22-notice/he/api_institution_2022-9-22_pdf.pdf); [Shibolet: draft exemption regulations, 29.11.23](https://shibolet.com/wp-content/uploads/2023/12/מסמך-לפרסום-להערות-ציבור-תקנות-הפטור-וצו-לתיקון-התוספת-השביעית-29.11.23.pdf)
- Morning (Green Invoice) holds its own ISA licence; it was among the first four, in September 2022. — [Morning magazine, 31 Jan 2023](https://www.greeninvoice.co.il/magazine/financial-information-service-law/) (older, company-authored)

### Inferences
- **The terms decide option (c) for accounting firms.** A product where the firm, or the product on the firm's behalf, links many client businesses into one Financy account, or uses Financy to serve financial-information outputs to clients, conflicts with the terms in four ways:
  - the own-use clause;
  - the "no clients' accounts" clause;
  - the "not infrastructure for third parties" clause;
  - the "commercial use" restriction.
- The power-of-attorney carve-out lets a professional connect one client's account to Financy. It does not license building a multi-client service on top of it.
- **Technical multi-tenancy is also poor on self-serve:**
  - Tokens are per user.
  - In practice each client business needs its own Financy organisation and subscription. What forces this is the terms' own-use clause, not a documented technical limit: the plan caps count business *accounts*, and nothing fetched says one subscription cannot technically hold several legal entities. A separate profile needs a separate e-mail and subscription.
  - Business-account caps are 6/10 per plan, with anything more at Enterprise.
  - Integrations are capped per system (1/5/20).
  - Bank links can only be made in the UI.
  - All of a firm's tenants share one 600/min key ceiling.
  - Even the "each client opens their own Financy and gives us their API key" variant means collecting client secrets. Those keys are minted for the client's own use under the terms, and rotation is in-app only.
- **Licensing (this needs counsel):**
  - From the secondary summary, the statute's model is "licensee → client", with onward transfer to a *representative* only under the client's written consent and the representative's written undertaking.
  - That supports a route where an accounting firm (or its software) receives client data **from** a licensee as a representative. It does not support the idea that a product built on a licensee is itself exempt.
  - Whether a product that analyses the data and gives clients insights, comparisons or recommendations is itself "engaging in a financial-information service" (and so needs a licence or approval) is a legal question this research could not settle.
  - The Financy terms add a contractual layer on top: even a licensed product needs a separate commercial agreement.
  - **Conclusion:** Financy does not relieve the product of licensing analysis. A B2B platform contract with Open Finance, under which Open Finance is the licensee and the product or firm is a documented recipient, is the plausible structure. It is a negotiation, not a self-serve build.
- The product's current integration uses the B2B platform, not Financy self-serve (local notes). Option (b), "replace parts with Financy", should therefore mean adding Financy Business-Systems features **under the existing or an extended commercial agreement**, not moving clients onto Financy consumer subscriptions.

### Gaps
- The statute's exact definition of "שירות מידע פיננסי", the exemption regulations (draft 29.11.23) and their final status, and whether an analytics product receiving data via a licensee needs its own licence or approval were not read in primary form.
- B2B platform contract terms (pricing, onward-transfer rights, white-label, whether Business-Systems API is included, SLA) are not public.
- The terms do not mention API or developer use explicitly, so it is unclear whether API-key use falls under the same own-use restriction. The plain reading of the own-use and third-party clauses suggests it does.

---

## 3. Cost model per client business

### Takeaway
On self-serve Financy the vendor cost per client business is one subscription each: Starter ₪49 or Pro ₪199 a month, more for extra refresh slots or Enterprise. Financy's SUMIT sync also consumes about 350–450 of the client's own billed SUMIT calls a month. Neither cost is the swing factor. The swing factor is LLM tokens if the design re-fetches and re-reads rows on every question: on Sonnet 5.5, roughly $1–5 per analytic question versus about $0.01 when code pre-aggregates or reads a store **[estimate]**. A no-store design stays cheap only if each tool fetches and aggregates in code server-side. That approach rebuilds a transient store on every call and pays in latency and API calls instead of tokens.

### Cited Findings
**Financy plans (official help article, re-fetched 2026-11-29; marked "updated this week", no exact date)** — [Help: plans, prices and credits](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy)
| Plan | ₪/month | Credits/month | Business-account cap | Payment fee | Integrations |
|---|---|---|---|---|---|
| Free | 0 | 100 | 3 | no payments | none; no API key |
| Starter | 49 | 500 | 6 | 0.4%, min ₪0.50 | one invoicing family (Invoice4U / Morning / SUMIT / iCount); API key |
| Pro | 199 | 1,200 | 10 | 0.3%, min ₪0.50, max ₪3.50 | + ERP (Priority, Rivhit, beta, read-only) and clearing (Pelecard, Cardcom, beta) |
| Enterprise | by contact | — | more than 10 | custom | — |
- The help-centre summariser garbled the connector names ("Rentabilis", "Plakart"). The developer docs identify them as Rivhit and Pelecard. — [Priority](https://docs-financy.open-finance.ai/docs/priority.md); [Pelecard](https://docs-financy.open-finance.ai/docs/pelecard.md)
- Credits are spent on Financy's own AI chat, manual refresh (20) and AI-built dashboard edits (about 5). **Not charged:** API reads of connections, accounts, balances and transactions; payments; the automatic daily refresh. MCP reads are not mentioned. Annual discount exists, amount not shown. — [Help: plans](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy)
- **Conflict:** an Ultra tier appears in the developer docs (e.g. "20 on Ultra" integrations per system; 4 refreshes/day) and in a secondary review (Ultra ₪999, 6,000 credits, 30 business accounts, dated 2026-11-08). The official plans article lists no Ultra today. — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [financa.co.il review](https://financa.co.il/financy-סקירה-וחוות-דעת-האם-זו-הדרך-החדשה-לנה/) **[secondary, affiliate-linked]**
- Extra automatic bank refresh slots on Starter cost ₪49/month each, up to 4/day. — [Connections](https://docs-financy.open-finance.ai/docs/connections.md)

**SUMIT quota consumed by Financy's connector (vendor numbers)** — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- Calls run on the customer's own SUMIT API key; SUMIT counts every call, and overage is billed on the customer's SUMIT invoice; Financy does not charge for it.
- Call budget:
  - connect: 2 calls;
  - first sync: 1 per month + 1 per 500 documents + about 1 per 1,000 for links/VAT split;
  - daily updates: about 7 a day;
  - weekly rescan: about 30;
  - issuing a document: a few calls per document.
- Vendor total: **about 350 calls/month for a small business, about 450 at ~100 documents/month.**
- If SUMIT blocks the account for exceeding billed actions, every call fails until the limit is raised.
- SUMIT's own help centre (as compiled in the repo's KB) says every API call is a billed "action" from the monthly allowance, with per-action debt beyond it. The KB also records a separate rate limit of about 100 calls/minute (temporary block) and says drafts do not count as billed actions. — local `docs/SUMIT_KNOWLEDGE_BASE.md` §24–26 (compiled 2026-07-13 from help.sumit.co.il)

**LLM prices (Anthropic, re-fetched 2026-11-29)** — [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- Prices per million tokens (input / output; cache hit):
  - Sonnet 5.5: $2 / $10; cache hit $0.10.
  - Haiku 5.5: $0.10 / $0.50 for prompts up to 100k tokens; $0.50 / $2.50 above.
  - Opus 5.5: $4 / $20.
- A 5-minute cache write costs 1.25× base input.
- Claude 4.7+ models use a tokenizer that produces "approximately 30% more tokens" for the same text.
- Tool definitions and tool results count as input tokens.
- Batch API discount is 50%.
- US-only inference costs a 1.1× multiplier.

### Inferences
**Per-client vendor cost [estimate]**
- Basis: one subscription per client business. This follows from the terms' own-use and no-client-accounts clauses (§2), not from the plan caps, which count business accounts.
- A minimal SMB client (one bank, SUMIT, daily refresh) needs Starter at ₪49/month.
- A client wanting 4 daily bank refreshes needs Starter plus three slots (₪49 + 3×₪49 = ₪196) or Pro at ₪199.
- An ERP or clearing client needs Pro at ₪199.
- An accounting firm with 100 clients would pay ₪4,900–19,900/month in Financy subscriptions alone, if the terms allowed it (they do not; see §2).
- The Enterprise price is unknown.

**SUMIT cost [estimate]**
- 350–450 calls/month is a meaningful share of a small SUMIT allowance. As one example, the test-track allowance recorded in the KB is about 400 API calls/month (`docs/SUMIT_KNOWLEDGE_BASE.md` §28א).
- On a small plan, running Financy's connector *in addition to* the product's own SUMIT sync can push the client into overage or a block.
- Financy does not reduce SUMIT spend for the expense, books and VAT side, because it does not read that side at all.
- The SUMIT per-action overage price is not in the sources (see Gaps).

**LLM cost per question [estimate; all assumptions explicit]**
- Assumptions:
  - Business with about 400 bank lines/month.
  - Question needs 6 months: "supplier spend this quarter vs last quarter, top movers".
  - About 150 tokens per transaction row as JSON with a Hebrew description (assumption; the Hebrew inflation and the 30% tokenizer uplift are folded in, not separately sourced).
  - Page size 200.
- (A) **No store, model reads raw rows:**
  - 2,400 rows ≈ 360k input tokens across 12 pages.
  - In an agent loop each page is a tool turn that re-sends the growing context: about 12×13/2 × 30k ≈ 2.3M input tokens uncached, about $4.7 on Sonnet 5.5.
  - With prompt caching: roughly 360k cache writes (about $0.9) plus cache reads (about $0.2), so about $1.1.
  - Output is small (about $0.02).
  - Haiku 5.5 would be priced at the >100k tier, about $0.2–1.2.
  - Reliability of model arithmetic over 2,400 rows is poor regardless of price (see §5 benchmark evidence in the earlier note).
- (B) **No store, tool aggregates in code** (server fetches 12 pages, sums by supplier, returns about 2k tokens): about $0.01 per question on Sonnet 5.5. It costs 12 Financy calls and seconds of latency per question, and repeats the full fetch every time.
- (C) **Own store with pre-computed aggregates:** about $0.01 per question; zero Financy calls at question time.
- Monthly at 100 analytic questions per client: A ≈ $110–470; B or C ≈ $1–2.
- Conclusion: the economic gap is not "store vs no store" but **"rows in context vs computation in code"**. B is a store that is rebuilt and discarded on every request. It works only for questions answerable from current state within the retained window.
- Shared-ceiling check for B: 100 firm clients × 20 questions/hour × 12 calls = 24,000 calls/hour ≈ 400/min, which is close to the 600/min per-key ceiling at peak.

### Gaps
- SUMIT's per-action overage price and plan allowances were not found in public sources or in the local KB. The repo's memory notes mention a test-track allowance but no commercial price list.
- Enterprise and B2B pricing for Financy/Open Finance is unpublished.
- No evidence was found to confirm or date "prices visibly changed in 2026" beyond the Ultra discrepancy above. No archived earlier price page was retrieved.
- Token counts per Hebrew transaction row were not measured (no code execution against real payloads in this task).

---

## 4. Capability gaps of a no-store design — and where state could live without "our DB"

### Takeaway
Everything that makes the product a bookkeeper or CFO rather than a viewer is **state the vendors do not keep**:
- reconciliation links and decisions;
- classifications and overrides;
- approvals with the payload as approved;
- audit trail and evidence snapshots;
- VAT period locks;
- journal / trial balance for SUMIT clients;
- allocation-number matching against the Tax Authority;
- budgets, forecast versions and forecast-vs-actual.

Financy exposes no write endpoints for tags, notes or categories. Writing state into SUMIT means writing into the books. Files and spreadsheets are a database by another name. A no-store design is therefore a design where this state either does not exist or lives in an unaudited place.

### Cited Findings
- Financy's full API index shows the only write operations:
  - create payment / initiate payment;
  - create and delete merchant;
  - delete connection;
  - on-demand refresh;
  - business-system link sessions, rename, disconnect, refresh;
  - drafts (proposals) for invoicing documents.

  There is **no endpoint to write a category, tag, note or match onto a bank transaction or document**; the category taxonomy is read-only (`GET /v2/data/transaction-categories`). **[re-fetched, documented]** — [Financy llms.txt](https://docs-financy.open-finance.ai/llms.txt)
- No documented API field joins bank transactions to documents. "Looks paid" is an app feature that does not change the invoicing system. — [receivables reference](https://docs-financy.open-finance.ai/reference/getreceivables.md); [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- No connector exposes journal entries, a trial balance, VAT reports, expense documents (for invoicing systems) or bank-reconciliation status. — [ledger reference](https://docs-financy.open-finance.ai/reference/listintegrationledger.md); [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- Financy guides disclaim tax and bookkeeping decisions: the agent "does not decide tax deductibility". — [Base44 guide](https://docs-financy.open-finance.ai/docs/connect-base44-superagent-to-financy-and-whatsapp.md)
- An issued tax document is legally binding and reversible only by a credit note. Financy's "Full access" switch lets external AI apps issue documents without approval. — [Invoice4U page](https://docs-financy.open-finance.ai/docs/invoice4u.md)
- Even a pure pass-through MCP architecture guide (vendor of a unified API) says every `tools/call` must be logged with tool name, account ID, request ID, latency and upstream status, because "you need that audit trail" when a customer disputes an agent action. Its only cache is a 24-hour idempotency cache for writes. — [Truto, 2026-04-07](https://truto.one/blog/how-to-connect-ai-agents-to-xero-and-quickbooks-mcp-server-architecture-guide/) **[vendor]**
- Closed-period edits are "the single biggest source of variance drift". Integrity should be checked by comparing a trial balance per account, which presupposes a stored copy. — [Apideck guide](https://developers.apideck.com/guides/syncing-accounting-data-at-scale)
- Digits' Write MCP requires human review for actions in **locked periods**, a period-lock state held by the ledger owner. — [CPA Practice Advisor, 13 Oct 2026](https://www.cpapracticeadvisor.com/2026/10/13/digits-launches-write-mcp-the-safe-way-for-ai-agents-to-do-accounting/191655/)

### Inferences
**Gap-by-gap: where could the state live without an own DB?**
| State | Vendor keeps it? | Possible no-DB home | Problem |
|---|---|---|---|
| Bank ↔ document reconciliation links + who approved | No (Financy has no join; SUMIT reconciliation not exposed via Financy) | SUMIT bank-reconciliation / receipts (writing receipts into the books) | Writing into the ledger is the irreversible action itself; it cannot hold *proposed* or *rejected* matches or confidence |
| Classifications / overrides (VAT claim %, deductibility, vehicle rules) | No | SUMIT expense documents and accounts (only once filed); Financy categories (no API write) | Pre-filing judgement and its rationale have nowhere to live; there is no API write for categories/tags (app UI not checked) |
| Approvals with the payload as approved, provider read-back | Financy keeps its own draft statuses (24 h expiry) and an "AI activity log" of unknown exportability | Financy drafts (invoicing docs only) | Covers only invoice drafts; nothing for journal, batch, VAT or payments approvals |
| Audit trail / evidence snapshot behind each answer or filing | No (mutable snapshot, 35-day change feed, purge on disconnect) | Files (PDF/JSON) in a drive; e-mail to self | That is a store: unindexed, unqueryable, with no tenancy controls; still "our data at rest" for privacy purposes |
| VAT period locks / filing status | SUMIT has period closing internally; not exposed via Financy | SUMIT itself | Readable only through SUMIT's own API (billed per action), and not all state is exposed |
| Journal / trial balance for SUMIT clients | Not via Financy | SUMIT API directly | Back to direct SUMIT calls; no gain from Financy |
| Allocation-number (חשבונית ישראל) matching vs Tax Authority | No | None | Requires joining Tax Authority data with documents and bank: a cross-source join |
| Budgets, forecast versions, forecast-vs-actual | No | Spreadsheet per client | A database by another name, with no versioning discipline |
| Cross-client firm cockpit (deadlines, status) | No | — | Inherently cross-tenant state |

**Mapping to the three options**
- **(a) Keep the current product with its own store.** The gaps above are exactly what the store holds today, so this option has no capability loss. The cost is custody liability (privacy, security) and running sync, which this product already pays.
- **(b) Replace parts with Financy.** Delegable parts:
  - read-only ERP coverage (Priority / SAP B1 / Rivhit monthly balances, AP/AR, orders, inventory);
  - card-clearing settlements (expected vs settled);
  - cross-system AR ageing for non-SUMIT invoicing systems.

  These should be **synced into the product's own tables** on Financy's cadence, under a commercial agreement (§2). Not delegable: everything in the table above.
- **(c) Separate Financy-based project with no store.** Feasible only as a single-business, read-only Q&A or alerts companion: personal or SMB "my bank and receivables in Claude". It cannot be the bookkeeping or firm product. That segment is also what Financy itself serves (in-app agent, MCP connectors, dashboards), so (c) competes head-on with the supplier.

### Gaps
- What Financy's "AI activity log" records and whether it is exportable is undocumented.
- Whether SUMIT exposes period-lock or VAT-closing status via its own API was not checked in this task. The local SUMIT KB and swagger would be the place to verify.

---

## 5. Precedents: thin agents over open-banking / ledger APIs — did any keep zero own state, and what did they learn?

### Takeaway
No production finance product found keeps zero state. The "no own DB" demos (Financy's Grok Bot, Jev demos, Claude live dashboards, Brazil's Cumbuca Open Finance MCP) are single-user, read-only and sit on top of an intermediary that does keep a store. The same vendors' own lessons point the other way:
- Financy's CTO cut a $120/day live-query bill by moving to cache-plus-schedule.
- Plaid tells developers to patch sync results into their own database.
- Intuit keeps its MCP invite-only and says it may charge for it later.
- Reporting and FP&A layers (Fathom, Datarails, Agicap) all copy data first.

### Cited Findings
**Financy's own demos (vendor-owned store + thin agent)**
- Grok Bot finance bot: read-only Financy MCP. It states the bot's memory is not a source of truth and balances must be re-checked every time. — [Substack, 20 Oct 2026](https://elironginy.substack.com/p/438) **[vendor]**
- Jev demos: code does counting and arithmetic, a calibrated classifier decides (auto-accept above 0.9, the rest to a review queue), and the model only writes summaries. The classifier processes data in the US, which conflicts with Israeli/EU data rules, so it is not used in production. — [Substack, 5 Oct 2026](https://elironginy.substack.com/p/jev) **[vendor]**
- "Live dashboard in Claude": an artifact calls Financy on every open with the viewer's permissions. Responses are **cached in the browser** and shown first, then refreshed. Totals may double-count transfers, refunds and card payments. — [Help: live dashboard in Claude](https://help.open-finance.ai/he/articles/17230924-איך-בונים-ב-claude-דשבורד-פיננסי-חי-שמתעדכן-מ-financy) **[vendor]**
- Open Finance's own analytics: BigQuery at about $250/day, of which about $120/day came from a dashboard in direct-query mode. The fix was an in-memory cache with a refresh schedule. — [Substack, 17 Apr 2026](https://elironginy.substack.com/p/5fb) **[vendor, first-hand]**

**Abroad**
- Cumbuca "Open Finance MCP" (Brazil, 2026) advertises no stored data and real-time queries, with one bank source per user and about five queries/day in its MVP. — [Product Hunt](https://www.producthunt.com/products/open-finance-mcp) **[vendor]**
- Plaid's Transactions sync guide: "Updates returned by /transactions/sync can be patched into your database", after retrieving all available updates. **[re-fetched]** — [Plaid sync migration guide](https://plaid.com/docs/transactions/sync-migration/)
- Intuit (Connect, 27–28 Oct 2026):
  - The hosted QuickBooks MCP server is an invitation-only pilot for App Partner Program partners.
  - Intuit "reserves the right to change functionality or charge for any MCP server functionality in the future".
  - The repo recommends the REST API for deterministic, code-driven integrations.
  - Builder-tier apps are blocked after 500,000 CorePlus calls/month.
  - Partner fees run up to US$4,500/month (Platinum).
  - QuickBooks invoice creation in ChatGPT and Claude is GA, with user review before sending.

  — [Apideck: Intuit Connect 2026](https://www.apideck.com/blog/intuit-connect-2026-quickbooks-integrations) **[secondary; competitor-authored]**
- Intuit–Anthropic partnership (Feb 2026) to build agents on the Claude Agent SDK inside Intuit's platform. — [CPA Practice Advisor, 25 Feb 2026](https://www.cpapracticeadvisor.com/2026/02/25/intuit-partners-with-anthropic-to-bring-ai-to-small-business-management/178837/)
- Xero has an official MIT-licensed MCP server (XeroAPI/xero-mcp-server). Xero limits are 60 calls/min, 5 concurrent and 5,000/day per tenant; QuickBooks allows 500/min per company. One invoice sync can take about 6 calls, so "roughly 833 invoices per day" fit before lock-out. — [Truto guide](https://truto.one/blog/how-to-connect-ai-agents-to-xero-and-quickbooks-mcp-server-architecture-guide/); [dev.to roundup](https://dev.to/grove_chatforest/accounting-bookkeeping-mcp-servers-quickbooks-xero-zoho-books-beancount-and-more-2kgg) **[secondary]**
- Third-party guides note MCP servers act only inside a chat session, with no triggers, so scheduled or event-driven work needs a separate workflow tool. — [usecarly blog](https://www.usecarly.com/blog/quickbooks-mcp/) **[secondary, search summary]**
- Layer-on-top products copy data: Fathom syncs daily; Datarails consolidates before applying AI; Agicap "continuously aggregates, reconciles, and structures"; Rutter syncs every 60 minutes. Apideck recommends live reads for current state and writes, plus "a store you control for historical analysis". — [Fathom support](https://support.fathomhq.com/en/articles/2387323-automatic-updates); [VentureBeat on Datarails](https://venturebeat.com/data/cfos-are-now-getting-their-own-vibe-coding-moment-thanks-to-datarails); [Agicap AI](https://agicap.com/en/features/ai-cash-flow-management/); [Apideck blog](https://www.apideck.com/blog/accounting-api-for-ai-agents) (carried from the AI-native accounting note)
- Some ledgers' terms restrict copying (e-conomic prohibits building a parallel database). — [Apideck blog](https://www.apideck.com/blog/accounting-api-for-ai-agents)

### Inferences
- Lessons the precedents converge on:
  1. **Latency:** pagination plus refresh (1–2 minutes on Financy) makes per-question fetching slow for anything beyond the current balance.
  2. **Cost:** live-per-view is the expensive mode at both the warehouse layer (Open Finance's own bill) and the LLM layer (§3).
  3. **Reliability:** vendors themselves warn that agent memory is not authoritative and that totals double-count. Determinism comes from code over a defined dataset.
  4. **Lock-in:** MCP access is a vendor-controlled privilege (Intuit invite-only and possibly charged later; Financy's MCP on paid plans with unilateral term changes).
- "Zero own state" exists in production only where the product is a personal companion for one user. No precedent was found of a bookkeeping, filing or multi-client product built that way. That absence is consistent with the audit and closed-period requirements above, but it is an absence of evidence, not proof.

### Gaps
- No post-mortem or engineering write-up from a product that tried a no-store finance agent at scale was found.
- No Israeli product other than Financy's own demos was found that advertises a no-store agent over banks and ledgers.
- Intuit MCP details come from a competitor-authored summary; Intuit's own developer pages were not fetched.

---

## 6. Vendor-dependency risk: size, funding, pricing changes, API stability, terms on derived products, data residency

### Takeaway
Open Finance is small and appears self- or undisclosed-funded: directories show about 13 people (or an 11–50 band) and no disclosed rounds. It publishes no SLA, no API versioning policy and no changelog. It can change services and terms without prior notice. It already runs an in-app agent, MCP connectors, automations and invoice drafting that overlap the SMB-facing surface of the product. Depending on it for both the bank and the accounting side of every reconciliation would concentrate risk in one supplier that is also a competitor.

### Cited Findings
- Directory profiles list Open-Finance.ai (Tel Aviv, founded 2021, CEO Itzik Gini, CTO Eliron Gini) as pre-funding with 0 disclosed rounds and investors, or "Total Raised Undisclosed". Headcount is 13 on one profile and 11–50 on another; one aggregator gives the founding year as 2020. **[secondary, directory data; possibly stale]** — [startupim](https://startupim.com/company/open-finance); [CB Insights](https://www.cbinsights.com/company/open-finance); [startupim raw](https://startupim.com/company/open-finance/raw)
- The only dated third-party press item found is a July 2022 FICO partnership. No 2025–2026 funding coverage was found in Calcalist/Geektime/Globes searches. — [FF News, 2022](https://ffnews.com/newsarticle/fico-announce-partnership-with-israels-open-finance-ai-to-transform-decision-making-speed-and-precision-in-credit-and-insurance/) (older)
- The terms allow changes to content, services and terms at the operator's sole discretion without prior notice. Service is AS IS / AS AVAILABLE, with no SLA and no monetary liability cap. Accounts may be suspended without notice for violations. — [terms of use, 02.08.2026](https://www.open-finance.ai/terms-of-use) **[re-fetched]**
- No versioning or deprecation policy appears on the Business Systems API page, and no changelog appears in the Financy docs index. — [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [Financy llms.txt](https://docs-financy.open-finance.ai/llms.txt) **[re-fetched]**
- ERP and clearing connectors are beta; the GitHub CLI had 7 stars and 17 open PRs (as of 2026-11-27). — [CLI docs](https://docs-financy.open-finance.ai/docs/cli.md); [financy repo](https://github.com/open-finance-ai/financy)
- Pricing instability signal: the official plans article (re-fetched today) lists no Ultra, while the developer docs and a 2026-11-08 review describe one. — [Help: plans](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy); [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [financa.co.il](https://financa.co.il/financy-סקירה-וחוות-דעת-האם-זו-הדרך-החדשה-לנה/)
- Data residency and processors: Financy's in-app assistant is a Claude model on Google Cloud Vertex AI in the EU, and identity sits with Auth0 in the US. The terms do not address residency. — [Privacy policy](https://www.open-finance.ai/privacy-policy); [terms of use](https://www.open-finance.ai/terms-of-use)
- Overlapping features: in-app AI agent, automations (alerts, summaries, draft payments via WhatsApp), AI-built dashboards, receivables with "looks paid", draft issuance into SUMIT/Morning/iCount/Invoice4U/Invoice Maven, and a hosted MCP for ChatGPT/Claude/Gemini. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md); [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy); [Business Systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)
- Financy's "Full access" switch allows autonomous issuance of tax documents by any connected AI app. — [Invoice4U page](https://docs-financy.open-finance.ai/docs/invoice4u.md)

### Inferences
- **Risk register (inference)**
  1. **Concentration:** one small vendor would sit on both legs of every reconciliation.
  2. **Unilateral change:** a price change, MCP metering or a plan-cap change can arrive without notice.
  3. **Data loss on lapse:** 7-day purge, possible revocation after 6 months of non-use, and consent expiry.
  4. **Competitive capture:** sending clients to Financy accounts hands the daily-use surface, the approval UI and the end-customer relationship to the supplier.
  5. **Control posture:** "Full access" conflicts with an owner-approval-only doctrine for irreversible actions.
  6. **Legal:** the own-use and anti-infrastructure clauses can be enforced by suspension without notice.
  7. **Processors:** additional AI processors (Vertex EU, plus whatever the client connects) must be covered in the firm's client agreements.
- **Mitigations if (b) is pursued:**
  - Contract under the B2B platform or Enterprise with onward-transfer, SLA, versioning and price-notice clauses.
  - Sync everything taken from Financy into the product's own tables, so a vendor exit loses freshness but not history.
  - Keep SUMIT reads on the product's own quota-gated client, since Financy does not cover the books side.
  - Require "Read only" on the per-system AI-apps switch and verify it via `GET /integrations/policy` before relying on any write path.
- **Implication for the three options:**
  - (a) is the lowest-risk baseline.
  - (b) is acceptable as a bounded add-on with a store behind it and a contract in front of it.
  - (c) as a no-store, firm-scale product is blocked by the terms (§2), structurally limited by history and audit requirements (§1, §4), and exposed to every item in the risk register. It is viable only as a single-business companion app, a segment Financy already occupies.

### Gaps
- No verified funding, revenue or headcount from primary sources (company announcements, registrar, LinkedIn); directory figures conflict.
- No information on Enterprise contract terms, an SLA, or price-change notice periods for paying API customers.
- Where Financy's main financial database is hosted (region) is not stated.
