# Financy (Open Finance): automations, AI/agent features, webhooks, MCP and payments, as of late November 2026

Research date: 2026-11-29. Public sources only. I did not sign in, create an account, or call any API or the MCP server. Most pages were read through an automated page summariser. Field names are reliable, but check the exact wording at the linked page before quoting it in a contract or design decision.

This note extends `docs/research/2026-11/notes/מתודולוגיית רצף ומקורות רשמיים/liron_eini_financy_agent_layer.md` (2026-11-27), called **"the prior note"** below. It does not repeat:
- the full MCP/CLI tool catalogue
- the Business Systems API matrix
- the SUMIT call budget
- the receivables schema
- the open-source repo list

When a fact here corrects the prior note, it is marked **[correction]**.

Labels:
- **[vendor claim]**: marketing or help-centre text
- **[documented]**: developer docs or API reference
- **[inference]**: my own reasoning

Undated help articles show only relative dates such as "updated this week" or "more than 3 weeks ago". These were read on 2026-11-29.

---

## KQ1: Automations (אוטומציות). Triggers, conditions, actions, limits, credits, API vs UI, audit log, failure handling

### Takeaway
Financy automations are standing instructions. You create them in chat, approve them on a confirmation card, and Financy runs them in the background.

The triggers are narrow and bank-centric:
- a schedule
- a salary deposit
- balance below a set amount
- a recurring charge rising by more than X%
- a month-end comparison of one category against the previous month

The actions are limited to:
- an alert
- a summary
- a calculation
- a payment draft that needs bank approval
- a recurring tax-invoice draft that needs approval in Financy

Results go to the app and to WhatsApp. Automations never issue documents, never draft receipts, never message customers and never move money. No API for creating or reading automations is documented. They currently see only finalised (not pending) transactions.

### Cited Findings

**Definition and structure**
- An automation is a standing instruction that Financy checks on its own, even when the app is closed. It runs on a schedule or when a financial event occurs. Each automation has three parts: (1) when to check, (2) the conditions for acting, (3) what to do. — [Help: creating and managing automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy) [vendor claim; author shown as Eliron Giny; "updated more than 3 weeks ago", no exact date]

**Triggers named anywhere in public material** (complete list found)
- Scheduled: a fixed time or a recurring schedule, such as daily or weekly. — [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy)
- Event, salary deposit detected. — same source. The homepage gives the same example: when a salary deposit arrives, calculate the month's spending and send the three largest items on WhatsApp. — [Financy homepage](https://financy.open-finance.ai) [vendor claim]
- Event, checking-account balance drops below a set amount. — [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy)
- Event, a recurring charge rises by more than a set percentage over the previous charge. — same source
- Month-end comparison of one category against the previous month, for example restaurants up more than 20%. — same source
- Ready-made starting points on the automations screen: salary deposit, low balance, weekly expense summary. — same source
- Recurring tax-invoice preparation, for example "on the 1st of each month", for systems that accept drafts. — [Connect Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u.md); [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md) [documented]
- **Not found as automation triggers in any source read:**
  - a new bank transaction in general
  - a new invoice or document in the invoicing system
  - an overdue receivable or ageing threshold
  - a connection status change, expiry or error
  - a card-clearing payout
  - a stale-data condition

  Absence from the help article and docs, not a vendor statement. — [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy); [docs index](https://docs-financy.open-finance.ai/llms.txt)

**Conditions and filters**
- Amount thresholds, percentage thresholds (examples use 10% and 20%), time windows or days of the week, category filters. Users are told to add a clearer threshold to reduce noisy alerts. — [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy)

**Actions**
- Alert or notification; summary, such as last week's expenses; calculation, such as a month-over-month comparison. — same source
- Payment draft. Financy prepares a draft and sends a link to approve it at the bank. The amount and destination appear in the plan before you save. Even when the condition is met, the user must approve in the bank's own secure process. Financy cannot move money itself. — same source
- Recurring tax-invoice draft for approval. Automations "never issue documents and never prepare receipts". The stated reason is that a receipt records that a payment happened, and an unattended run cannot verify that. — [Connect Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u.md); [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md) [documented]
- Customer messaging: "Financy never messages or charges your customers." — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md); [Connect Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u.md)
- Categorisation and matching are not listed as automation actions in any source read. — [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy)

**Delivery channels**
- In the app, the "Automations and Alerts" screen shows configured automations and run results. — same source
- WhatsApp needs a phone number linked under Settings → WhatsApp messages, and the request must say that results go to WhatsApp. If the channel is not linked, Financy asks you to finish linking it when the automation needs it. — same source
- E-mail delivery is not mentioned. — same source

**Concrete examples (translated from the help centre)**
- "Alert me when the checking-account balance drops below ₪1,000."
- "Every Sunday at 09:00, prepare a summary of last week's expenses."
- "At the end of each month, compare restaurant spending to the previous month and tell me if it rose more than 20%."
- "Alert me if a recurring charge rose more than 10% over the previous charge."
- Source: [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy)

**How to create, edit, pause, mute and delete**
- To create: describe it to the agent in chat, click "new automation", or pick a starting point. Each of these opens a chat with an editable draft. The agent asks clarifying questions when essentials are missing. A confirmation card shows timing (event or schedule, conditions, frequency) and the ordered actions. The automation is saved only after you click confirm or write that you approve. — same source
- To edit: click the pencil, describe the change in chat, and approve again. Edits also require approval. Pause with a row toggle, which keeps the settings. Delete with the trash icon plus a confirmation. A muted automation shows its mute end date, and clicking that tag reactivates it. — same source
- A preview shows what would happen with current data. It sends nothing and performs no action. — same source

