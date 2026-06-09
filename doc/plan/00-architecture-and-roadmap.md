# AI Personal Finance Manager — Architecture & Roadmap (Master Plan)

> This is the top-level document. It explains the **whole-system architecture**, the
> **cross-cutting principles** every agent and service must follow, and a **phased
> roadmap** that paces the full vision into solo-builder-sized milestones.
>
> Read this first, then dive into:
> - [`backend/plan.md`](./backend/plan.md) — the heavy part: LangGraph agents, data, APIs.
> - [`frontend/plan.md`](./frontend/plan.md) — the conversational UI + supporting dashboards.

**Decisions locked for this plan**

| Decision | Choice | Consequence |
|---|---|---|
| Scope | Full-vision blueprint | We design the complete 8-agent system up front; roadmap builds toward it. |
| Data source | Mock/synthetic first, real APIs later | All ingestion sits behind a `FinancialDataProvider` interface. Plaid/Teller plug in later with zero agent changes. |
| Team | Solo / learning project | Roadmap is sequenced into small, individually-shippable milestones. No step assumes parallel hands. |
| Hosting | Cloud-agnostic Docker | Everything containerized. We name managed Postgres/Redis as the only "must be managed eventually" pieces; nothing is vendor-locked. |

---

## 1. The one idea that shapes everything

> **The LLM orchestrates and explains. Deterministic code computes.**

In a finance product, a wrong number is worse than no number. So we draw a hard line:

- **Numbers, forecasts, balances, totals, "can I afford X"** → computed by plain, tested Python functions (the *tools* / *services* layer). Reproducible, auditable, unit-testable.
- **Routing, interpretation, explanation, tone, "what should I ask next"** → the LLM (LangGraph agents).

The LLM never adds up your transactions. It *calls a tool* that adds them up, then explains the result in human language. This single rule is what makes an "AI financial advisor" trustworthy instead of a confident liar. Every agent design below obeys it.

---

## 2. System context (zoomed all the way out)

```mermaid
flowchart TB
    subgraph Clients
        Web["Next.js Web App"]
        Mobile["React Native App (later)"]
    end

    subgraph Backend["Backend (FastAPI + LangGraph)"]
        API["API Layer\n(REST + streaming + auth)"]
        Sup["Finance Supervisor\n(LangGraph orchestrator)"]
        Agents["8 Specialist Agents\n(subgraphs)"]
        Tools["Tools / Services\n(deterministic finance math)"]
        Workers["Background Workers\n(monitoring, schedules, events)"]
    end

    subgraph Persistence
        PG[("PostgreSQL\n+ pgvector")]
        Redis[("Redis\ncache / queues")]
    end

    subgraph External["External (pluggable, later)"]
        Providers["Plaid / Teller /\nOpen Banking"]
        LLM["LLM Provider\n(Claude / OpenAI)"]
        Obs["LangSmith / OTel"]
    end

    Web & Mobile -->|HTTPS / SSE| API
    API --> Sup
    Sup --> Agents
    Agents --> Tools
    Tools --> PG
    API --> PG & Redis
    Workers --> Sup
    Workers --> Redis
    Agents -.-> LLM
    Backend -.-> Obs
    Tools -->|FinancialDataProvider iface| Providers
```

The frontend is deliberately "thin and conversational." Almost all intelligence lives in the backend — hence **backend-heavy**, as you expected.

---

## 3. Cross-cutting architectural principles

These apply to *both* frontend and backend and are non-negotiable:

1. **LLM orchestrates, code computes.** (See §1.)
2. **Durable, resumable workflows.** Financial goals run for months. Every agent run is checkpointed to Postgres so it survives restarts, can be paused for human approval, and resumed later. (LangGraph checkpointer.)
3. **Human-in-the-loop for anything that touches money.** Transfers, cancellations, negotiations, investments → the graph *interrupts*, persists, and waits for explicit user approval via the API. No silent actions, ever.
4. **Provider abstraction at the data edge.** Agents never know whether a transaction came from a mock seed or a real bank. They talk to repositories; repositories are fed by a `FinancialDataProvider`. Swapping mock → Plaid is a config change, not a rewrite.
5. **Two-tier memory.** Short-term (per-conversation thread, via checkpointer) + long-term (cross-conversation user facts/preferences/goals, via a vector-backed Store). Recommendations improve over time because the system *remembers*.
6. **Everything is an event or a request.** Synchronous user questions go through the API. Proactive insights ("your food spend jumped 35%") are produced by background workers reacting to events/schedules. Same agents, two trigger sources.
7. **Privacy & auditability by default.** Sensitive tokens encrypted; every agent recommendation and every executed action written to an immutable audit log. This is a finance app — assume someone will ask "why did the system say that?"

