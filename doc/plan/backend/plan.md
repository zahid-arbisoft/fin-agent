# Backend Plan — FastAPI + LangGraph Multi-Agent Finance System

> The backend is where ~80% of this product lives. This document specifies the
> **layered architecture**, the **LangGraph orchestration model**, **every agent's
> internal design**, the **data model**, **persistence & memory**, **human-in-the-loop**,
> **proactive monitoring**, the **API surface**, and **security/observability**.
>
> Companion docs: [`00-architecture-and-roadmap.md`](../00-architecture-and-roadmap.md) (start here),
> [`frontend/plan.md`](../frontend/plan.md).

---

## 1. Guiding rule (repeated because it governs every decision)

**The LLM orchestrates and explains; deterministic, tested Python computes every number.**
Agents call *tools*; tools call *services*; services do math and read repositories. The LLM never sums a column itself.

---

## 2. Layered architecture

```mermaid
flowchart TB
    A["1. API Layer — FastAPI routers, auth, SSE/WS, request/response schemas"]
    B["2. Orchestration Layer — Finance Supervisor + 8 agent subgraphs (LangGraph)"]
    C["3. Tools Layer — LangChain tools the agents may call (thin wrappers)"]
    D["4. Services / Domain Layer — financial computations, business rules (pure-ish, tested)"]
    E["5. Data Access Layer — repositories over SQLAlchemy/SQLModel"]
    F["6. Integration Layer — FinancialDataProvider, message bus, notifications, LLM client"]
    G["7. Persistence — PostgreSQL (+pgvector), Redis"]

    A --> B --> C --> D --> E --> G
    D --> F
    B -.->|checkpoint + store| G
    F -.-> Ext["Plaid / Teller / LLM / OTel"]
```

**Why this ordering matters:** dependencies point downward only. The orchestration layer depends on tools; tools depend on services; services depend on repositories. Nothing low-level imports LangGraph. This keeps your financial logic testable *without* spinning up an LLM, and lets you reuse the same services from background workers.

### Suggested module layout

```text
apps/api/
├── pyproject.toml
├── alembic/                      # migrations
├── src/finagent/
│   ├── main.py                   # FastAPI app factory, lifespan, router wiring
│   ├── config.py                 # pydantic-settings; env-driven, 12-factor
│   ├── api/                      # ── Layer 1
│   │   ├── deps.py               # auth, db session, current_user
│   │   ├── routes/
│   │   │   ├── chat.py           # invoke + stream
│   │   │   ├── approvals.py      # HITL approve/reject
│   │   │   ├── goals.py
│   │   │   ├── accounts.py
│   │   │   ├── transactions.py
│   │   │   ├── insights.py       # proactive feed
│   │   │   └── simulations.py    # life-event scenarios
│   │   └── schemas/              # pydantic request/response DTOs
│   ├── agents/                   # ── Layer 2 (LangGraph)
│   │   ├── state.py              # shared AgentState schema
│   │   ├── supervisor.py         # builds the supervisor graph
│   │   ├── graph.py              # compiles full graph + checkpointer + store
│   │   ├── prompts/              # system prompts per agent
│   │   └── specialists/
│   │       ├── spending.py
│   │       ├── subscription.py
│   │       ├── cashflow.py
│   │       ├── savings_goal.py
│   │       ├── coach.py
│   │       ├── life_event.py
│   │       ├── negotiation.py
│   │       └── fraud.py
│   ├── tools/                    # ── Layer 3 (thin @tool wrappers over services)
│   │   ├── spending_tools.py
│   │   ├── cashflow_tools.py
│   │   ├── goal_tools.py
│   │   └── ...
│   ├── services/                 # ── Layer 4 (the real logic, NO LangGraph imports)
│   │   ├── categorization.py
│   │   ├── anomaly.py
│   │   ├── forecast.py
│   │   ├── goal_planning.py
│   │   ├── subscription_detect.py
│   │   ├── fraud_scoring.py
│   │   └── scenario.py
│   ├── repositories/             # ── Layer 5
│   │   ├── base.py
│   │   ├── transactions.py
│   │   ├── accounts.py
│   │   ├── goals.py
│   │   └── insights.py
│   ├── integrations/             # ── Layer 6
│   │   ├── providers/
│   │   │   ├── base.py           # FinancialDataProvider interface
│   │   │   ├── mock.py           # synthetic seed data (now)
│   │   │   └── plaid.py          # (later)
│   │   ├── bus.py                # event bus interface (+ redis/inmemory impl)
│   │   ├── notifications.py
│   │   └── llm.py                # model client factory
│   ├── workers/                  # background monitoring + schedules
│   │   ├── scheduler.py
│   │   └── consumers.py
│   ├── models/                   # ── Layer 7 (ORM models)
│   └── db.py                     # engine, session, pgvector setup
└── tests/
    ├── services/                 # fast, deterministic, no LLM
    ├── agents/                   # graph routing + HITL
    └── api/
```