**Run log and failure handling (the audit trail)**
- Clicking an automation shows its full plan and recent runs. Opening a run shows the data checked, whether the condition was met, which action ran, or the step where an error occurred. — same source
- Each run ends in one of three states: (1) checked and acted; (2) checked, condition not met; (3) stopped because of a problem that needs attention. A failing automation stops at that step and is flagged in its run log. — same source
- The troubleshooting checklist says to check recent runs, the toggle, mute status, WhatsApp linkage, and whether thresholds are too wide. No retry policy or failure notification channel is described. — same source

**Data timing**
- Card data refreshes once a day at about 10:00–10:30. Daily automations run after that refresh, so an alert set for 08:00 may arrive around 11:00, which the article calls expected behaviour. — same source
- Automations currently see only **finalised** transactions, not pending ones. A "yesterday's charges every morning" automation can therefore lag the app by a day or more, and rewording the request or moving the run time does not help. The article says a fix is "in progress". — same source
- Bank auto-refresh: one morning pass on Free and Starter, four passes a day on Pro and Ultra. — [Connections](https://docs-financy.open-finance.ai/docs/connections.md) [documented] (detail in the prior note)

**Plan limits and credit cost**
- Active automations: Free 0, Starter up to 6, Pro up to 10, Ultra up to 10. A counter shows active against the limit. Disabled automations stay listed but don't count. At the limit you must disable one, delete one, or upgrade. — [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy)
- The homepage says automations **do not consume credits**, and gives Starter 6 and Pro 10 without stating Ultra. — [Financy homepage](https://financy.open-finance.ai) [vendor claim]. The automations help article is silent on credits, and the plans-and-credits help article (marked "updated this week") does not mention automations at all. — [Help: plans, prices and credits](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy). **The homepage is the only source for the zero-credit claim.** Creating an automation happens in an agent chat, which presumably uses chat credits, but this is not stated.

**API and configurability**
- The developer docs index lists no automation pages or endpoints. Its pages cover payments, connections, accounts, transactions, merchants, integrations, drafts and MCP. — [docs index (llms.txt)](https://docs-financy.open-finance.ai/llms.txt) [documented, by absence]
- The automations help article describes no API. — [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy)
- No MCP tool for automations appears in the MCP guide or in the Grok plugin's tool list. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md); [Grok plugin README](https://github.com/open-finance-ai/financy-grok-plugin)

**Third-party description**
- A Hebrew review site (affiliate-linked) describes automations as actions defined to run after financial events, or updates when something important happens. It adds no specifics beyond the vendor pages. — [financa.co.il review](https://financa.co.il/financy-סקירה-וחוות-דעת-האם-זו-הדרך-החדשה-לנה/) [secondary]

### Inferences
- Financy automations are a personal-finance and owner-alert layer: cash-low alerts, salary-day summaries, price-creep detection. They are not a workflow engine. They have no AR or AP triggers, no document triggers, no conditional branching beyond simple thresholds, no outbound integrations or webhooks, and no API. A team cannot build or monitor them programmatically, or version them in code.
- Recurring tax invoices are the only automation that touches the books, and each still needs a human click to issue. With the "finalised only" lag and a single refresh around 10:00, automations cannot support same-day operational control.
- The run log (data checked, condition result, action, error step) is a reasonable per-automation audit trail inside the app. No export or API for it was found, so it cannot serve as an external evidence store.
- The ceiling of 10 active automations is per Financy organisation, and an organisation means one business. For a firm with many clients this multiplies into separate subscriptions (see KQ3).

### Gaps
- Whether creating or previewing an automation through chat costs credits, and whether each run costs anything, is not stated on any official help or docs page. Only the homepage claims "no credits".
- The exact trigger catalogue in the product UI could not be seen without signing in. The list above is the union of the examples published.
- There are no failure notifications (e.g. a WhatsApp message when a run fails), no retry semantics, and no documented quiet hours or rate limit.
- The automations article's exact publication date is not available ("more than 3 weeks ago" as of 2026-11-29).

---

## KQ2: Matching and reconciliation (bank credits to invoices, clearing payouts to deposits, marking paid, collection)

### Takeaway
Financy's only bank-to-invoice matching is a "looks paid" flag in the app. It is an inference from a matching bank transfer and does not change the invoice's status in the invoicing system. No API field for it is documented, and it is not an automation action.

The other matching pieces are separate tools:
- Card-clearing payouts are exposed as data, as expected or settled settlements, but no product feature matches them to bank deposits.
- The Gmail-invoice-to-card-charge matching is a recipe that runs in a third-party agent (Base44), not a Financy feature.

Collection support is read-only (receivables ageing) plus agent-drafted reminder text. Financy never contacts customers.

### Cited Findings
- "Looks paid": Financy compares open invoices with bank transactions and flags those whose matching transfer has arrived. The flag reflects the bank transfer and does not change the invoice's status in SUMIT or Invoice4U. SUMIT data is up to about four hours old, so the flag is not real-time. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md); [Connect Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u.md) [documented]
- The homepage gives the principle that an invoice counts as paid when the matching transfer appears in the bank, not when a status is set in the invoicing system. — [Financy homepage](https://financy.open-finance.ai) [vendor claim]
- The receivables API exposes ageing buckets, per-customer rows, and `receivableState`/`statusSource` per open document, but no bank-match field. — [receivables reference](https://docs-financy.open-finance.ai/reference/getreceivables.md) (already in the prior note)
- Card-clearing settlements: `list_clearing_settlements` returns Cardcom payouts to the bank where Cardcom clears the cards. `list_card_transactions` returns Pelecard and Cardcom charges and refunds. Both are read-only. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md). No documented feature joins a settlement to the bank credit; the CLI docs only warn not to add expected and settled payouts together, or to add them to the bank balance. — [CLI docs](https://docs-financy.open-finance.ai/docs/cli.md) (in the prior note)
- Gmail invoice to card charge matching, Base44 recipe:
  - The agent reads invoices and receipts from the last complete month, including PDF and image attachments. It extracts merchant, document number, date, total and currency.
  - It pulls card transactions for the same month plus 7 days either side.
  - It matches on amount and currency, normalised merchant name, and date.
  - Results: Match / Possible match (including all foreign-currency charges until reviewed) / No charge found.
  - When several transactions share an amount, the agent must not guess. It does not delete, move or label mail, and it does not decide tax deductibility.

  — [Base44 guide](https://docs-financy.open-finance.ai/docs/connect-base44-superagent-to-financy-and-whatsapp.md) [documented recipe]
- The MCP guide states "Financy does not read your email." The Gmail leg runs only inside the external agent. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)
- Collection: the agent answers "who still owes me this month" and "drafts a reminder to a late-paying customer". Payment requests are available from Starter up. — [Financy homepage](https://financy.open-finance.ai) [vendor claim]. The connector pages say Financy never messages or charges your customers and describe no reminder feature. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md); [Connect Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u.md)
- Receipts are never drafted by automations. A receipt for a matched payment can be drafted on request, by the in-app agent or an external AI app, and is issued only after approval. — [Connect Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u.md)
- Transaction categorisation: the help centre has a "how to fix a transaction's category" article, so categories are assigned automatically and corrected manually. Not read in detail. — [Help: getting started collection](https://help.open-finance.ai/he/collections/19741556-מתחילים-עם-financy). The agent's memory stores facts stated once (e.g. "this recurring transfer is rent") and applies them later. — [Financy homepage](https://financy.open-finance.ai) [vendor claim]

### Inferences
- How automatic it is:
  - "Looks paid" is automatic but advisory: shown in the app, not written back, not exposed by API.
  - Clearing reconciliation is data only.
  - Gmail matching is a do-it-yourself agent prompt with explicit "possible match" uncertainty.
  - Marking an invoice paid in the source system is never automatic. The only path is a human-approved receipt draft (or Full access, see KQ4).
- Read the "drafts a reminder" claim together with "never messages your customers": the agent writes reminder text and the owner sends it. This reading is an inference, not a vendor statement.
- For an accounting firm, none of this produces a reconciliation record (matched pairs, allocations, residuals, evidence) that could be audited or posted to a ledger.

### Gaps
- The matching rules behind "looks paid" (amount tolerance, date window, partial payments, multiple invoices per transfer) are not published.
- Whether the in-app agent can list "looks paid" invoices in chat, or whether MCP exposes them, is not documented.
- No public description exists of how the auto-categoriser works, its taxonomy for business use (beyond `list_categories` and organisation-own categories), or its accuracy.

---

## KQ3: AI features. In-product chat, credits, what it answers, insights and alerts, reports, dashboards, accountant or multi-client mode

### Takeaway
The in-app agent is a Hebrew-speaking chat with persistent memory. It costs about 1 credit per direct question and about 3–5 per multi-source analysis. Around it sit:
- a daily 09:00 "morning briefing"
- proactive alerts such as duplicate charges
- a weekly summary on all plans
- a cash-flow forecast with 30- and 90-day balance projections
- AI-assembled dashboards that cost about 5 credits per build or change

In dashboards the AI picks widgets but computes no numbers. P&L appears only when the Priority ERP integration supplies it.

There is no accountant mode, no multi-client console and no per-user roles. One account is shared through one login. The vendor positions Financy as preparing organised data for an accountant, not replacing one.

### Cited Findings

**Chat and credits**
- The agent answers questions about bank, card and business data in Hebrew. It remembers facts stated once and applies them in later chats. A direct question costs 1 credit. A multi-source analysis costs about 3–5 credits (homepage FAQ). — [Financy homepage](https://financy.open-finance.ai) [vendor claim]
- The plans help article confirms that chats with Financy's AI consume credits but gives no per-question figure. Other credit costs: manual "refresh now" 20, building or changing a dashboard through chat about 5. Free: API reads, payments, the automatic daily refresh, template dashboards, manual edits, restoring a version. The allowance resets every 30 days, and extra credits can be bought (no prices shown). — [Help: plans, prices and credits](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy) ["updated this week"]
- Monthly credits by plan: Free 100, Starter 500, Pro 1,200, Ultra 6,000. — [Financy homepage](https://financy.open-finance.ai); Ultra is absent from the help article.
- The in-app assistant runs on a Claude model via Google Vertex AI in the EU. — [Privacy policy](https://www.open-finance.ai/privacy-policy) (in the prior note)

**What it answers, and proactive features** (all [vendor claim] from the [Financy homepage](https://financy.open-finance.ai))
- Spending by category, month-over-month comparisons, top-vendor breakdowns.
- Cash-flow forecast with balances, expected charges and pressure points, plus suggestions such as when to time a VAT payment.
- Receivables: who owes this month, open and late invoices. Drafting a reminder.
- Proactive alerts, for example a duplicate charge from the same supplier with the time gap.
- Morning briefing: a daily scan at 09:00 listing the few items that need attention.
- Weekly summary to the phone on all plans including Free. "Smart budgets and alerts" on all plans.
- "Prepares reports" and organised books for the accountant. Export from Starter.

**Dashboards**
- Built by describing them in words, from a template, or with one or two clickable questions. A fixed Overview tab comes first. Widget types: summary cards, bar and line charts, pie charts, cash flow, forecasts (projected balance and expected movements over 30 or 90 days), tables, transaction lists, recurring charges, metrics and progress bars, and a "Findings" card. Up to 24 widgets per dashboard. The last 20 versions are kept, each with an author tag (Financy, manual, restore, template, chat). — [Help: build your own dashboard](https://help.open-finance.ai/he/articles/17834290-איך-בונים-דשבורד-משלכם-ב-financy-ומשנים-אותו-במילים) [vendor claim]
- Data sources:
  - banks, cards and Bit
  - invoicing systems: Invoice4U, Morning, SUMIT, iCount, plus Priority sales documents (Starter)
  - Priority ERP (beta, Pro): P&L, supplier debts, open orders, inventory value

  — same source
- "Financy chooses widgets from a fixed list… All numbers are computed by Financy's code… No AI runs when you view a dashboard." Only the Findings card text is AI-written. P&L figures come from the Priority integration, not from AI calculation. — same source
- Dashboards cannot yet be shared, exported, or scheduled as PDF or e-mail. — same source
- Live dashboard in Claude: an artifact that calls the Financy connector with the viewer's own permissions. — [Help: live dashboard in Claude](https://help.open-finance.ai/he/articles/17230924-איך-בונים-ב-claude-דשבורד-פיננסי-חי-שמתעדכן-מ-financy) (in the prior note)

**Accountant or multi-client mode**
- The homepage says Financy does not replace an accountant. It prepares clean, organised, categorised data for the accountant, who handles reporting, VAT and advice. No accountant portal or multi-client feature is described. — [Financy homepage](https://financy.open-finance.ai)
- Two people share an account by using the same login (same e-mail and password, or the same Google account). Inviting another user with their own credentials "is not currently possible". No roles or permissions are described, and accountant access or multi-organisation views are not covered. — [Help: two people using the same account](https://help.open-finance.ai/he/articles/17887510-איך-שני-אנשים-משתמשים-באותו-חשבון-financy) [vendor claim]
- A separate profile needs a different e-mail address and its own subscription. — [Help: personal and business in one profile](https://help.open-finance.ai/he/articles/17885896-חשבונות-פרטיים-ועסקיים-באותו-פרופיל-צריך-מנוי-נוסף) (in the prior note)
- Unresolved conflict: the prior note cited a Business Systems API organisation policy that can "restrict members to connectors". — [policy reference](https://docs-financy.open-finance.ai/reference/getintegrationpolicy.md). That implies organisation members exist on the API side, while the help centre says separate users cannot be invited.
- Business-account caps: Free 3, Starter 6, Pro 10, Ultra 30, Enterprise 30+. — [Financy homepage](https://financy.open-finance.ai)
- Grok "Financy Business" template disclaimer: it "analyzes transactions and doesn't do bookkeeping", calculates no VAT or provisions, and refers tax questions to an accountant. — [Help: Grok Bot](https://help.open-finance.ai/he/articles/17230940-איך-מחברים-את-financy-ל-grok-bot-financy-personal-ו-financy-business)

### Inferences
- The AI layer is analytics and Q&A on bank data, plus receivables where an invoicing system is connected. It has no ledger, no VAT computation, no P&L for SUMIT, Morning or iCount users (P&L only via Priority, plus Rivhit and SAP B1 through the API per the prior note), and no close process.
- The "code computes, AI selects and narrates" split in dashboards matches the vendor CTO's published design principle (prior note). It is sound, but it means the product's analytics are limited to precomputed metrics.
- The single-login account sharing and the lack of a multi-client console rule out self-serve use by an accounting firm. A firm would need one Financy subscription and login per client, with no cross-client view.

### Gaps
- There is no dedicated help article on the in-app chat itself: its tool list, answer limits, or how memory can be inspected or edited.
- The exact contents of the morning briefing, any monthly report beyond "cash-flow report", and alert types other than duplicates are not published.
- Price per extra credit pack is not published.

---

## KQ4: MCP server, Grok plugin, Base44 Superagent. Tools, read/write split, auth, directory listings

### Takeaway
The hosted MCP (`https://mcp.open-finance.ai/mcp`, OAuth 2.1, scope `mcp:read`, paid plans only) is read-first. It has bank tools, invoicing-receivables tools and card-clearing tools. Its one write family is document drafts (`draft_receipt` and siblings), which issue only after approval in Financy unless the user has set that system to "Full access".

It cannot move money, refresh data, change connections or create automations. Since the prior note it has added Gemini (web) and Antigravity clients. It is listed in Claude's Directory as a Community connector.

The Grok plugin exposes only the 10 bank tools, all marked `readOnlyHint: true`. The Base44 guide offers two paths: CLI with secrets, or direct MCP. Base44's scheduler and WhatsApp channel supply the automation that Financy's own automations lack.

### Cited Findings

**Hosted MCP: what's new since the prior note**
- Clients now covered: Claude (Directory, Community connector, path Customize → Connectors → search "Financy"; direct listing claude.ai/directory/connectors/financy), ChatGPT (developer mode, custom plugin, OAuth with Client ID Metadata Document), Gemini web (custom connector; can't be added from mobile; Gemini activity history must be on), and Antigravity editor and CLI (via `npx -y mcp-remote https://mcp.open-finance.ai/mcp`). — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md) [documented]; blog post "Connecting Financy to Gemini and Antigravity" dated 24 Nov 2026 per [Financy homepage](https://financy.open-finance.ai); help article [Gemini and Antigravity](https://help.open-finance.ai/he/articles/18555411-איך-לחבר-את-financy-ל-gemini-ול-antigravity)
- In Claude, users are told to leave tools on "Needs approval". On Team and Enterprise plans an Owner adds Financy once and each member connects their own Financy account. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)
- Tools named on the MCP guide page:
  - read: balances, accounts, transactions, categories (including the organisation's own), connections, `get_receivables`, `list_invoicing_documents`, `list_card_transactions` (Pelecard or Cardcom), `list_clearing_settlements` (Cardcom payouts)
  - draft: `draft_receipt`
  - named but not described: `get_proposal`

  The guide says drafts (receipts, invoices, credit notes) issue only after approval in Financy unless Full access is on. AccountBook, Yesh Invoice, Pelecard and Cardcom are read-only. — same source. The full union of tool names (including `draft_invoice`, `draft_invoice_receipt`, `draft_credit_note`, and the local-only `refresh_connections`) is in the prior note, from the CLI docs and the `financy` repo README.
- Cannot do: move money, pay, change anything at the bank. The hosted connector cannot refresh, delete or add connections, or approve or cancel drafts (prior note). No automation, payment or webhook tools exist. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md); [Getting started](https://docs-financy.open-finance.ai/docs/getting-started.md)
- Per-system AI access: Settings → MCP connection → "Access from external AI apps", with Off / Read only (the default on connect) / Full access. Full access exists only for systems that accept drafts. Full access is enabled only after an explicit confirmation and lasts one year. If an AI app used Financy in the last 90 days, an e-mail goes out 30 days before expiry and again at expiry. An expired setting counts as Off until "Renew for a year". — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md); [Connect Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u.md)
- AI activity log: under Full access, each document an AI app issues is e-mailed to the user and listed under "AI app activity" (פעולות של אפליקציות AI), directly below the access setting. Export is not mentioned. Issued documents cannot be deleted, only credited. — [Connect Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u.md)
- Under Full access, issued documents are e-mailed to the customer only at an address already on the customer record. — same source
- Auth: OAuth 2.1 via `auth.open-finance.ai`, Dynamic Client Registration or CIMD, one scope `mcp:read`, no client secret shipped. The token stays in the client's connector backend. — [Grok plugin README](https://github.com/open-finance-ai/financy-grok-plugin). ChatGPT's consent screen lists read access to accounts, transactions, balances, loans and securities. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)
- Requirements: Starter, Pro or Ultra (not Free), with at least one bank or card connected. Bank consent typically expires in 90–180 days. When it does, relink the bank in Financy and reconnect the AI connector. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)
- No MCP rate limit or per-call credit cost is published. — same source

**Grok plugin and Grok Bot templates**
- The plugin repo (Apache-2.0, no executable code) points at the hosted MCP. Its 10 tools are `get_status`, `list_connections`, `get_connection`, `list_accounts`, `get_account`, `list_transactions`, `get_transaction`, `list_categories`, `list_providers`, `list_bank_branches`, all `readOnlyHint: true`. — [Grok plugin README](https://github.com/open-finance-ai/financy-grok-plugin)
- Skills: `financy-data-freshness`, `personal-spending-review`, `business-cashflow-review`. The templates tell the bot not to store balances or transactions in memory. — same source
- Financy Personal:
  - shows spend by category against last month, subscriptions, duplicate or unusual charges, monthly instalment total
  - routines: a spending summary every Sunday morning, a subscription check on the 1st of the month

  — [Help: Grok Bot](https://help.open-finance.ai/he/articles/17230940-איך-מחברים-את-financy-ל-grok-bot-financy-personal-ו-financy-business)
- Financy Business:
  - shows the balance per business account, income against expenses, major suppliers and customers, fixed expenses
  - compares expected fixed expenses over the next 30 days with available cash
  - routines: a cash-flow report on the 1st of the month, and a cash check every Monday that warns if expected expenses could push the balance below zero
  - asks once which accounts are business accounts and remembers the answer
  - can read open invoices if Invoice4U is connected

  — same source
- Plan requirement: README says Starter or Pro, help article says Starter or higher. Delivery over WhatsApp or Telegram is not mentioned. — [Grok plugin README](https://github.com/open-finance-ai/financy-grok-plugin); [Help: Grok Bot](https://help.open-finance.ai/he/articles/17230940-איך-מחברים-את-financy-ל-grok-bot-financy-personal-ו-financy-business)
- The vendor CTO's Substack guide to Grok Bot (20 Oct 2026) describes the same templates: recurring charges over 3 months, duplicates and unusual charges over 60 days, budget-pace alerts. — [Substack](https://elironginy.substack.com/p/438) (in the prior note). The help article does not mention budget-pace alerts.

**Base44 Superagent**
- Path 1 (primary): a Superagent Skill wraps the official `npx financy` CLI. `FINANCY_USER_ID`, `FINANCY_CLIENT_ID` and `FINANCY_CLIENT_SECRET` go into Base44 Secrets, the agent must not print secrets or refresh without approval, then WhatsApp is linked by QR code. Path 2: direct MCP with OAuth (Base44 Builder plan or higher). — [Base44 guide](https://docs-financy.open-finance.ai/docs/connect-base44-superagent-to-financy-and-whatsapp.md)
- Capabilities:
  - read accounts, transactions, balances, loans and securities
  - answer questions over WhatsApp
  - run scheduled summaries, e.g. "every Sunday at 08:00, check data freshness, then send a short WhatsApp summary; if data is stale, say so"
  - Gmail invoice matching (KQ2)

  Cannot transfer money, create payments or modify accounts. — same source
- Safety text: a prompt is "a behavioral instruction, not a technical permission boundary". Test every scheduled workflow manually first. Keep account numbers and full names out of automated messages. Rotate the client secret if exposed. — same source

### Inferences
- The draft-scope inconsistency from the prior note is still unresolved. The MCP token carries only `mcp:read`, yet `draft_receipt` is exposed and Full access is described. Most likely the drafts are gated by the per-system AI-apps switch rather than by OAuth scope. The Grok plugin's bank-only tool list may be a subset or may lag. This needs testing before anyone relies on either reading.
- Richer scheduling (weekly WhatsApp digests, Monday cash checks, Gmail matching) comes from the host agent platform (Grok Bot routines, Base44 schedules), not from Financy. Financy is the read-only data source, and automation logic, delivery and memory live in a third party.
- "Full access" is the only autonomous write channel in the whole Financy surface. It issues legally binding tax documents without per-document approval and renews only yearly. That is incompatible with a zero-autonomy-on-irreversible-actions policy.

### Gaps
- The authoritative live tool list of the hosted MCP server (a `tools/list` result) was not retrieved, because that would require OAuth sign-in.
- Whether MCP reads are metered (credits or rate limit) is undocumented.
- The routines and schedules inside the Grok `bots/` directory were not shown in the README summary.
- The ChatGPT Apps directory: the guide describes only a developer-mode custom plugin. No listing in ChatGPT's public app directory was found.

---

## KQ5: Webhooks. Event types, payload, security, retries

### Takeaway
Only payment webhooks are documented: payment status change, plus request-status change for request-to-pay. They are configured per payment through `callbackInformation.webhooks`, or globally in the dashboard. Success and failure go to separate URLs. Security is a shared-secret `customHeaders` and/or an OAuth bearer token that Financy fetches. Request signing, retries, timeouts and ordering are not documented.

A "Connection Status Change" event is listed on the payment-webhooks page, and the homepage mentions "webhooks for connection events". The Connections page, however, documents no webhook and tells integrators to poll. There are no webhooks for transactions, integration syncs, drafts or automations.

### Cited Findings
- Per-payment configuration: `callbackInformation.webhooks` with `enabled`, `successUrl`, `failUrl`, `customHeaders`, `oauth`. The `oauth` object has `enabled`, `clientId`, `clientSecret` (required if enabled), and optional `tokenUrl`, `audience` and `scope`. Financy fetches a token and sends it as `Bearer`. Webhooks can alternatively be enabled "globally" in the Financy dashboard with a success URL and a failure URL. — [Payment webhooks](https://docs-financy.open-finance.ai/docs/payment-webhooks.md) [documented]
- Events listed:
  1. Payment Status Change, for every payment product.
  2. Request status change, for request-to-pay only. It fires when `requestStatus` changes even if `paymentStatus` doesn't. `requestStatus` takes `PENDING`, `RCVD`, `ACCP`, `ACWC` or `RJCT`. A `requestStatus` of `RJCT` is posted to `failUrl` while the payment is still in progress.
  3. Connection Status Change, when a linked bank connection changes state, such as `ACTIVE`/`COMPLETED`/`EXPIRED`. The page defers details to Connections.

  Bulk and standing-order webhook bodies are "unchanged". — same source
- Payload fields: `paymentId`, `paymentStatus`, `userId`, `orgId`, `bankName`, `paymentError {message, type}`, plus `requestStatus` for request-to-pay. Success codes go to `successUrl`, and `RJCT`/`ERROR` to `failUrl`. Where `CANC` goes is not stated. — same source
- The guidance is to respond fast with a 2xx and process asynchronously. Signing, retries, back-off, timeouts, idempotency keys and ordering are not documented. Using webhooks for the final status and polling only as a fallback is also recommended. — same source; [Payment statuses](https://docs-financy.open-finance.ai/docs/payment-statuses.md)
- **Conflict: connection webhooks.** The Connections page documents no webhook. It tells integrators to poll `lastFetchedAt`, which "advances on every attempt". — [Connections](https://docs-financy.open-finance.ai/docs/connections.md). By contrast, the payment-webhooks page lists the connection event, and the homepage says the REST API has "webhooks for connection events". — [Payment webhooks](https://docs-financy.open-finance.ai/docs/payment-webhooks.md); [Financy homepage](https://financy.open-finance.ai)
- Connection statuses that would drive such an event: `CONNECTED`, `ACTIVE`, `COMPLETED` (readable); `FETCHING`, `INACTIVE`, `PARTIALLY_AUTHORIZED` (5-day window), `REPLACED`, `EXPIRED`, `REVOKED`, `TERMINATED_BY_USER`, `SUSPENDED_BY_PROVIDER`, `REJECTED`, `CREDENTIALS_ERROR`, `FETCHING_ERROR`/`ERROR`, `UNKNOWN`. — [Connections](https://docs-financy.open-finance.ai/docs/connections.md)
- The docs index has no webhook pages for transactions, the Business Systems API (syncs, drafts, operations) or automations. Integration changes are delivered by a polling change feed (`/changes`, 35-day retention). — [docs index](https://docs-financy.open-finance.ai/llms.txt); [Business systems API](https://docs-financy.open-finance.ai/docs/business-systems-api.md)

### Inferences
- An external system cannot be event-driven from Financy except on payment outcomes, and possibly connection state, which is unconfirmed. New transactions, new or paid invoices and draft approvals all have to be polled. Polling bank data is free, but it is a snapshot refreshed 1–4 times a day.
- Without signatures, a webhook receiver must rely on a secret header or OAuth bearer, plus a status re-read through `GET /payments/{id}` before acting. The RJCT-but-paid help article (next section) makes that re-read mandatory in practice.

### Gaps
- The connection-webhook payload and configuration are undocumented, and it is unclear whether the event really exists on the Financy API.
- Retry policy, delivery timeout and duplicate-delivery behaviour are undocumented.

---

## KQ6: Payments. Payment requests, transfers, sending to contacts and suppliers, bulk and standing orders, fees, bank authentication

### Takeaway
Financy initiates payments only through the REST API and the app, never through MCP or the Grok plugin. Automations can at most prepare a draft with a bank-approval link.

Products in the Financy API:
- single payments (hosted `payUrl` or direct initiation)
- request-to-pay
- bulk payments (`bulkPaymentInformation`, version v1.8, `bulkType` salaries or suppliers at some banks)
- recurring payments (`periodicPaymentInformation`)

Each payment involves one of the user's connected accounts. Each must be authorised by the payer in their bank's app, and multi-signatory accounts can stall in `PATC`/`PENDING`. Fees are 0.4% / 0.3% / 0.2% depending on plan, with caps on Pro and Ultra, charged on success only.

**[correction]** The prior note said bulk payments and standing orders are B2B-platform-only. The Financy API create-payment doc exposes bulk and periodic fields.

### Cited Findings
- `POST https://api.open-finance.ai/v2/payments`. Required: `paymentInformation.amount` (>0), `currency`, `description`. The payee is either `merchantId` or `creditorName` + `creditorAccountType` (`iban`/`bban`) + `creditorAccountNumber`. Optional fields include `redirectUrl`, `language`, `providerIds`, `paymentService`, `psuId`, `psuCorporateId`, `allowBusiness`, `isBusiness`, `iframe`, `externalId`, `directPayOnly` and `callbackInformation`. The response contains `id` and `payUrl`, for the hosted flow; the direct flow continues via Initiate a Payment. — [Create a payment](https://docs-financy.open-finance.ai/docs/create-a-payment.md) [documented]
- Bulk: `bulkPaymentInformation`, and bulk requests must carry `version: v1.8`. `paymentInformationId` length limits vary by bank (most 35 characters). Discount and Mercantile banks require `bulkType` `salaries` or `suppliers`. Recurring: `periodicPaymentInformation`. Request-to-pay is covered in the API reference. — same source
- Rails via `paymentService`: `masav` (default, under ₪1,000,000), `zahav` (over ₪1,000,000, fees may apply), `fp` (same-bank). — same source
- Every payment needs a connected account as debtor or creditor. Connections can be created only in the Financy UI. `directPayOnly` completes the payment "without the open-banking consent journey". — same source
- Fees on successful payments only: Starter 0.4% (min ₪0.50); Pro 0.3% (min ₪0.50, max ₪3.50); Ultra 0.2% (min ₪0.50, max ₪2.70). The fee is snapshotted at creation and accrues once. Failed or cancelled payments and duplicate webhooks are not charged. For bulk payments the percentage and cap apply per entry and the minimum applies once. Excluded: sandbox, ATM, non-ILS, organisations outside Financy. — same source; [Financy homepage](https://financy.open-finance.ai). Enterprise fees are volume-based, for more than 1,000 payments a month. — [Help: plans](https://help.open-finance.ai/he/articles/15999818-תוכניות-מחירים-וקרדיטים-ב-financy)
- Sandbox: `includeFakeProviders` enables sandbox providers. Without production access, requests hit a sandbox gate. — [Create a payment](https://docs-financy.open-finance.ai/docs/create-a-payment.md)
- Product claims: transfers between your own accounts, payments to contacts and suppliers, and payment requests to collect from customers (Starter and up). "Each payment requires separate approval in your bank's own app. Financy cannot move money on its own." — [Financy homepage](https://financy.open-finance.ai) [vendor claim]
- Statuses: `INIT`, `RCVD`, `ACTC`, `ACWC`, `ACSP`, `ACFC`, `PATC` (needs more authentications), `PENDING` (awaiting more authorisations), `ACSC`/`ACCC` (success, final), `RJCT`, `CANC` (scheduled or recurring only), `ERROR` (failure, final). Per-rail success codes: Masav `ACTC`/`ACWC`/`ACSP`, FP `ACSC`, Zahav `ACCC`. A payment never approved becomes `RJCT`, typically within a week. Returning to `redirectUrl` does not finalise it; the user must press "Approve Payment" in the bank app. Common `RJCT` causes are a joint-account login that doesn't match the owner, insufficient balance, and an exceeded transfer limit. — [Payment statuses](https://docs-financy.open-finance.ai/docs/payment-statuses.md)
- Help article on digital bank-transfer initiation: the payer identifies with account number and ID, chooses a bank, logs in, and approves the transfer (biometrics in the mobile app). The link is valid 15 minutes before the bank redirect. A transfer can wait for joint-account partners' approval. — [Help: initiating a payment](https://help.open-finance.ai/he/articles/11638410-ייזום-תשלום-העברה-בנקאית-דיגיטלית) [June 23, 2025; older item]
- Help articles also cover "RJCT status received but the payment went through" (a status gap against reality) and paying without the payer's account details (`allowUnknownDebtorAccount`, bank-dependent). — [Help: payments collection](https://help.open-finance.ai/he/collections/13548161-תשלומים-והעברות-בנקאיות) (titles only; not read in full)
- Agents: the hosted MCP and the Grok plugin cannot pay or move money. Automations prepare a draft plus a bank-approval link only. — [MCP guide](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md); [Grok plugin README](https://github.com/open-finance-ai/financy-grok-plugin); [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy)
- Payees are managed through the Merchants endpoints (create, list, get, delete). — [docs index](https://docs-financy.open-finance.ai/llms.txt)

### Inferences
- Supplier runs and payroll are technically possible through the Financy API (bulk with `bulkType`). Each run still needs bank-side approval by the account's authorised signatories, which is the correct control. A team's own backend (or script) must build the run, track statuses, re-verify `RJCT`, and reconcile, because no Financy automation or agent does it.
- Where `RJCT` can be wrong (per the help article) and webhooks are unsigned, a payment flow needs an independent check. In practice that means confirming against bank transactions after the next refresh.

### Gaps
- No documentation was read for request-to-pay or periodic payment fields, standing-order cancellation, refunds, or per-bank amount limits, beyond the titles and the summary above.
- Whether `directPayOnly` still needs bank-app approval is not clear from the summary. Verify against the reference before relying on it.
- The "RJCT but paid" and `allowUnknownDebtorAccount` articles were not read in full.

---

## KQ7 (inference): Could Financy's automation layer run a small business's or an accounting firm's finance operations without the team's own backend?

### Takeaway
(Inference throughout.) For a single small business owner who wants alerts, summaries, a cash view, receivables visibility and approved document drafts, Financy plus an external agent host is close to "no backend needed". For finance operations proper, and certainly for an accounting firm, it is not:
- no ledger or close
- no reconciliation record
- no AR or AP workflow triggers
- no automation API or webhooks beyond payments
- automations see only finalised transactions
- no multi-client or roles model
- the only autonomous write (Full access) goes in the wrong direction for controls

### Cited Findings
(Facts this rests on, all cited above.)
- The trigger set is a schedule, salary, low balance, recurring charge up X%, or a month-end category comparison. Actions are an alert, summary, calculation, payment draft or recurring tax-invoice draft. Never issues documents, never drafts receipts, never messages customers. — [Help: automations](https://help.open-finance.ai/he/articles/17230902-איך-יוצרים-ומנהלים-אוטומציות-ב-financy); [Connect Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u.md)
- No automation API. — [docs index](https://docs-financy.open-finance.ai/llms.txt)
- Webhooks for payments only; connection webhook conflicting. — [Payment webhooks](https://docs-financy.open-finance.ai/docs/payment-webhooks.md); [Connections](https://docs-financy.open-finance.ai/docs/connections.md)
- "Looks paid" is advisory and in-app only. — [Connect SUMIT](https://docs-financy.open-finance.ai/docs/sumit.md)
- A single shared login, no invites, no roles. — [Help: two people using the same account](https://help.open-finance.ai/he/articles/17887510-איך-שני-אנשים-משתמשים-באותו-חשבון-financy)
- Full access enables autonomous issuance by AI apps for a year. — [Connect Invoice4U](https://docs-financy.open-finance.ai/docs/invoice4u.md)

### Inferences

**Small business, owner-operated**
- Viable without a backend:
  - Financy automations for low-balance, salary-day and price-creep alerts
  - the morning briefing and weekly summary
  - receivables ageing and "looks paid" in the app
  - the agent drafting invoices and receipts that the owner approves
  - payment drafts approved at the bank
  - a Grok Bot or Base44 agent for Monday cash checks and WhatsApp digests
  - Gmail-to-card document chasing

  The owner remains the approval and judgement layer. Bookkeeping, VAT and filings stay with the accountant.

**Accounting firm**
- Not viable:
  - One subscription and login per client, with 10 automations and 6–30 business accounts per organisation, and no cross-client view.
  - No programmatic creation or monitoring of automations, so no firm-wide standard rules.
  - No evidence store beyond in-app run logs and an AI activity log that cannot be exported.
  - No ledger, VAT or close.
  - No reconciliation output that could be posted or audited.
  - Bank linking only in the UI.

  Everything firm-grade (client roster, rule templates, reconciliation, approvals, evidence, filings) needs the firm's own backend. Financy at best feeds data into it.

**What Financy could replace inside a firm's own stack**
- the owner-facing alert channel (WhatsApp alerts)
- read-only ERP and clearing data for non-SUMIT clients (prior note)
- payment initiation with bank-side approval, bulk included

None of these remove the need for a store and a workflow engine.

**Control posture**
- Financy's default (drafts need approval; banks read-only; payments approved at the bank) fits a cautious policy. The one-click Full access switch does not. A firm adopting Financy should require Read only and check the integration policy and consent endpoints as a pre-flight step, per the prior note.

### Gaps
- None of this was tested in a sandbox: how automations behave end-to-end, whether drafts work from MCP, whether connection webhooks exist, and whether MCP reads are metered.
- No published Enterprise or white-label terms, SLA, or multi-client roadmap. Whether Financy plans an accountant mode is unknown; the only public channel for firms is the referral partner programme (prior note).