---

## 4. How your goals map to the architecture

You listed concrete user questions. Here's how each is *mechanically* answered, so the vision feels achievable rather than magical:

| User question | Triggered agent(s) | What actually happens |
|---|---|---|
| "Where did my money go this month?" | Spending | Tool aggregates transactions by category → agent narrates. |
| "Can I afford this purchase?" | Budget + Cash Flow | Forecast tool simulates balance after purchase through next payday → agent gives yes/no + reason. |
| "Why am I short before payday?" | Cash Flow + Spending | Recurring-bill timing + spending pattern analysis → agent explains the squeeze. |
| "When can I buy a house?" | Goal + Cash Flow + Life Event Simulator | Savings-rate projection + scenario model → agent gives a date range + what changes it. |
| "Should I pay off debt or invest?" | Investment + (debt model) | Deterministic interest-vs-expected-return comparison → agent explains tradeoff, **does not execute**. |
| "What if I quit my job?" | Life Event Simulator | Income/expense/emergency-fund projection under the scenario → risk assessment. |
| "Is this charge fraud?" | Fraud | Risk-scoring tool on the transaction → agent flags + asks user to confirm. |
| (proactive) "Your subscription's been unused 3 months" | Subscription | Background worker detects usage gap → emits an insight to the user's feed. |

The **Finance Supervisor** is what makes this feel like one assistant: it reads the user's message, decides which specialist(s) to invoke, lets them work (calling tools, possibly interrupting for approval), then synthesizes one coherent answer.

---

## 5. The 8 agents at a glance

Each is a LangGraph **subgraph** with its own internal steps. Full node-by-node designs are in the backend plan (§4). Summary:

| # | Agent | Trigger | Key tools it calls | Can request approval? |
|---|---|---|---|---|
| 1 | Spending Intelligence | ask + scheduled | categorize, aggregate, detect_anomaly | no |
| 2 | Subscription Management | ask + scheduled | detect_subscriptions, usage_gap, cancel* | **yes** (cancel) |
| 3 | Cash Flow Prediction | ask + scheduled | forecast_balance, simulate_purchase | no |
| 4 | Savings Goal | ask + scheduled | goal_feasibility, savings_plan, track_goal | no |
| 5 | Financial Coach | scheduled (proactive) | analyze_health, find_weaknesses | no |
| 6 | Life Event Simulator | ask | simulate_scenario (income/expense/risk) | no |
| 7 | Negotiation | ask | analyze_bill, find_alternatives, negotiate* | **yes** (negotiate) |
| 8 | Fraud Detection | event (new txn) | risk_score, investigate, alert* | **yes** (block/confirm) |

`*` = an action with real-world side effects → always behind a human-in-the-loop interrupt.

---

## 6. Phased roadmap (paced for a solo builder)

The blueprint is the whole system; you don't build it all at once. Each phase below ends with **something demonstrable**. Ship the vertical slice, then widen.

> Rule of thumb: never build an agent without a way to *see* it work (chat UI or a test harness). Vertical slices over horizontal layers.

### Phase 0 — Foundations *(get the skeleton breathing)*
- Monorepo (pnpm + turborepo): `apps/api`, `apps/web`, `packages/shared-types`.
- `docker-compose` with Postgres (+pgvector) and Redis.
- FastAPI skeleton with health check + auth stub.
- Domain schema migrations: users, accounts, transactions, categories.
- `FinancialDataProvider` interface + `MockProvider` that **seeds realistic synthetic data** (salary, rent, groceries, subscriptions, an anomaly or two). This seed data is your test fixture for *every* later phase.
- **Done when:** `docker compose up` gives you an API returning seeded transactions for a test user.