---

## 3. Orchestration model (LangGraph)

### 3.1 Topology — Supervisor with specialist subgraphs

```mermaid
flowchart TD
    Start([User message / event]) --> Sup{{Finance Supervisor}}
    Sup -->|route| Spend[Spending]
    Sup -->|route| Sub[Subscription]
    Sup -->|route| Cash[Cash Flow]
    Sup -->|route| Goal[Savings Goal]
    Sup -->|route| Coach[Coach]
    Sup -->|route| Life[Life Event Sim]
    Sup -->|route| Neg[Negotiation]
    Sup -->|route| Fraud[Fraud]
    Spend & Sub & Cash & Goal & Coach & Life & Neg & Fraud --> Sup
    Sup -->|synthesize| End([Final answer / insight])
    Neg -.->|interrupt| HITL{{Human Approval}}
    Sub -.->|interrupt| HITL
    Fraud -.->|interrupt| HITL
    HITL -.->|resume| Sup
```

The **supervisor** is itself an LLM node with a routing prompt and the specialists exposed as handoff targets. It can call one specialist or several in sequence, then synthesize. Use LangGraph `Command(goto=...)` for routing and a shared state object that accumulates each specialist's findings.

> **Why supervisor (not a flat react-agent with 40 tools)?** Separation of concerns, smaller per-agent prompts (cheaper + more accurate), independent testing/evaluation per agent, and clean ownership of which agents may trigger human approval. It also matches your spec diagram exactly.

### 3.2 Shared state

```python
# agents/state.py
class AgentState(TypedDict):
    user_id: str
    messages: Annotated[list[AnyMessage], add_messages]
    # supervisor scratchpad
    route_history: list[str]
    # accumulated specialist outputs (structured, not prose)
    findings: dict[str, Any]
    # set when an agent needs human approval
    pending_action: Optional[PendingAction]
```

Findings are **structured** (numbers, not sentences) so the supervisor can synthesize accurately and so we can render them in the UI without re-parsing prose.

### 3.3 Specialist subgraph anatomy (template)

Every specialist follows the same skeleton, mirroring your spec's per-agent workflows:

```text
[ingest context] -> [call deterministic tool(s)] -> [interpret w/ LLM] -> [(optional) propose action]
```

The "interpret" node is the only place the LLM sees numbers — and it sees *results*, never raw rows to add up.

### 3.4 Model strategy

- Default to a strong model (Claude Opus/Sonnet class) for the supervisor and interpretation nodes.
- Use a cheaper/faster model for high-volume deterministic-adjacent steps (e.g., categorization fallback).
- Wrap model selection in `integrations/llm.py` so swapping providers/models is one place.

---

## 4. The 8 agents — internal designs

Each agent below lists: **purpose**, **graph (nodes)**, **tools (deterministic services)**, and **output**. Tools are thin `@tool` wrappers; the real work is in `services/`.

