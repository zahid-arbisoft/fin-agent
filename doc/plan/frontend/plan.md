# Frontend Plan — Conversational Finance Client (Next.js + React Native)

> The product's thesis is *"answers, not dashboards."* So the frontend is **chat-first**,
> with visualizations playing a **supporting** role (a forecast chart next to the answer,
> not a wall of widgets you have to interpret yourself). It's a thin, streaming, real-time
> client over a backend-heavy system.
>
> Companion docs: [`00-architecture-and-roadmap.md`](../00-architecture-and-roadmap.md) (start here),
> [`backend/plan.md`](../backend/plan.md).

---

## 1. Product principles for the UI

1. **Conversation is the primary surface.** The home screen is a chat with the assistant, not a dashboard grid.
2. **Visuals support answers, they don't replace them.** When the assistant says "you'll dip to $432 on June 30," it renders a small forecast chart *inline* with that message — generated from the structured `findings` the backend returns, not re-computed in the browser.
3. **Proactivity is first-class.** Insights the user *didn't* ask for (fraud alerts, spend spikes) get their own always-visible feed + notifications.
4. **Approvals are unmissable.** Anything touching money surfaces as a blocking-but-friendly card in an Approval Inbox; nothing happens until the user taps approve.
5. **Streaming everywhere.** Token-by-token responses; the UI feels alive, not like a form submit.
6. **One codebase of truth for types.** API types are shared from the backend so the client can't drift.

---

## 2. Stack

| Concern | Choice | Why |
|---|---|---|
| Framework | **Next.js (App Router) + TypeScript** | RSC for fast initial loads; great streaming story; matches your stack. |
| Mobile (later) | **React Native (Expo)** | Reuses the API client + shared types from the monorepo. |
| Styling/UI | **Tailwind + shadcn/ui (Radix primitives)** | Accessible, fast to build a clean design system solo. |
| Server state | **TanStack Query** | Caching, refetch, optimistic updates for goals/approvals. |
| Client state | **Zustand** | Tiny; for chat composer, UI toggles. Avoid Redux overhead. |
| Streaming | **SSE consumer hook** (or `@langchain/langgraph-sdk` `useStream` if you adopt LangGraph Platform) | Matches backend SSE; one-way token stream. |
| Charts | **Recharts** (or visx if you outgrow it) | Forecast lines, category breakdowns, goal progress. |
| Forms | **react-hook-form + zod** | Goal creation, scenario inputs; zod mirrors backend validation. |
| Auth | **Auth.js** *or* backend-issued JWT in httpOnly cookie | Keep tokens out of JS where possible. |
| Types | **OpenAPI-generated client** from FastAPI schema → `packages/shared-types` | Single source of truth; no manual DTOs. |

---

## 3. Architecture

```mermaid
flowchart TB
    subgraph App["Next.js App Router"]
        Routes["Routes / pages"]
        Features["Feature modules\n(chat, goals, insights, approvals,\naccounts, simulations, subscriptions)"]
        DS["Design system\n(shadcn/ui components)"]
    end
    subgraph DataLayer["Data layer"]
        Client["Typed API client\n(OpenAPI-generated)"]
        Query["TanStack Query hooks"]
        Stream["useChatStream (SSE)"]
        Store["Zustand UI store"]
    end
    Routes --> Features --> DS
    Features --> Query --> Client
    Features --> Stream
    Features --> Store
    Client -->|HTTPS| API["FastAPI backend"]
    Stream -->|SSE| API
```

**Dependency direction:** feature modules depend on the data layer and the design system; the design system depends on nothing app-specific (pure presentational). This keeps components reusable across web and (later) shared logic with React Native.

### Suggested layout (inside the monorepo)

```text
apps/web/
├── app/                          # App Router
│   ├── (auth)/login/
│   ├── (app)/
│   │   ├── chat/[thread]/page.tsx     # primary surface
│   │   ├── insights/page.tsx          # proactive feed
│   │   ├── approvals/page.tsx         # HITL inbox
│   │   ├── goals/page.tsx
│   │   ├── accounts/page.tsx
│   │   └── simulate/page.tsx          # life-event scenarios
│   └── layout.tsx
├── features/
│   ├── chat/
│   │   ├── ChatThread.tsx
│   │   ├── MessageBubble.tsx
│   │   ├── Composer.tsx
│   │   ├── useChatStream.ts           # SSE hook
│   │   └── findings/                  # renders structured findings inline
│   │       ├── ForecastChart.tsx
│   │       ├── CategoryBreakdown.tsx
│   │       └── GoalProgressCard.tsx
│   ├── approvals/
│   │   ├── ApprovalInbox.tsx
│   │   └── ApprovalCard.tsx
│   ├── insights/InsightFeed.tsx
│   ├── goals/{GoalList,GoalForm,GoalDetail}.tsx
│   └── simulate/ScenarioForm.tsx
├── lib/
│   ├── api/                      # generated client + fetch wrapper (auth, errors)
│   └── auth/
└── components/ui/                # shadcn/ui design system

packages/shared-types/           # generated from backend OpenAPI; used by web + mobile
```

