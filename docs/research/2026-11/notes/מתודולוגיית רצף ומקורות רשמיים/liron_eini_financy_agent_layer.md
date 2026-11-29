# "Liron Eini" (identified as Eliron Giny, CTO of Open Finance) and the Financy agent layer — what exists, what is reusable, and whether "LLM over accounting + banks without owning a database" holds up

Research date: 2026-11-27. Public web sources only; no logins, no forms, no provider API calls. Local files read (read-only) to avoid repetition: `docs/research/2026-11/notes/מוכנות רצף להטמעה במשרד רואי חשבון/open_finance_capabilities.md` (2026-11-26) and `docs/OPEN_FINANCE_AI_PODCAST_LEARNING_2026-09-06.md`. This note extends them; where a fact was already in those notes it is repeated only when needed for the argument.

Labels used: **[vendor claim]** = marketing/help text or the person's own posts; **[documented]** = developer docs / API reference behaviour; **[inference]** = my reasoning. Most doc pages were read through an automated page summariser, so field names are reliable but fine wording should be re-checked at the linked `.md` page before being quoted in a contract or design decision.

---

## KQ1 — Who is "Liron Eini" professionally, and what are his public channels?

### Takeaway
No person named "Liron Eini / לירון עיני" could be found in connection with Open Finance, Financy, open banking or AI agents. The person who matches the description — and who is the guest of the podcast episode the team already summarised — is **Eliron Giny (אלירון ג'יני; also spelled Gini/Jini), co-founder and CTO of Open Finance (open-finance.ai)**; this note covers him and treats the requested name as a mis-transcription. His public output is a Hebrew Substack (12+ posts in 2026), a YouTube channel of daily AI shorts, and one confirmed podcast appearance; almost all of it is general "how to use Claude Code / agents" education, with Financy used as the demo data source — there is no published architecture paper, conference talk or accounting-specific material.

### Cited Findings

**Identity**
- Two searches on the exact requested name (Hebrew and English, with "Open Finance", "Financy", "open banking", "AI") returned nothing relevant; the closest match returned by the search engine was Eliron Gini, co-founder and CTO of Open-Finance.ai. — [startupim company profile](https://startupim.com/company/open-finance); [CB Insights people page](https://www.cbinsights.com/company/open-finance/people)
- Company directories list Open-Finance.ai as a Tel Aviv fintech founded in 2021 by two co-founders, with Eliron as CTO; one Start-Up Nation Central profile shows him under a CEO title (inconsistent, directory data may be stale). — [startupim](https://startupim.com/company/open-finance); [Start-Up Nation Finder](https://finder.startupnationcentral.org/company_page/open-finance)
- His own Substack "About" page states he is CTO and co-founding partner at open-finance.ai, came to tech through military service, joined his father's startup instead of a CS degree, and has set a goal of teaching a million people AI and technology. — [Substack About](https://elironginy.substack.com/about) [vendor claim / self-description]
- The podcast episode the team already analysed is titled (Hebrew) "Connecting your AI agents to your bank account and credit card? | Episode 183 with Eliron Giny, Open Finance", published on the channel of Benny Farber ("AI Pashut" / AI פשוט). — [YouTube oEmbed for the episode](https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=4fdh-8ce_ao&format=json); [episode](https://www.youtube.com/watch?v=4fdh-8ce_ao)
- Company facts: Open Finance Ltd holds an Israel Securities Authority licence for financial-information services and payment initiation (labelled PSP_AI and PSP_PI), granted 28.02.2023, status active; states SOC 2 and GDPR compliance. — [Help centre: security, privacy and licensing](https://help.open-finance.ai/he/articles/16007980-אבטחת-מידע-פרטיות-ורישוי-ב-open-finance) [vendor claim; registry not checked]
- Only dated third-party press item found about the company: a July 2022 partnership announcement with FICO for credit/insurance decisioning. — [FF News](https://ffnews.com/newsarticle/fico-announce-partnership-with-israels-open-finance-ai-to-transform-decision-making-speed-and-precision-in-credit-and-insurance/)

**Channel 1 — Substack (Hebrew), `elironginy.substack.com`**
Archive as visible on 2026-11-27 (12 posts on the archive page plus older ones surfaced by search). — [Substack archive](https://elironginy.substack.com/archive)

| Date (2026) | Title (translated) | Relevance to AI + finance |
|---|---|---|
| Apr 17 | Claude Code saved me thousands of shekels on a cloud service | First-hand infra cost lesson at Open Finance (see KQ5) — [post](https://elironginy.substack.com/p/5fb) |
| Jun 29 | The four types of AI agents — and how to choose | Agent taxonomy; demo of a self-building agent (Hermes) querying his credit card through the Open Finance API — [post](https://elironginy.substack.com/p/ai-522) |
| Jul 9 | Fable 5: the strongest model… | General model news — [post](https://elironginy.substack.com/p/5-1fe) |
| Jul 12 | Grok 4.5… | General — [post](https://elironginy.substack.com/p/45) |
| Jul 26 | Opus 5 is out… | General — [post](https://elironginy.substack.com/p/5-e44) |
| Jul 27 | I stopped writing instructions for Claude — I recorded my screen and it wrote a skill | "Record a skill" feature; relevant to skill authoring — [post](https://elironginy.substack.com/p/58f) |
| Aug 2 | Guide to context management in Claude generation-5 models | Context engineering — [post](https://elironginy.substack.com/p/5-4eb) |
| Sep 6 | ChatGPT 6 Astra — hype aside | One-prompt dashboard build — [post](https://elironginy.substack.com/p/chatgpt-6-astra) |
| Sep 23 | Opus 5.5 brings Claude Code back to the top | Pixel-art "money city" game on Financy API data, ~22 min, ~$7 API cost, demo data — [post](https://elironginy.substack.com/p/55) |
| Sep 26 | Stop writing "think hard" to Claude | Prompting guide — [post](https://elironginy.substack.com/p/c21) |
| Oct 5 | Jev: what's the hype and how is it so fast? | Two finance demos: freelancer expense sorter and generative-UI dashboard on Financy API — [post](https://elironginy.substack.com/p/jev) |
| Oct 20 | The complete guide to Grok Bot | "Financial bot that tracks your money" on the Financy MCP, personal and business templates — [post](https://elironginy.substack.com/p/438) |
| Nov 11 | Fable 5.2 vs Opus 5.5: when is it worth paying double | Model comparison with timing/cost demos — [post](https://elironginy.substack.com/p/52-55) |

Key claims and demos in the finance-relevant posts:
- **Four agent types** (Jun 29): (1) directly controlled (Claude Code, Codex, Cursor), (2) managed (Manus, Base44, Notion agents), (3) self-building (Hermes, OpenClaw), (4) SDK-built (Claude Agent SDK, OpenAI Agents SDK, Google ADK, Vercel's agent framework). Rule of thumb: lower autonomy and higher control for sensitive work; a product with an agent at its core belongs in type 4. In the demo a Hermes agent queried live card data through the Open Finance API and then wrote itself a "financial data tips" skill; API keys were kept in a `.env` file and readers were told never to paste keys in chat. — [post](https://elironginy.substack.com/p/ai-522) [vendor claim / demo]
- **Jev demos** (Oct 5): explicit division of labour — code does counting and arithmetic, a small calibrated classifier decides (business / personal / mixed / unclear, auto-accept above 0.9 confidence, the rest to a review queue), Claude writes the monthly summary for the accountant; in the dashboard demo the server fetches transactions and computes all totals and the model never handles amounts. He also notes the classifier processes data in the US, which conflicts with Israeli/EU data rules for his product, so he cannot use it in production. — [post](https://elironginy.substack.com/p/jev) [vendor claim / demo]
- **Grok Bot finance bot** (Oct 20): connects through the Financy MCP with read-only permission; ready-made home and business templates with skills and routines; reports recurring charges (3 months), duplicates/unusual charges (60 days), budget pace alerts; states that the bot's memory is not a source of truth and balances must be re-checked each time; discloses his conflict of interest. — [post](https://elironginy.substack.com/p/438) [vendor claim / demo]
- **BigQuery cost post** (Apr 17): Open Finance's analytics ran on Google BigQuery at about $250/day; about $120/day of that came from a dashboard in direct-query mode that sent a live warehouse query on every chart refresh (thousands per day); the fix was switching to an in-memory cached mode with a refresh schedule plus removing a `SELECT *` over a 71-column table. — [post](https://elironginy.substack.com/p/5fb) [vendor claim, first-hand]

**Channel 2 — YouTube, channel "Eliron Giny"**
- Channel feed shows daily Hebrew shorts; the 15 most recent (22–27 Nov 2026) are all AI-tooling items (Claude Code modes and commands, "New MCP features", "Gemini custom MCP", model news). None of the 15 is about finance or accounting. — [YouTube channel feed](https://www.youtube.com/feeds/videos.xml?channel_id=UCOdE5_ctQ2FOTf93f7AGBEQ); [channel](https://www.youtube.com/channel/UCOdE5_ctQ2FOTf93f7AGBEQ)

**Channel 3 — Podcast appearance**
- "AI Pashut" (host Benny Farber), episode 183, 32:35, on connecting AI agents to bank and card accounts. Content summary already in the repo: tool restrictions must be enforced in code with explicit approval before money moves; read access and payment ability are separate; bank data + an invoicing system enables matching and collection follow-up; payment links, standing orders and bulk payments discussed at ~20:10–22:55; API keys must stay out of chat. — [episode](https://www.youtube.com/watch?v=4fdh-8ce_ao); local summary `docs/OPEN_FINANCE_AI_PODCAST_LEARNING_2026-09-06.md` (not re-watched; publication date not retrieved, on or before 2026-09-06)

**Channel 4 — Company-controlled developer surface (his area as CTO)**
- GitHub organisation `open-finance-ai` (4 repos, no public members), developer docs `docs-financy.open-finance.ai` and `docs.open-finance.ai`, Hebrew help centre with 32 Financy articles. — [GitHub org](https://github.com/open-finance-ai); [Financy docs index](https://docs-financy.open-finance.ai/llms.txt); [help centre](https://help.open-finance.ai/he/)

### Inferences
- "Liron Eini / לירון עיני" is almost certainly a mis-hearing or mis-typing of "Eliron Giny / אלירון ג'יני" (drop the leading "E", soft "G" → "Eini"). Evidence: zero hits for the requested name; the described association (Open Finance, Financy, agent-over-bank-and-accounting talks) matches Eliron Giny exactly; the team's own September document names him as the podcast guest. I cannot rule out that a different person called Liron Eini exists somewhere, but none is publicly associated with this company.
- His public persona is "AI educator who happens to run an open-banking company", not "accounting-automation architect". The finance content is demo material for Financy sign-ups, and each finance post ends with a call to register. Treat architectural statements in the posts as illustrations, not as a documented reference architecture.
- The one consistent design principle across his posts — code computes, the model decides/writes, a human approves, memory is not a source of truth — is fully compatible with (and weaker than) Rezef's existing doctrines (approval gate, honest-null, triple verification).

### Gaps
- No public LinkedIn posts were surfaced by search engines (not indexed or not matched); no profile was opened. No personal GitHub account could be attributed to him (a GitHub user search returns dozens of unrelated "eliron*" logins; the company org shows no public members).
- No conference talks, webinars, Geektime/Calcalist/Globes coverage, or additional podcast appearances for 2025–2026 were found. Long-form YouTube videos (as opposed to shorts) could not be listed — the channel page did not render for the fetch tool.
- Exact publication date of episode 183 and the Substack subscriber count were not retrievable.
- I found no published statement by him or the company that literally says "you do not need your own database". The phrase in the brief appears to be a characterisation of the demos, not a documented vendor position.

---

## KQ2 — The Open Finance / Financy product layer in detail (MCP server, Business Systems API per system, SUMIT quota, plans, limits, connection creation, B2B contract)

### Takeaway
Financy is a **synced store with read APIs**, not a live pass-through: bank data is a snapshot refreshed 1–4 times a day, and business systems are polled hourly to four-hourly and stored. For SUMIT specifically, Financy reads only the receivables side (sales documents, customers, ageing) using the customer's own SUMIT API key, so it **does consume the SUMIT account's own paid API allowance** (about 350–450 calls/month by the vendor's estimate) — it is not a separate channel. General-ledger, payables, supplier and inventory streams exist only for Priority, SAP Business One and (P&L only) Rivhit, all in beta; no trial balance or journal stream exists for any system.

### Cited Findings

**Hosted MCP server**
- One server URL for all clients: `https://mcp.open-finance.ai/mcp`. Auth is OAuth to the user's Financy account (not API key); the token is issued for the MCP resource with scope `mcp:read`, via OAuth 2.1 with Dynamic Client Registration or Client ID Metadata Document, authorisation server `auth.open-finance.ai`. An MCP token cannot be obtained from the API token endpoint and cannot select another `userId`. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md); [Authentication](https://docs-financy.open-finance.ai/docs/authentication.md); [Grok plugin README](https://github.com/open-finance-ai/financy-grok-plugin); [Core concepts](https://docs-financy.open-finance.ai/docs/core-concepts.md) [documented]
- Supported clients with click-paths: Claude (listed in the Claude Directory as a Community connector; Team/Enterprise owner adds once, each member connects own account), ChatGPT (developer mode, custom plugin, OAuth with CIMD), Gemini web (custom connector), Antigravity editor and CLI (via `mcp-remote`), Grok Bot (plugin), Base44 (Builder plan and up). — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md); [Base44 guide](https://docs-financy.open-finance.ai/docs/connect-base44-superagent-to-financy-and-whatsapp.md); [Grok plugin](https://github.com/open-finance-ai/financy-grok-plugin)
- Paid plans only (Starter and up); at least one bank/card must be linked in the Financy app first. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)
- Tool list (union of the three places that enumerate it):
  - Core read: `get_status`, `list_connections` / `get_connection`, `list_accounts` / `get_account`, `list_transactions` / `get_transaction`, `list_categories`, `list_providers`, `list_bank_branches`. — [Grok plugin README](https://github.com/open-finance-ai/financy-grok-plugin); [CLI docs](https://docs-financy.open-finance.ai/docs/cli.md)
  - Invoicing read (needs a connected business system): `list_integrations`, `get_integration`, `get_receivables`, `list_invoicing_documents`, `get_invoicing_document`, `list_invoicing_customers`, `get_invoicing_customer`, `list_proposals`, `get_proposal`. — [financy repo README](https://github.com/open-finance-ai/financy)
  - Draft tools: `draft_invoice`, `draft_invoice_receipt`, `draft_receipt`, `draft_credit_note` (create a draft only; the tool description tells the agent to show the approval link). — [financy repo README](https://github.com/open-finance-ai/financy); [CLI docs](https://docs-financy.open-finance.ai/docs/cli.md)
  - Clearing read: `list_clearing_settlements`; hosted connector only: `list_card_transactions`. — [CLI docs](https://docs-financy.open-finance.ai/docs/cli.md); [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)
  - Local stdio server only: `refresh_connections` (20 credits; description tells the agent to confirm first). The hosted connector cannot refresh, pay, delete, add connections or approve/cancel drafts. — [CLI docs](https://docs-financy.open-finance.ai/docs/cli.md); [Getting started](https://docs-financy.open-finance.ai/docs/getting-started.md)
  - **No ERP tools in MCP/CLI**: Priority, Rivhit and SAP Business One data (payables, bills, ledger, orders, inventory) requires calling the REST API directly. — [CLI docs](https://docs-financy.open-finance.ai/docs/cli.md)
- Per-system "Access from external AI apps" switch in Financy settings: Off / Read only (default on connect) / Full access (only for systems that accept drafts). Each setting lasts one year, then counts as Off until renewed; an e-mail goes out 30 days before expiry if an AI app used Financy in the last 90 days. — [Invoice4U page](https://docs-financy.open-finance.ai/docs/invoice4u.md); [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)
- MCP-specific errors: `MCP_FORBIDDEN` (missing `mcp:read`), `MCP_NO_FINANCY_ORG`, `MCP_TEMPORARILY_UNAVAILABLE`. A help article exists for "the ChatGPT connection disconnects every day". — [Errors](https://docs-financy.open-finance.ai/docs/errors.md); [help centre Financy collection](https://help.open-finance.ai/he/collections/19741556-מתחילים-עם-financy)
- MCP rate limits and credit cost per MCP read are not stated anywhere in the MCP guide. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)

**Business Systems ("Integrations") API — common behaviour**
- Base `https://api.open-finance.ai/integrations`; same OAuth2 client-credentials key as the rest of the Financy API; token must be minted with a `userId` (else `403 USER_ID_REQUIRED`); scopes `read:integrations`, `create:integrations`, `delete:integrations`, `read:integration-data`, `create:integration-actions`. Admins can narrow the key per connector, switch off draft preparation, restrict members to connectors, or set an IP allowlist; policy is readable at `GET /integrations/policy` and can only narrow access. — [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [policy reference](https://docs-financy.open-finance.ai/reference/getintegrationpolicy.md)
- Data is synced from the source system and stored; every list response carries `freshness.dataAsOf` and `freshness.stale` (true after 26 h). Manual refresh: `POST /integrations/{id}/refresh`, one per integration per 60 minutes (`REFRESH_COOLDOWN`), not available for every connector (`501`). Change feed (`/changes`, documents and customers only) keeps 35 days (`410 CURSOR_EXPIRED`). — [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [refresh reference](https://docs-financy.open-finance.ai/reference/refreshintegration.md)
- Limits: 600 requests/min per API client across all user IDs; 10 link sessions per user per hour; 20 drafts per user per hour; page size 1–200. Amounts are integers in minor units. `meta.untrustedFields` marks third-party text that must be treated as data, not instructions. — [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [ledger reference](https://docs-financy.open-finance.ai/reference/listintegrationledger.md)
- Connector enum in the API: `invoice4u`, `morning`, `sumit`, `icount`, `invoicemaven`, `accountbook`, `yeshinvoice`, `priority`, `rivhit`, `sapb1`, `pelecard`, `cardcom`, `iec`, `sandbox`. — [link-session reference](https://docs-financy.open-finance.ai/reference/createintegrationlinksession.md)
- Receivables ageing (`GET /integrations/receivables` across integrations, or per integration): buckets `current`, `1_30`, `31_60`, `61_90`, `90_plus`; per-customer rows with tax ID, oldest due date, max days past due; `format=detailed` adds open documents with `receivableState` and `statusSource`; totals never summed across currencies; `ready` = pending / initial / history. No bank-matching or "looks paid" field is documented in the API schema. — [receivables reference](https://docs-financy.open-finance.ai/reference/getreceivables.md)
- Ledger (`GET /integrations/{id}/ledger`): one row per account per calendar month — `debitMinor`, `creditMinor`, `closingMinor` (debit positive), `account.kind` (asset / liability / equity / income / expense / unknown), account group. Monthly granularity only; no journal or transaction lines. — [ledger reference](https://docs-financy.open-finance.ai/reference/listintegrationledger.md)

**Per-system matrix** (R = read stream exists; β = marked beta; — = not offered)

| System | Sales docs | Customers | AR ageing | Suppliers | Bills (AP invoices) | AP ageing | GL monthly balances | Orders | Inventory | Card txns | Payouts | Drafts (write) | Sync cadence | Source-system API cost documented | Plan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SUMIT | R (tax invoices, proformas, receipts, invoice-receipts, credit notes) | R | R | — | — | — | — | — | — | — | — | Yes | ~every 4 h (~7 updates/day) + pre-briefing + weekly rescan; manual max 1/h | **Yes: ~350–450 calls/month on the customer's key** | Starter+ |
| Morning (Green Invoice) | R (same types) | R | R | — | — | — | — | — | — | — | — | Yes | ~hourly + weekly rescan | Not stated (Morning "Best" plan or higher needed for API) | Starter+ |
| iCount (β) | R | R | R | — | — | — | — | — | — | — | — | Yes | ~hourly + weekly rescan | Not stated | Starter+ |
| Invoice4U | R | R | R | — | — | — | — | — | — | — | — | Yes | ~hourly + weekly rescan | Not stated | Starter+ |
| Invoice Maven | R | R | R | — | — | — | — | — | — | — | — | Yes | not read | not read | Starter+ |
| AccountBook, Yesh Invoice | R | R | R | — | — | — | — | — | — | — | — | No | not read | not read | Starter+ |
| Priority (β) | R (final tax invoices, invoice-receipts, receipts) | R | R (tax invoices only) | R β | R β | R β | R β (P&L + balance sheet) | R β | R β | — | — | No | ~hourly + weekly rescan | Not stated | Pro+ |
| SAP Business One (β) | R (A/R invoices, credit memos) | R | R | R | R (A/P invoices, credit memos, payments) | R | R (built from journal entries; closing worked back from today's balance) | R | R | — | — | No | ~hourly + weekly rescan | Not stated | Pro+ |
| Rivhit (β) | R (incl. proformas, quotes) | R | R | R β | R β | R β | R β **P&L accounts only, no balance sheet** | R β | R β | — | — | No | 2–3 per day + pre-briefing + weekly rescan; manual max 1/h | **Yes: ~1,200 "actions"/month at 20 suppliers; Rivhit bills ₪0.062 + VAT per action above 2,000** | Pro+ |
| Pelecard (β) | — | — | — | — | — | — | — | — | — | R (one terminal per connection) | — (fees and payout dates not in Pelecard) | No | ~hourly + weekly; 3 months first, then back to 12 | Not stated | Pro+ |
| Cardcom (β) | — | — | — | — | — | — | — | — | — | R | R only where Cardcom itself clears | No | ~hourly + weekly; 3 → 12 months | Not stated | Pro+ |

Sources for the matrix: [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md); [Morning](https://docs-financy.open-finance.ai/docs/morning.md); [iCount](https://docs-financy.open-finance.ai/docs/icount.md); [Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u.md); [Priority](https://docs-financy.open-finance.ai/docs/priority.md); [SAP Business One](https://docs-financy.open-finance.ai/docs/sap-business-one.md); [Rivhit](https://docs-financy.open-finance.ai/docs/rivhit.md); [Pelecard](https://docs-financy.open-finance.ai/docs/pelecard.md); [Cardcom](https://docs-financy.open-finance.ai/docs/cardcom.md)

System-specific points worth knowing:
- **No system exposes a trial balance, journal entries, expense documents for invoicing systems, VAT reports or bank-reconciliation status.** SAP's ledger is derived from journal entries on Financy's side but only monthly balances are served. — [ledger reference](https://docs-financy.open-finance.ai/reference/listintegrationledger.md); [SAP Business One](https://docs-financy.open-finance.ai/docs/sap-business-one.md)
- Priority on-premise needs public DNS, HTTPS on 443 with a publicly trusted certificate, and a firewall rule for Financy's fixed IP; three refused sign-ins within an hour pause attempts for an hour. SAP B1 reads through Service Layer with a dedicated read-only user on port 50000 or 443. — [Priority](https://docs-financy.open-finance.ai/docs/priority.md); [SAP Business One](https://docs-financy.open-finance.ai/docs/sap-business-one.md)
- Paid-status semantics differ per system (Rivhit: paid only once closed against a receipt; SAP: paid-to-date covers total; SAP incoming payments as separate receipts and down-payment invoices are not read; Cardcom chargebacks not read). — [Rivhit](https://docs-financy.open-finance.ai/docs/rivhit.md); [SAP Business One](https://docs-financy.open-finance.ai/docs/sap-business-one.md); [Cardcom](https://docs-financy.open-finance.ai/docs/cardcom.md)
- History depth: Rivhit 24 months; SUMIT first sync 24 months; Pelecard/Cardcom up to 12 months; others not stated. — [Rivhit](https://docs-financy.open-finance.ai/docs/rivhit.md); [SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md); [Pelecard](https://docs-financy.open-finance.ai/docs/pelecard.md)

**SUMIT through Financy — the quota question (critical)**
- The SUMIT connector uses the customer's SUMIT company ID and an API key the customer creates in SUMIT; SUMIT counts every call made with that key; calls beyond the SUMIT plan's allowance are billed on the customer's SUMIT invoice; Financy does not charge for them and does not see the bill. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md) [documented]
- Call budget as documented: connect 2; first sync (24 months) 1 per month + 1 per 500 documents + ~1 per 1,000 documents for links and VAT split; everyday update ~7/day, each 1 call (+1 per 500 documents dated in the last 60 days) + 1 when new documents are found; weekly rescan ~30; approve-and-issue a few calls per document. Estimate ~350/month for a small business, ~450/month at ~100 documents a month. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- If the SUMIT account passes its billed-actions limit, SUMIT refuses every call until the limit is raised and Financy shows a "SUMIT blocked API access" error; unused SUMIT keys are deleted after 120 days. Disconnecting stops all calls at once. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- Data read from SUMIT is "not real time" — up to about four hours old; Financy stores synced documents and reads only documents it has not already stored. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)

**Bank side (Financy API)**
- Bank data served by the API is "a snapshot from the last fetch, not fetched live on each request"; a `COMPLETED` connection was a one-time fetch and never updates. — [Core concepts](https://docs-financy.open-finance.ai/docs/core-concepts.md) [documented]
- Automatic refresh: cron every 6 hours (Asia/Jerusalem) starting 07:00 (06:00 in winter); Free and Starter once a day in the morning, Pro and Ultra four times a day; Starter can buy extra daily refresh slots at ₪49/month each up to four a day (07:00, 13:00, 19:00, 01:00). Data usually arrives by ~11:00; card data refreshes daily around 10:00–10:30. — [Connections](https://docs-financy.open-finance.ai/docs/connections.md); [Help: when data updates](https://help.open-finance.ai/he/articles/17230907-מתי-הנתונים-ב-financy-מתעדכנים-ואיך-מרעננים-עכשיו); [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy)
- On-demand refresh: flat 20 credits per accepted call for all connections together, asynchronous, typically completes in 1–2 minutes; `402 insufficient_credits`. — [Connections](https://docs-financy.open-finance.ai/docs/connections.md)
- API token: `POST https://api.open-finance.ai/oauth/token` with `clientId`, `clientSecret`, `userId`; example lifetime 86,400 s; one token acts for one user. — [Authentication](https://docs-financy.open-finance.ai/docs/authentication.md)

**Plans, prices, caps**
- Official help-centre article: Free ₪0 (100 credits/month, up to 3 business accounts, no API key, no payments); Starter ₪49/month (500 credits, up to 6 business accounts, API key, one invoicing integration family, payments at 0.4%, min ₪0.50); Pro ₪199/month (1,200 credits, up to 10 business accounts, ERP and card-clearing connectors in beta, payments at 0.3%, min ₪0.50, max ₪3.50); Enterprise by contact for more than 10 business accounts or more than 1,000 payments/month. Private accounts unlimited. Annual discount exists, figures not shown. — [Help: plans, prices and credits](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy) [vendor claim]
- Credits are spent on chats with Financy's own AI, on manual refresh (20), and on AI-built dashboard changes (~5). **Not charged**: API reads (connections, accounts, balances, transactions), payments, the automatic daily refresh. Allowance resets every 30 days; extra credits purchasable. — [Help: plans, prices and credits](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy)
- An "Ultra" tier is referenced throughout the developer docs (20 integrations per system, 0.2% payment fee capped at ₪2.70, four refreshes/day, 10 active automations) but did not appear in the summary of the official plans article; a third-party review gives Ultra at ₪999/month with 30 business accounts and 6,000 credits. — [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [Getting started](https://docs-financy.open-finance.ai/docs/getting-started.md); conflicting detail in [financa.co.il review](https://financa.co.il/financy-סקירה-וחוות-דעת-האם-זו-הדרך-החדשה-לנה/) (secondary, affiliate-linked)
- Integrations per system per organisation: Starter 1, Pro 5, Ultra 20. Automations: Free 0, Starter 6, Pro 10, Ultra 10 active. — [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy)
- Over-cap behaviour: `403 ACCOUNT_LIMIT_REACHED` (corporate-account cap), `403 INTEGRATION_LIMIT_REACHED`, `403 UPGRADE_REQUIRED`. — [Errors](https://docs-financy.open-finance.ai/docs/errors.md); [link-session reference](https://docs-financy.open-finance.ai/reference/createintegrationlinksession.md)

**Can connections be created by API?**
- Bank connections: no — only through the Financy UI; programmatic creation exists only on the separate B2B platform, by contacting the company. — [Connections](https://docs-financy.open-finance.ai/docs/connections.md); [Getting started](https://docs-financy.open-finance.ai/docs/getting-started.md)
- Business-system connections: partly — `POST /integrations/link-sessions` returns a hosted Financy URL valid 10 minutes; the user must sign in to Financy as the same user the token names and type the credentials there; credentials never pass through the API. — [link-session reference](https://docs-financy.open-finance.ai/reference/createintegrationlinksession.md)

**B2B / platform / white-label**
- The B2B platform (docs.open-finance.ai) has no pages on accounting-system integrations, MCP/agents, pricing, retention or a partner/white-label programme; its accounting-adjacent endpoints are uploads of VAT (PCN) files and financial reports inside the loans CRM. — [platform docs index](https://docs.open-finance.ai/llms.txt)
- Financy has a **partner programme** aimed at business consultants, content creators/communities and at integrators, software houses and implementation firms that use the Financy API: 20% of subscription payments and 50% of collected payment fees for one year per referred customer, minimum withdrawal ₪100, paid against a tax invoice. It is a referral scheme; white-label and multi-client management are not mentioned. Article dated 18 Oct 2026. — [Help: partner programme](https://help.open-finance.ai/he/articles/17655396-תוכנית-השותפים-של-financy-הצטרפות-עמלות-ומשיכה) [vendor claim]
- A separate profile requires a different e-mail address and its own subscription; two people can share one account. — [Help: private and business accounts in one profile](https://help.open-finance.ai/he/articles/17885896-חשבונות-פרטיים-ועסקיים-באותו-פרופיל-צריך-מנוי-נוסף)

### Inferences
- Reading SUMIT "through Financy" does not create a cheaper or separate channel into SUMIT. It adds a second scheduled reader on the same SUMIT allowance. What it does offer is a **bounded, vendor-documented call budget** (~450/month) for the AR-side data, after which any number of reads from Financy's store cost no SUMIT calls. Reads from the Financy API or MCP hit Financy's copy; only the scheduled sync, a manual refresh and draft issuance should touch SUMIT (the docs imply this but do not state it line by line).
- For a SUMIT-based bookkeeping product the SUMIT connector is nearly useless as a ledger source: no expenses, suppliers, journal, accounts, VAT or batches. Financy's value for the accounting side is concentrated in non-SUMIT ERPs (Priority, SAP B1, Rivhit), which are all beta.
- The Business Systems API is not available on the B2B platform contract according to the public index; using it means a Financy organisation and plan per business, with Financy's per-user identity model — an architectural and commercial fork from Rezef's current platform integration.
- Plan caps (10 business accounts on Pro, 5 integrations per system) and UI-only bank linking mean Financy self-serve cannot carry an accounting firm's client base; anything firm-wide is an Enterprise negotiation with unpublished terms.

### Gaps
- Whether hosted-MCP reads are metered (credits or rate limit) is not documented.
- Morning, iCount, Invoice4U, Priority and SAP B1 pages do not state how many source-system API calls the connector makes, nor whether those vendors meter them.
- Invoice Maven, AccountBook, Yesh Invoice and the electricity-company connector pages were not read individually.
- Ultra pricing and caps are not confirmed on an official page; the official plans article summary omitted Ultra.
- No public information on an Enterprise/white-label contract, SLA, or whether the Business Systems API can be licensed under the B2B platform.
- The "looks paid" bank-to-invoice flag is described in product pages but no API field for it was found; whether MCP exposes it is unknown.

---

## KQ3 — Write actions an agent can take, and the approval controls

### Takeaway
Banks are strictly read-only for agents; payments exist in the API but every payment is authorised by the payer at the bank. The only agent-reachable write is **document drafts in five invoicing systems**, which are issued only after a human clicks approve inside Financy — unless the user has switched that system to "Full access", which removes the approval for external AI apps.

### Cited Findings
- Hosted MCP connector: cannot move money, pay, change anything at the bank, refresh, delete or add connections. Every tool in the Grok plugin is annotated read-only. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md); [Grok plugin README](https://github.com/open-finance-ai/financy-grok-plugin)
- Draft flow: `POST /integrations/{id}/proposals` → `201` with `status: pending_approval` and an `approvalUrl`; statuses approved / executing / completed / partially_failed / failed / expired (24 h) / cancelled; 1–50 items per draft; 20 drafts per user per hour; `Idempotency-Key` supported with replay header. An API key cannot approve or cancel (`403 APPROVAL_SURFACE_NOT_ALLOWED`). — [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [link-session reference](https://docs-financy.open-finance.ai/reference/createintegrationlinksession.md)
- Draft types: receipt, tax invoice, invoice-receipt, credit note, new customer. Systems that accept drafts: Invoice4U, Morning, SUMIT, iCount, Invoice Maven. ERPs and clearing connectors are never written to. — [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [Priority](https://docs-financy.open-finance.ai/docs/priority.md)
- "Full access" lets external AI apps issue documents and create customers without approval in Financy; documents are e-mailed only to an address already on the customer record; it must be enabled in settings after explicit confirmation and expires after a year. An "AI activity log" is referenced. — [Invoice4U page](https://docs-financy.open-finance.ai/docs/invoice4u.md); [SUMIT page](https://docs-financy.open-finance.ai/docs/sumit.md)
- Financy automations may prepare recurring tax invoices for approval but never issue documents and never prepare receipts; they can prepare a draft payment action and send a link for approval at the bank; they see only finalised (not pending) transactions. — [SUMIT page](https://docs-financy.open-finance.ai/docs/sumit.md); [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy)
- An issued document is legally binding and can only be reversed with a credit note. — [Invoice4U page](https://docs-financy.open-finance.ai/docs/invoice4u.md)
- Payments via the Financy API (not via MCP): hosted create, direct initiate, status, webhooks, merchants; fee on successful ILS payments only; without production access payments must target sandbox providers. The company states it cannot move money itself and each payment needs the user's authentication at the bank. Mandates, bulk payments and standing orders are B2B-platform features. — [Financy docs index](https://docs-financy.open-finance.ai/llms.txt); [Errors](https://docs-financy.open-finance.ai/docs/errors.md); [Help: security](https://help.open-finance.ai/he/articles/16007980-אבטחת-מידע-פרטיות-ורישוי-ב-open-finance); [platform docs index](https://docs.open-finance.ai/llms.txt)
- Secret handling guidance: client secret server-side only; keys can be set read-only (blocks integration and payment access); rotation is in-app only and invalidates the old secret immediately. — [Authentication](https://docs-financy.open-finance.ai/docs/authentication.md); [financy repo README](https://github.com/open-finance-ai/financy)

### Inferences
- The docs are internally inconsistent on drafts over the hosted connector: the MCP token carries only `mcp:read` and the authentication page limits it to read routes, yet the MCP guide lists `draft_receipt` for ChatGPT/Claude and describes Full access. Most likely the draft tools are gated server-side by the per-system AI-apps switch rather than by OAuth scope; verify before relying on either reading.
- The repo README says drafts work only with Invoice4U and Morning, while the docs list five systems including SUMIT — the README may lag the docs. Whether SUMIT drafts actually execute should be tested in a sandbox before being assumed.
- "Full access" is a single user-side switch that converts a propose-then-approve design into autonomous issuance of legally binding tax documents. It is the opposite of Rezef's "zero autonomy on the irreversible" doctrine; any Rezef use of this channel should require the switch to be Read only and should check the policy endpoint.
- Financy's draft approval lives in Financy's UI. A product that delegates issuance to it gives up its own approval surface and its own evidence chain for that step.

### Gaps
- What the "AI activity log" records and whether it is exportable by API was not found.
- No public description of how drafts map to SUMIT document types, numbering, VAT allocation numbers or e-invoicing clearance.

---

## KQ4 — Published repositories and SDKs; other open-source work relevant to "AI agent for Israeli accounting/banking"

### Takeaway
The company's open-source footprint is small and recent: one actively maintained TypeScript CLI with an embedded MCP server and two bundled skills (7 stars), a zero-code Grok plugin with three skills, one archived skills repo and a 2023 quickstart. There is no SDK, no sample agent application and no accounting-specific agent code. The broader Israeli ecosystem offers bank-scraper MCP servers and a community skills collection, none referenced by the company.

### Cited Findings

**Organisation `github.com/open-finance-ai`** (4 public repos, no public members). — [GitHub org](https://github.com/open-finance-ai); [GitHub API listing](https://api.github.com/orgs/open-finance-ai/repos?per_page=100)

| Repo | Stars / forks | Created → last push | Licence | What it is |
|---|---|---|---|---|
| `financy` | 7 / 1 | 2026-08-03 → 2026-11-13 | Apache-2.0 | TypeScript CLI (`npm install -g financy`, Node 20+), 63 commits, 17 open PRs; embedded stdio MCP server (`financy mcp`); bundled skills; release via tagged GitHub Actions with npm provenance |
| `financy-grok-plugin` | 0 / 0 | 2026-09-27 (2 commits) | Apache-2.0 | Plugin manifest + `.mcp.json` pointing at the hosted MCP; bot templates (personal, business); three skills; no executable code |
| `agent-skills` | 0 / 0 | 2026-02-08 → 2026-08-04, **archived** | Apache-2.0 | Deprecated; skills moved into the CLI |
| `quickstart` | 0 / 0 | 2022-10-25 → 2023-05-23 | none | Python quickstart for the B2B platform |

- `financy` CLI commands: `setup`, `config`, `status`, `connections`, `accounts`, `transactions` (date/account/type filters), `categories`, `providers`, `refresh`, `integrations`, `receivables`, `documents`, `customers`, `settlements`, `proposals list|get|create`, `skills list|install`, `mcp`, `update`; every command takes `--json`; list commands take `--limit`, `--cursor`, `--all`. Exit codes distinguish auth (3), plan (4), credits (5), not found (6), API (7). — [financy repo](https://github.com/open-finance-ai/financy); [CLI docs](https://docs-financy.open-finance.ai/docs/cli.md)
- Credentials stored at `~/.config/financy/config.json` (mode 600) or from `FINANCY_CLIENT_ID` / `FINANCY_CLIENT_SECRET` / `FINANCY_USER_ID`; Claude Code install: `claude mcp add financy -- npx financy mcp`. — [CLI docs](https://docs-financy.open-finance.ai/docs/cli.md)
- Bundled skills (plain `SKILL.md`, installed into `.claude/skills/`): `financy-setup` (install and save credentials without the agent handling the secret) and `freshness-check` (read `status --json`, judge whether data is current enough, confirm the 20-credit cost before refreshing). — [financy repo](https://github.com/open-finance-ai/financy)
- Grok plugin skills: `financy-data-freshness`, `personal-spending-review` (spend by category, subscriptions, anomalies, weekly summary), `business-cashflow-review` (inflows vs outflows, suppliers, fixed expenses, monthly report). — [financy-grok-plugin](https://github.com/open-finance-ai/financy-grok-plugin)
- The CLI docs warn agents not to add `expected` and `settled` payouts, not to add card transactions or settled payouts to the bank balance, and to use the response's `staleThresholdDays` rather than hard-coding one. — [CLI docs](https://docs-financy.open-finance.ai/docs/cli.md)
- A third-party skills marketplace lists the `financy-setup` skill. — [mcpmarket listing](https://mcpmarket.com/tools/skills/financy-setup)

**Other open-source projects relevant to Israeli banking/accounting agents** (not referenced by the company; found independently)

| Project | Stars | Last push | Note |
|---|---|---|---|
| `eshaham/israeli-bank-scrapers` | 1,185 | 2026-11-26 | MIT; screen-scraping library for Israeli banks and card companies (credentials-based, not open banking) — [GitHub API](https://api.github.com/repos/eshaham/israeli-bank-scrapers) |
| `mottibec/israeli-bank-mcp` | 38 | 2026-05-02 | MCP over the scrapers — [GitHub search](https://api.github.com/search/repositories?q=israeli+bank+mcp&sort=stars&per_page=10) |
| `enudler/nudlers` | 31 | 2026-10-09 | Self-hosted personal-finance tracker with AI categorisation and MCP — same source |
| `shlomiuziel/asher-mcp` | 14 | 2025-11-20 | MIT; personal financial data MCP over the scrapers — same source |
| `glekner/il-bank-mcp` | 14 | 2025-06-13 | Scraper + MCP with local SQLite store — same source; [repo](https://github.com/glekner/il-bank-mcp) |
| `khodossss/israeli-banks-mcp` | 0 | 2026-11-01 | MIT; read-only, local credentials — same source |
| `mkmagic/moni` | 0 | 2026-11-20 | AGPL-3.0; self-hosted finance with built-in MCP — same source |
| `skills-il/tax-and-finance` | 41 | 2026-11-23 | MIT; community agent skills for Israeli tax, invoicing, VAT (includes a bank-connector skill and an e-invoice skill) — [skills-il org listing](https://api.github.com/orgs/skills-il/repos?per_page=100&sort=pushed); [skill page](https://skills.sh/skills-il/tax-and-finance/israeli-bank-connector) |
| `skills-il/accounting` | 14 | 2026-10-29 | MIT; community skills for Israeli accounting and bookkeeping — same source |
| `skills-il/mcps` | 6 | 2026-07-21 | MCP servers for Israeli data sources — same source |

### Inferences
- Directly reusable, low risk: the two freshness skills as a pattern (check `dataAsOf`/stale before answering; confirm cost before refresh), the CLI exit-code contract, the settlement/double-counting warnings, the `untrustedFields` convention for prompt-injection hygiene, and the idempotency-key draft pattern. All Apache-2.0.
- Not reusable as a foundation: there is no library to embed (the CLI is a thin client over a paid hosted API) and nothing that encodes accounting judgement. Seven stars and 17 open PRs after four months indicate early-stage adoption.
- The scraper-based community MCPs are a different trust model (they hold bank credentials locally) and are unsuitable for a regulated multi-client product; they matter only as evidence that "local SQLite + MCP" is the community's default design, not "no database".
- The skills-il `tax-and-finance` and `accounting` repos overlap with Rezef's bookkeeper knowledge base and are worth a separate content review; their accuracy was not assessed here.

### Gaps
- npm download counts and the latest published version of `financy` could not be read (registry page refused the fetch).
- Contributors to the company repos are not shown publicly, so authorship by the CTO personally is unconfirmed.
- No repository implementing an agent over an Israeli accounting system's API (journal/batch level) was found from this company or elsewhere in the searches run.

---

## KQ5 — Architecture philosophy: data store or live fetch? Storage, retention, refresh limits, latency and cost per query, guidance on sync vs. live

### Takeaway
Documented behaviour is unambiguous: **Financy owns a database**. Bank data is stored as a refreshed snapshot, business-system data is synced and stored, and the company runs an analytics warehouse. "The LLM goes to the bank and the accounting system on each command" is true only one hop up — the agent calls Financy's API/MCP at question time and keeps no store of its own; Financy's store is what makes that cheap. The company publishes no latency or cost-per-query figures and no sync-versus-live guidance for Financy; the B2B platform docs actually instruct integrators to keep their own synchronised copy.

### Cited Findings
- Bank data: originates at link time and is refreshed in the background; served as "a snapshot from the last fetch, not fetched live on each request". — [Core concepts](https://docs-financy.open-finance.ai/docs/core-concepts.md) [documented]
- Business systems: synced and stored; `freshness.dataAsOf` and a 26-hour stale flag; Financy stores synced documents and fetches only what it has not stored; SUMIT data up to ~4 hours old, most others ~1 hour. — [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- Retention after disconnect of a business system: credential deleted immediately, data disappears from Financy right away, retained copy deleted within seven days; reconnecting starts from scratch. — [Invoice4U page](https://docs-financy.open-finance.ai/docs/invoice4u.md); [Rivhit](https://docs-financy.open-finance.ai/docs/rivhit.md)
- Bank data retention: revoking consent deletes the data; consent is time-limited; no fixed retention period is published (kept as long as needed for the purpose and as required by law). — [Help: security](https://help.open-finance.ai/he/articles/16007980-אבטחת-מידע-פרטיות-ורישוי-ב-open-finance); [Privacy policy](https://www.open-finance.ai/privacy-policy)
- Change history: the change feed keeps 35 days; items carry `provenance.syncedAt`, `modifiedAt`, `deleted`, `deletedAt`. No point-in-time or as-of query is documented other than `asOf` for receivables ageing. — [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [receivables reference](https://docs-financy.open-finance.ai/reference/getreceivables.md)
- Refresh ceilings: automatic bank refresh at most four times a day (every six hours) on the top plans; manual refresh 20 credits, 1–2 minutes, asynchronous; integration refresh at most hourly. No regulatory limit is cited in the docs or help centre. — [Connections](https://docs-financy.open-finance.ai/docs/connections.md); [Help: when data updates](https://help.open-finance.ai/he/articles/17230907-מתי-הנתונים-ב-financy-מתעדכנים-ואיך-מרעננים-עכשיו); [refresh reference](https://docs-financy.open-finance.ai/reference/refreshintegration.md)
- Consent lifetime per the MCP guide: typically 90–180 days, after which the bank must be relinked in the app and the AI connector reconnected. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)
- Cost per query: API reads cost no credits; credits are consumed by Financy's own AI chat, manual refresh and AI dashboard edits; no per-call price is published; rate limit 600 requests/min per API client. — [Help: plans, prices and credits](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy); [ledger reference](https://docs-financy.open-finance.ai/reference/listintegrationledger.md)
- Latency: none documented for reads; only the 1–2 minute refresh and, on the B2B platform, 5–20 s for decision jobs (already in the team's notes). — [Connections](https://docs-financy.open-finance.ai/docs/connections.md)
- Where the AI runs: Financy's in-app assistant is a Claude model run through Google Cloud Vertex AI in the EU; financial data relevant to a question is sent to it under a data-processing agreement; identity data sits with Auth0 in the US. — [Privacy policy](https://www.open-finance.ai/privacy-policy)
- The company's own analytics run on Google BigQuery; a dashboard that queried the warehouse live on every refresh cost about $120/day until it was switched to a cached in-memory mode with a refresh schedule. — [Substack, 17 Apr 2026](https://elironginy.substack.com/p/5fb) [vendor claim, first-hand]
- "Live dashboard in Claude" pattern: an artifact that declares Financy as a connector and calls it on every open with the viewer's own permissions — no server, cron or shared credentials; responses cached in the browser and shown first, then refreshed; totals may double-count internal transfers, refunds or card payments. Requires Financy Starter+ and a paid Claude plan. — [Help: live dashboard in Claude](https://help.open-finance.ai/he/articles/17230924-איך-בונים-ב-claude-דשבורד-פיננסי-חי-שמתעדכן-מ-financy) [vendor claim]
- Base44 guide states that prompts are behavioural instructions, not access controls, that matching is approximate, and that the agent does not decide tax deductibility or give bookkeeping/tax advice. — [Base44 guide](https://docs-financy.open-finance.ai/docs/connect-base44-superagent-to-financy-and-whatsapp.md)
- B2B platform guidance for integrators (already in the team's notes): read full history per account and replace local records only after all pages succeed — i.e. keep a synchronised local copy. — [Synchronizing transactions](https://docs.open-finance.ai/docs/synchronizing-transactions.md)
- For comparison, a Brazilian open-finance MCP launched in 2026 advertises the opposite design — no data stored, real-time queries — with one bank source per user and about five queries a day in its MVP. — [Product Hunt: Open Finance MCP (Cumbuca)](https://www.producthunt.com/products/open-finance-mcp) [vendor claim; unrelated company]

### Inferences
- The accurate description of the Financy architecture is "vendor-owned store + thin agent", not "no store". Every property that makes the demos look effortless (free reads, sub-minute answers, no bank calls per question, cross-system receivables) is a consequence of Financy syncing on a schedule into its own database.
- The six-hour cron (four automatic passes a day) matches the well-known European rule limiting unattended account-information access to four times per 24 hours; no Israeli regulatory text or vendor statement confirming that this is the reason was found, so treat it as an unverified explanation (the team's earlier notes reached the same conclusion).
- His own BigQuery post is direct evidence against "query live on every view" as an economic default: the fix was cache-plus-schedule. The same economics apply to an LLM that re-pulls transaction pages into context for each question — cost and latency grow with history, where a local store pays once.
- The snapshot is mutable (card records are replaced, documents get `deleted` flags, history is re-read weekly, data vanishes on disconnect). An agent with no store therefore cannot reproduce yesterday's answer — a structural conflict with any audit-trail requirement.

### Gaps
- No published latency percentiles, token-cost examples per question, or MCP response-size limits.
- Storage region for the main financial database is not named; retention after bank-consent expiry (as opposed to revocation) is not specified.
- No explicit vendor guidance for Financy API users on when to keep a local copy.

---

## KQ6 — Podcasts / webinars 2025–2026 describing under-used tools; concrete tool summaries

### Takeaway
Only one podcast appearance was found (episode 183 of "AI Pashut"), and it is conceptual; no webinars were found. The concrete, under-used tools are documented in the developer docs and help centre rather than in talks. The ones with the clearest accountant/CFO value are cross-integration receivables ageing, the 35-day change feed, card-clearing settlements (expected vs settled), monthly GL balances and payables for ERPs, the freshness contract, and the connect-link endpoint.

### Cited Findings
- Podcast (episode 183): themes relevant to tooling — enforce tool limits in code; separate read from pay; bank + invoicing system for matching and collections; payment links, standing orders, bulk payments; a machine-payments protocol mentioned with reservations. No tool-by-tool walkthrough. — [episode](https://www.youtube.com/watch?v=4fdh-8ce_ao); local summary `docs/OPEN_FINANCE_AI_PODCAST_LEARNING_2026-09-06.md`
- Searches for 2025–2026 webinars or lectures by the company on AI agents for accountants returned nothing. — negative result from searches run 2026-11-27

Under-used tools, concretely (name → returns → use case):

| Tool / endpoint | What it returns | Accountant / CFO use | Source |
|---|---|---|---|
| `get_receivables` / `GET /integrations/receivables` | Ageing across all connected systems: buckets current / 1–30 / 31–60 / 61–90 / 90+, per-customer rows with tax ID, oldest due date, max days past due; `asOf` date; optional open documents | Collections worklist; debtor concentration; month-end AR ageing without touching the invoicing system's API | [reference](https://docs-financy.open-finance.ai/reference/getreceivables.md) |
| `GET /{id}/changes` | Change feed of documents and customers with cursor, 35-day retention | Incremental sync driver instead of re-listing; detect edits and deletions | [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md) |
| `list_clearing_settlements` / `GET /{id}/settlements` | One record per merchant number, payment date and currency; status expected or settled; net amount that reaches the bank | Reconcile card-clearing deposits to bank credits; short-term cash forecast from expected payouts | [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md) |
| `list_card_transactions` (hosted MCP) | Each charge/refund with date, amount, last four digits, brand, issuer, credit terms, instalments, nightly batch | Sales-side detail for clearing reconciliation; instalment exposure | [Pelecard](https://docs-financy.open-finance.ai/docs/pelecard.md); [Cardcom](https://docs-financy.open-finance.ai/docs/cardcom.md) |
| `GET /{id}/ledger` (ERP only, REST only) | Per account per month: debits, credits, closing balance, account kind and group | Monthly P&L and balance-sheet views, budget-vs-actual, variance review for Priority / SAP B1 (Rivhit: P&L only) | [reference](https://docs-financy.open-finance.ai/reference/listintegrationledger.md) |
| `GET /{id}/payables`, `/bills`, `/suppliers` (ERP only) | AP ageing, supplier invoices with paid/open amounts, supplier master | Payment-run preparation; AP ageing; supplier concentration | [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md) |
| `GET /{id}/orders`, `/inventory` (ERP only) | Open sales/purchase orders not yet invoiced; stock per item and warehouse at cost | Committed cash-flow items; inventory valuation check | [Priority](https://docs-financy.open-finance.ai/docs/priority.md) |
| `POST /{id}/proposals` + `GET /operations/{id}/document-link` | Draft of receipt / tax invoice / invoice-receipt / credit note / customer with approval URL; link to the issued document | Agent prepares the receipt for a matched bank credit; human approves | [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md) |
| `POST /integrations/link-sessions` | 10-minute hosted URL to connect or reconnect a business system | Onboarding or repairing a credential without handling secrets | [reference](https://docs-financy.open-finance.ai/reference/createintegrationlinksession.md) |
| `GET /integrations/policy`, `GET /integrations/access` | Organisation policy (per-connector enable, draft switch, member restrictions) and what the caller may do | Pre-flight check before proposing a write; evidence of the control state | [policy reference](https://docs-financy.open-finance.ai/reference/getintegrationpolicy.md) |
| `get_status` / `financy status` + `freshness-check` skill | Per-connection freshness and stale threshold | Mandatory first step before any numeric answer | [CLI docs](https://docs-financy.open-finance.ai/docs/cli.md) |
| Financy automations | Standing instructions: schedule, salary deposit, balance below threshold, fixed charge rising by more than X%; action = alert / summary / calculation / draft payment; delivery by WhatsApp | Low-balance and price-increase alerts without building a scheduler | [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy) |
| "Looks paid" flag (app feature) | Marks an open invoice when a matching bank transfer arrives; does not change the invoicing system | Collections triage; candidate list for receipt drafts | [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md) |
| Gmail invoice ↔ card charge matching (Base44 recipe) | Match / possible match / no charge found within a 7-day window | Missing-document chase list | [Base44 guide](https://docs-financy.open-finance.ai/docs/connect-base44-superagent-to-financy-and-whatsapp.md) |
| B2B platform: daily balance history, financial-report job, monthly report | Already covered in the team's 2026-11-26 notes | — | local `open_finance_capabilities.md` |

### Inferences
- Several of these already exist in Rezef in stronger form (fixed-charge increase detection was recommended in the September doc; clearing reconciliation and collections flows exist locally). The genuinely new ideas are the **freshness contract as a tool** (answer only after a status check), the **policy pre-flight endpoint**, and **expected-vs-settled payouts as a forecast input**.
- The receivables ageing response design (never sum currencies, `ready` states that distinguish "still syncing" from "nobody owes", `statusSource` showing how paid-status was derived) is a good template for Rezef's own honest-null outputs.

### Gaps
- No second podcast, webinar recording or slide deck from 2025–2026 could be located; the "AI builders community" mentioned in his posts was not accessible publicly.
- The Financy blog post with ready-made dashboard prompts referenced in the help centre could not be located (the blog index did not render).

---

## KQ7 — Assessment (INFERENCE): what could be delegated to Financy's layer/MCP, what could not, and the dependency/competition risk

### Takeaway
(Everything in this section is inference from the findings above.) The "agent over Financy, no own database" design is technically and economically viable for read-only questions about one business's cash and receivables, and it is a reasonable way to bolt on read access to ERPs Rezef has no connector for. It is not viable as the core of a product that must join ledger to bank, keep an audit trail of its own decisions, and control SUMIT API spend: Financy exposes no ledger for SUMIT, no join, no history beyond 35 days, deletes data on disconnect, and adds SUMIT calls rather than removing them. Rezef's Postgres store is the asset, not the liability.

### Cited Findings
(Facts the assessment rests on; all cited in earlier sections.)
- SUMIT via Financy = sales documents, customers, AR ageing only; no expenses, suppliers, journal, accounts or batches. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- Financy's SUMIT sync consumes ~350–450 calls/month of the customer's own SUMIT allowance and is blocked when SUMIT blocks the account. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- All Financy data is a mutable snapshot; change feed 35 days; data removed within seven days of disconnect. — [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md); [Invoice4U page](https://docs-financy.open-finance.ai/docs/invoice4u.md)
- No documented API field joins bank transactions to documents. — [receivables reference](https://docs-financy.open-finance.ai/reference/getreceivables.md)
- Bank connections cannot be created by API on Financy; plan caps are 3 / 6 / 10 business accounts; tokens are per user. — [Connections](https://docs-financy.open-finance.ai/docs/connections.md); [Help: plans](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy)
- ERP connectors (Priority, SAP B1, Rivhit) and clearing connectors are beta and REST-only. — [CLI docs](https://docs-financy.open-finance.ai/docs/cli.md); [Priority](https://docs-financy.open-finance.ai/docs/priority.md)
- The partner programme pays integrators and software houses a referral commission; no white-label is offered publicly. — [Help: partner programme](https://help.open-finance.ai/he/articles/17655396-תוכנית-השותפים-של-financy-הצטרפות-עמלות-ומשיכה)
- The vendor's own demos keep arithmetic in code and treat agent memory as non-authoritative. — [Jev post](https://elironginy.substack.com/p/jev); [Grok Bot post](https://elironginy.substack.com/p/438)

### Inferences

**Requirement 1 — cross-source joins between ledger and bank**
- Not delegable. With no store, the join happens inside the model's context from paginated lists (max 200 rows per page), which is non-deterministic, unrepeatable and bounded by context size; Financy's own "looks paid" is a UI heuristic with no documented API output, and its docs warn that totals double-count transfers, refunds and card payments. For SUMIT clients the ledger side is not even available through Financy. Rezef's reconciliation engine over its own tables (transaction ↔ payment ↔ document with allocations) has no substitute here.
- Partly delegable as *inputs*: clearing settlements (expected/settled) and card transactions for Pelecard/Cardcom merchants are data Rezef does not have today and that make the card-clearing leg of reconciliation tractable.

**Requirement 2 — history and audit trail of the product's own decisions**
- Not delegable. Financy keeps the latest state, a 35-day change feed and an activity log of its own; it cannot answer "what did the data look like when this decision was made" and wipes data on disconnect or consent revocation. Rezef must keep: the evidence snapshot behind every decision, approval records, payload-as-approved, provider readbacks, and filing verification results. This is also where the "no database" pitch is weakest for any regulated or representative (accounting-firm) use.

**Requirement 3 — low API cost**
- Bank side: already delegated (Rezef uses the B2B platform). Financy adds nothing cheaper; its reads are free but only inside a per-business plan with account caps.
- SUMIT side: delegation does not lower SUMIT spend. Running Financy's connector *alongside* Rezef's own sync strictly increases calls on the same allowance. Replacing Rezef's own reads of sales documents/customers with Financy's copy would cap that slice at a vendor-documented ~450 calls/month — but leaves the expensive slice (expense files, document details, PDFs, journal/batch work) entirely on Rezef, so the hard rate-limit rule and quota gates remain necessary.
- LLM cost: an agent that re-fetches and re-aggregates per question pays tokens proportional to history on every question; a store with pre-computed aggregates pays once per sync. No vendor figures exist; the vendor's own BigQuery experience points the same direction (live-per-view was the expensive mode).

**What is worth delegating or copying**
- *Delegate (optional, per client, behind the existing product-policy gate)*: read-only ERP coverage for non-SUMIT clients — monthly GL balances, AP/AR ageing, orders, inventory from Priority / SAP B1 / Rivhit — as a way to serve analysis dashboards without writing three connectors; card-clearing settlements for clients on Pelecard/Cardcom. Sync these into Rezef's own tables on Financy's cadence (hourly at most, stale at 26 h) rather than querying per question.
- *Copy as patterns (no dependency)*: freshness-first tool contract; `untrustedFields` marking; idempotent proposal objects with expiry; "never sum expected and settled"; `ready` states; policy pre-flight; per-system Off / Read only / Full access with annual expiry as a consent model for Rezef's own future MCP surface.
- *Offer, don't build*: if an end-client simply wants "my bank in ChatGPT/Claude", point them to Financy's connector; it is not Rezef's differentiator. This is consistent with the September decision not to add a Financy MCP integration to Rezef's runtime.

**What cannot be delegated**
- Classification and tax judgement (input-VAT rules, document gating, vehicle rules), expense-document intake and filing, journal/batch creation and closing, VAT and annual filings with triple verification, multi-tenant firm view across clients, approval and irreversible-action control, and all evidence retention. Financy's guides explicitly disclaim bookkeeping and tax decisions.

**Viability verdict on "LLM goes to the accounting software and the bank on each command"**
- *Technically*: literal per-command calls to the bank are not possible at all (consent-bound scheduled refresh, 1–2 minutes and 20 credits on demand); per-command calls to SUMIT would collide directly with SUMIT's metered API and the team's own billing incident history. What works is per-command calls to a *synced intermediary* — which is a database owned by someone else.
- *Economically*: cheap at demo scale because the intermediary absorbs sync cost into a flat subscription and because reads are unmetered today; fragile at product scale because pricing, metering of MCP reads and plan caps are unilateral vendor decisions, and token cost per question is unbounded by design.
- *Fit*: good for personal finance and single-business Q&A, which is the audience of every published demo. Poor for representative accounting work, where reproducibility and evidence outweigh convenience.

**Dependency and competition risk**
- *Concentration*: Open Finance is already Rezef's bank-data supplier. Routing accounting reads through Financy as well would make one small vendor (directory listings suggest a team in the low dozens) the single path to both sides of every reconciliation, with beta connectors, no public changelog and no published SLA.
- *Commercial*: the only public channel for software vendors is a referral programme; there is no white-label, no multi-client console, and Enterprise terms are unpublished. A firm-wide rollout would be an individually negotiated contract with weak leverage.
- *Competitive*: Financy's roadmap (in-app agent on Claude, automations, AI-built dashboards, receivables with "looks paid", draft issuance into SUMIT/Morning/iCount, daily briefing) overlaps Rezef's SMB-facing surface. Sending Rezef's clients to open Financy accounts hands the end-customer relationship, the approval UI and the daily-use habit to a functional competitor. The overlap is weakest exactly where Rezef is strongest: books-level work, tax rules, filings, and the accounting-firm (multi-client, evidence-bearing) workflow.
- *Control*: Financy's "Full access" switch allows autonomous issuance of tax documents by any connected AI app — a control posture Rezef cannot inherit without contradicting its own irreversible-action doctrine.
- *Data protection*: client data in Financy is processed by Financy's model provider path (Claude on Vertex AI, EU) and by whichever external AI app the user connects; for an accounting firm this adds processors that the firm's client agreements must cover.

### Gaps
- No Enterprise/white-label terms, SLA, or per-call pricing to model a real cost comparison; a vendor conversation is required before any decision to depend on the Business Systems API.
- Not verified in a sandbox: whether SUMIT drafts execute end to end, whether MCP reads are metered, actual response latency and payload sizes, and how the ERP beta connectors behave on real charts of accounts.
- Whether an accounting firm acting for clients may hold Financy-sourced data under the client's consent, and under what agreement, was not established (same open item as in the 2026-11-26 notes).
- Token-cost and latency measurements for an "aggregate on the fly" agent versus Rezef's stored aggregates were not run (no code execution permitted in this task); the economic conclusion is reasoned, not measured.