### Phase 1 — First agent, end to end *(prove the core loop)*
- Wire LangGraph into FastAPI. Compile a graph with a **single Spending agent** (no supervisor yet).
- Implement its tools as deterministic functions (categorize, aggregate, anomaly).
- Streaming chat endpoint (SSE).
- Minimal Next.js chat page that streams tokens.
- **Done when:** you type "where did my money go?" in the browser and get a correct, streamed answer computed from seed data.

### Phase 2 — Supervisor, memory, approvals *(make it a system)*
- Add the **Finance Supervisor** routing to Spending (+ a second agent, e.g. Cash Flow).
- Add Postgres **checkpointer** (durable threads) and the long-term **Store** (user facts via pgvector).
- Implement **human-in-the-loop**: build a "cancel subscription" path that `interrupt()`s; expose approve/reject API; build the **Approval Inbox** UI.
- **Done when:** a recommendation pauses for your approval in the UI, and resuming continues the exact workflow.

### Phase 3 — Widen the agent roster *(breadth on a proven spine)*
- Add Budget, Bills, Subscription, Savings/Goal agents (each = subgraph + tools).
- Goal CRUD + goal-progress views in the UI.
- Cash-flow forecast chart in the UI.
- **Done when:** the supervisor correctly routes 6 agents and you can create + track a savings goal.

### Phase 4 — Proactive monitoring *(stop waiting to be asked)*
- Background worker + scheduler (start with APScheduler/Redis; abstract behind an interface so Kafka/NATS can replace it).
- Event flow: "new transaction" → Fraud + Spending checks. Schedules: daily forecast, weekly coach, monthly report.
- **Insights/Notifications feed** in the UI (push + inbox).
- **Done when:** seeding a "suspicious" transaction produces a fraud alert in your feed without you asking.

### Phase 5 — Advanced agents *(the wow features)*
- Fraud, Negotiation, Life Event Simulator, plus future Investment & Tax agents.
- Scenario Simulator UI ("what if I quit my job?" → projection + risk).
- **Done when:** a life-event simulation returns a believable multi-month projection with a risk readout.

### Phase 6 — Real data, mobile, hardening *(production posture)*
- Implement `PlaidProvider` (or region-appropriate) behind the existing interface; flip config.
- React Native (Expo) app reusing the shared API client + types.
- Observability (LangSmith traces + OTel), security pass (encryption, audit log review), rate limits, eval harness for agent answer quality.
- **Done when:** a real (sandbox) bank account flows through unchanged agents, on a mobile device, with traces in LangSmith.

---

## 7. Risk register (the things that actually sink projects like this)

| Risk | Why it's dangerous here | Mitigation baked into the plan |
|---|---|---|
| LLM doing arithmetic | Confidently wrong financial numbers destroy trust | §1 — all math in deterministic tools, unit-tested |
| Scope creep (8 agents at once) | Solo builder burns out before shipping anything | §6 — vertical slices; one agent fully working before the next |
| Coupling agents to Plaid early | Plaid friction blocks all agent work; region mismatch | Provider abstraction; mock-first |
| Long workflows losing state | Goals span months; a restart can't reset progress | Postgres checkpointer from Phase 2 |
| Silent money actions | A wrong auto-cancel/transfer is catastrophic & erodes trust | HITL interrupts on every side-effecting action |
| Untestable "intelligence" | "Seems fine" isn't a quality bar for finance | Eval harness (Phase 6) + deterministic tool tests from day one |
| Memory drift / stale facts | Old income/goal data → bad advice | Long-term Store with explicit update paths; agents re-verify before acting |

---

## 8. Definition of "achieved"

You'll know the project has hit its vision when, from one chat box, a user can:

1. Ask any question in §4 and get a **correct, explained, data-grounded** answer.
2. Receive **proactive** insights they didn't ask for.
3. Be asked to **approve** before anything touching money happens.
4. Watch a **months-long goal** track and adapt over time.
5. Run a **life-event simulation** and see the financial consequences before deciding.

Everything in the two sibling plans exists to make those five things real.