---

## 4. Key screens & components

### 4.1 Chat (the home surface)
- Streaming message list; assistant messages can embed **finding renderers**.
- The backend returns structured `findings` (e.g. a forecast timeline). The frontend maps a finding `type` → a renderer (`ForecastChart`, `CategoryBreakdown`, `GoalProgressCard`). This is how "answers" get just enough visualization without becoming a dashboard.
- Composer with suggested prompts ("Where did my money go?", "Can I afford a $1,200 trip?").

### 4.2 Approval Inbox (HITL)
- Lists `pending` approvals from `GET /approvals`.
- Each `ApprovalCard` shows the proposed action (cancel sub / negotiate / fraud confirm), the reasoning, and **Approve / Reject**.
- On action → `POST /approvals/{id}` → optimistic update → backend resumes the paused graph. A small "resumed → done" toast closes the loop.

### 4.3 Insights feed (proactive)
- Reverse-chron list of `INSIGHT` items (spend spike, unused subscription, fraud alert, weekly coaching).
- Unread badge; tapping an insight can deep-link into a chat thread that elaborates.

### 4.4 Goals
- Create goal (name, target, date) → `GoalForm` (react-hook-form + zod).
- `GoalDetail` shows monthly target, projected completion date, and progress vs plan (chart). Data straight from the Savings Goal agent's structured output.

### 4.5 Life-event simulator
- `ScenarioForm` collects scenario params (quit job / buy house / relocate). Submits to `POST /simulations`.
- Renders the projection (multi-month cash-flow line), runway, and a risk readout. Same finding-renderer pattern as chat.

### 4.6 Accounts / transactions
- Read-only views of provider-agnostic data (works identically on mock or real data). Mostly for transparency and debugging in early phases.

---

## 5. Real-time & data-fetching patterns

- **Chat streaming:** `useChatStream` opens an SSE connection to `/chat/{thread}/stream`, appends tokens to the in-flight assistant message, and on completion attaches any `findings`. Handle reconnect + abort on unmount.
- **Server state:** TanStack Query for goals, approvals, insights, accounts — with `staleTime` tuned per resource (insights short, accounts longer). Use **optimistic updates** for approval decisions and goal edits.
- **Notifications:** poll `/insights` (simple) in early phases; upgrade to SSE/WebSocket push in Phase 4 when the event bus exists. Keep this behind a single `useNotifications` hook so the transport can change invisibly.
- **Auth:** prefer backend-issued JWT in an httpOnly cookie; the fetch wrapper attaches credentials and handles 401 → refresh/redirect centrally.

---

## 6. Design system & accessibility

- shadcn/ui gives you accessible Radix primitives (dialogs, toasts, tabs) you own and restyle. Define tokens (color, spacing, radius, typography) once in Tailwind config.
- Money formatting + locale via a single `formatMoney` util (mirrors backend `Decimal`; never do math client-side).
- Accessibility: keyboard-navigable chat + approvals, ARIA live region for streaming responses, sufficient contrast, focus management in dialogs. (Approvals especially must be reachable without a mouse.)

---

## 7. Frontend build order (mirrors roadmap §6)

1. **P0:** Next.js app in the monorepo, Tailwind + shadcn set up, auth stub, OpenAPI type generation wired into the build.
2. **P1:** Chat page + `useChatStream` + basic `MessageBubble`. Talk to the single Spending agent. **First "wow": streamed, correct answer in the browser.**
3. **P2:** Approval Inbox + approve/reject flow against the HITL backend. First finding renderer (`CategoryBreakdown`).
4. **P3:** Goals (form, list, detail + progress chart), `ForecastChart` finding renderer.
5. **P4:** Insights feed + notifications hook (poll → push).
6. **P5:** Life-event Simulator screen + projection/risk renderers.
7. **P6:** React Native (Expo) app reusing `packages/shared-types` and the API client; polish, empty/error/loading states, a11y pass.

---

## 8. What the frontend deliberately does NOT do

- **No financial math.** It renders numbers the backend computed. (Same rule as the backend's §1, enforced on the client: charts plot provided series; they don't derive them.)
- **No business rules.** "Can you afford it" is a backend answer; the UI just shows yes/no + reasoning.
- **No direct provider/LLM calls.** Everything goes through the FastAPI BFF, so secrets and provider logic stay server-side.

This keeps the client thin, swappable, and honest — which is exactly what a backend-heavy, trust-sensitive finance product needs.