### 4.1 Spending Intelligence
- **Nodes:** `categorize → aggregate → detect_anomaly → interpret`.
- **Tools/services:** `categorization.categorize_transactions` (rules first, LLM fallback for unknowns), `analytics.aggregate_by_category(period)`, `anomaly.detect(category, period)` (z-score / rolling-mean deviation vs the user's own history).
- **Output (structured):** `{by_category: [...], anomalies: [{category, pct_change, direction}], top_categories: [...]}`.

### 4.2 Subscription Management
- **Nodes:** `detect_subscriptions → usage_analysis → cost_analysis → propose_cancel → [interrupt] → record`.
- **Tools/services:** `subscription_detect.find_recurring()` (clusters merchant + amount + cadence), `usage_gap()` (last-seen vs cadence), `price_change()`.
- **HITL:** `propose_cancel` raises `interrupt()` with the candidate; resumes only on approval.
- **Output:** detected subs, unused/duplicate/price-increase flags, proposed cancellations (pending approval).

### 4.3 Cash Flow Prediction
- **Nodes:** `gather_inputs → forecast → (optional) simulate → interpret`.
- **Tools/services:** `forecast.project_balance(horizon)` = current balance + scheduled income (payday model) − recurring bills − predicted discretionary spend (from historical run-rate). `forecast.simulate_purchase(amount, date)` overlays a one-off.
- **Output:** balance timeline, predicted low point + date, shortfall warning, payday date. This directly answers "will I run out before payday?" and powers "can I afford X?".

### 4.4 Savings Goal
- **Nodes:** `analyze_capacity → feasibility → build_plan → interpret`.
- **Tools/services:** `goal_planning.monthly_capacity()` (income − essential − discretionary baseline), `feasibility(target, deadline)`, `savings_plan()` (monthly target, projected completion date, required spending adjustments), `track_goal()` (progress vs plan).
- **Output:** monthly target, completion date, gap analysis, suggested cuts. Persists a `goal` + recurring tracking (ties into Phase 4 schedules).

### 4.5 Financial Coach (proactive)
- **Nodes:** `assess_health → find_weaknesses → prioritize → interpret`.
- **Tools/services:** `health.score()` across savings rate, emergency-fund months, credit utilization, idle cash, discretionary ratio.
- **Trigger:** primarily **scheduled** (weekly) → emits insights to the feed. Also answerable on demand.
- **Output:** ranked, actionable recommendations with the metric behind each.

### 4.6 Life Event Simulator
- **Nodes:** `parse_scenario → project_income → project_expenses → emergency_fund_analysis → risk_assessment → interpret`.
- **Tools/services:** `scenario.simulate(params)` — a deterministic model that takes scenario parameters (income delta, new recurring costs, one-off costs, location cost-of-living factor) and projects N months of cash flow + runway + risk score.
- **Output:** multi-month projection, runway in months, risk readout, "what would make this safe" levers. Answers "what if I quit?", "can I afford a house?", "what if I move to Dubai?".

### 4.7 Negotiation
- **Nodes:** `analyze_bill → find_alternatives → build_strategy → propose → [interrupt] → record`.
- **Tools/services:** `negotiation.analyze(bill)`, `find_alternatives(category)`, `strategy_template()`.
- **HITL:** proposes savings actions / scripts; never contacts a provider without approval.
- **Output:** savings opportunities, negotiation templates, alternative providers (pending approval to act).

### 4.8 Fraud Detection (event-driven)
- **Nodes:** `risk_score → investigate → propose_alert → [interrupt] → record`.
- **Tools/services:** `fraud_scoring.score(txn)` — rules + behavioral baseline (new merchant, geo anomaly, duplicate charge, amount outlier, velocity).
- **Trigger:** **event** on every new transaction (Phase 4 worker). High score → alert + ask user to confirm/deny.
- **Output:** risk score, reasons, alert (pending user confirmation).

---

## 5. Data model

Core entities (PostgreSQL via SQLAlchemy/SQLModel; migrations via Alembic):

```mermaid
erDiagram
    USER ||--o{ ACCOUNT : owns
    USER ||--o{ GOAL : sets
    USER ||--o{ INSIGHT : receives
    USER ||--o{ APPROVAL : decides
    ACCOUNT ||--o{ TRANSACTION : has
    CATEGORY ||--o{ TRANSACTION : labels
    ACCOUNT ||--o{ RECURRING : has
    RECURRING ||--o{ SUBSCRIPTION : may_be
    USER ||--o{ DEBT : owes
    USER ||--o{ HOLDING : invests
    USER ||--o{ AUDIT_LOG : generates

    TRANSACTION {
        uuid id
        uuid account_id
        date posted_at
        decimal amount
        string merchant
        uuid category_id
        string raw_descriptor
        string source  "mock|plaid|..."
    }
    GOAL {
        uuid id
        string name
        decimal target_amount
        date target_date
        decimal current_amount
        string status
    }
    RECURRING {
        uuid id
        string merchant
        decimal amount
        string cadence  "monthly|weekly|annual"
        date last_seen
    }
    APPROVAL {
        uuid id
        string thread_id   "links to LangGraph run"
        jsonb action
        string status      "pending|approved|rejected"
    }
```

Additional tables: `budgets`, `categories` (taxonomy), `insights` (proactive feed items), and `audit_log` (append-only). Use `Decimal`/`numeric` for money — **never floats**.

> **Provider abstraction note:** `TRANSACTION.source` records origin. The `MockProvider` writes `source='mock'`; later providers write their own. Agents/services filter by user, never by source — so the swap is invisible to them.

---

## 6. Persistence, checkpointing & memory

Three distinct stores, all in Postgres (keeps the solo stack small):

1. **Application data** — the tables in §5 (your SQLAlchemy models).
2. **Checkpointer (short-term / thread memory)** — `langgraph-checkpoint-postgres`. Every graph step is persisted, so runs are **durable and resumable** (essential for HITL pauses and month-long goal workflows). Thread id = conversation id.
3. **Long-term Store (cross-thread memory)** — LangGraph `Store` backed by Postgres + **pgvector**. Holds durable user facts: income history, risk tolerance, stated goals, preferences, recurring corrections ("that 'AMZN' charge is groceries"). Agents read it at the start of a run and write to it when they learn something stable.

```mermaid
flowchart LR
    Run["Agent run (thread)"] -->|every step| CP[("Checkpointer\nPostgres")]
    Run -->|learned facts| ST[("Store + pgvector\nPostgres")]
    Run -->|reads at start| ST
    CP -->|resume after restart/approval| Run
```

Redis is for **caching** (hot forecasts, dashboard aggregates) and as the **first event/queue backend** (Phase 4), not for source-of-truth state.

---

## 7. Human-in-the-loop (HITL)

The mechanism, end to end:

1. An action node in Subscription/Negotiation/Fraud calls LangGraph `interrupt(payload)` where `payload` describes the proposed action.
2. The graph **persists via checkpointer and halts.** The API run returns a "pending approval" status; a row is written to `APPROVAL` with `thread_id`.
3. Frontend shows it in the **Approval Inbox**.
4. User approves/rejects → `POST /approvals/{id}` → backend **resumes the graph** (`Command(resume=decision)`) from the exact interrupted step.
5. On approval, the action executes (in mock-land: a simulated effect + audit-log entry; later: a real provider call). On rejection, the agent records the decision and moves on.

Everything money-touching routes through this. Nothing executes on the LLM's say-so alone.

---

## 8. Proactive monitoring & events (Phase 4+)

Two trigger sources besides user chat:

- **Events:** new transaction → publish `txn.created` → consumers run **Fraud** (risk score) and **Spending** (anomaly check). Start with a Redis Streams / in-memory bus behind `integrations/bus.py`; the interface lets you drop in Kafka/NATS/RabbitMQ later without touching consumers.
- **Schedules:** `workers/scheduler.py` (APScheduler to start) runs daily cash-flow forecast, weekly coach pass, monthly report. Each schedule kicks off the relevant agent run; outputs become `INSIGHT` rows + notifications.

```mermaid
flowchart LR
    Txn["New transaction\n(mock seed / provider)"] -->|publish txn.created| Bus[(Event Bus)]
    Bus --> FraudC["Fraud consumer"]
    Bus --> SpendC["Spending consumer"]
    Sched["Scheduler"] --> CashJob["Daily forecast"]
    Sched --> CoachJob["Weekly coach"]
    FraudC & SpendC & CashJob & CoachJob --> Insights[("INSIGHT feed")]
    Insights --> Notify["Notifications -> frontend"]
```

---

## 9. API surface (FastAPI)

| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/login` `/auth/refresh` | JWT auth |
| POST | `/chat` | Invoke supervisor (returns run id) |
| GET | `/chat/{thread}/stream` | SSE token stream of the run |
| GET | `/chat/{thread}/history` | Conversation history (from checkpointer) |
| GET | `/approvals` | List pending approvals |
| POST | `/approvals/{id}` | Approve/reject → resume graph |
| GET/POST/PATCH | `/goals` | Goal CRUD + progress |
| GET | `/accounts` `/transactions` | Read financial data (provider-agnostic) |
| GET | `/insights` | Proactive feed |
| POST | `/simulations` | Run a life-event scenario |

- **Streaming:** SSE for chat token streaming (simpler than WS for one-way streams; add WS only if you need bidirectional).
- **Auth & isolation:** JWT; every repository call is scoped by `user_id` from the token. No cross-user reads, ever.
- **Validation:** pydantic schemas at the boundary; money as `Decimal`.
- **Deployment option:** for a learning project, **embed the compiled graph inside FastAPI** (one service, easy to debug). If you later want managed orchestration, LangGraph Platform/Server can host the graph and FastAPI becomes a thin BFF — keep that door open by isolating graph construction in `agents/graph.py`.

---

## 10. Security, observability, testing

**Security (finance-grade, scaled to solo):**
- Encrypt sensitive secrets/tokens at rest (KMS/sealed env; field-level for provider tokens later).
- Append-only `audit_log` for every recommendation and every executed action.
- Strict per-user data scoping; rate limiting on chat/sim endpoints.
- No PII in logs/traces; redact at the logging boundary.

**Observability:**
- **LangSmith** for agent traces (you'll live in these while debugging routing + tool calls).
- **OpenTelemetry** for HTTP/db spans and latency metrics.
- Structured JSON logs with a request/thread correlation id.

**Testing (the part that makes this trustworthy):**
- `tests/services/` — fast, deterministic, **no LLM**. This is where forecast/anomaly/fraud/goal math is proven. High coverage here is the whole ballgame.
- `tests/agents/` — supervisor routing + HITL interrupt/resume, using a stubbed/fake model so they're fast and deterministic.
- `tests/api/` — endpoint contracts against seeded data.
- **Agent answer evals (Phase 6):** a small dataset of (question → expected structured finding) pairs run through LangSmith to catch quality regressions when you change prompts/models.

---

## 11. Backend build order (mirrors roadmap §6)

1. **P0:** scaffolding, docker-compose (PG+pgvector, Redis), domain migrations, `MockProvider` + seed.
2. **P1:** Spending agent + its services + SSE chat endpoint (no supervisor).
3. **P2:** Supervisor + checkpointer + Store + HITL (cancel-subscription path) + approvals API.
4. **P3:** Budget, Bills, Subscription, Savings/Goal agents + goals API.
5. **P4:** event bus + scheduler + Fraud/Spending consumers + insights API.
6. **P5:** Negotiation, Life Event Simulator (+ future Investment/Tax) + simulations API.
7. **P6:** `PlaidProvider`, observability, security hardening, eval harness.

Each step ends with passing service tests + a thing you can hit from the browser.
