# Architecture

[中文](architecture.md) · English

This document explains **why** things are designed this way. For how to write
capabilities, see [ai-capability-model.en.md](ai-capability-model.en.md);
for what each admin page does, see [admin-pages.md](admin-pages.md) (Chinese).

---

## 1. The problem

Django Admin is a back office for administrators. What actually eats people's time
inside a company is repetitive data lookup and data entry.

The goal is not "add a chat box to the admin". It is:

> **Turn a business system's operations into capabilities an LLM can call, while
> guaranteeing the LLM cannot run wild.**

Three things must hold at the same time:

1. the model knows which capabilities exist and what their parameters are;
2. the model can only do what the current account is allowed to do;
3. every write the model proposes requires a human to approve it.

---

## 2. Six core decisions

### 2.1 Capabilities are derived from existing code

If every feature needs a hand-written tool definition, business code and tool
definitions become two sources of truth, and they drift.

```
register a ModelAdmin            → 5 CRUD tools, zero code
ModelAdmin method + @ai_tool     → admin-only capability
function + @ai_tool(surface=("app",)) + serializer → business capability
```

Developers write business code; **AI capability is a by-product.**

### 2.2 Surfaces are decided by identity, not by where code lives

```
can log into /admin/ (is_staff)  → admin surface
any authenticated user           → app surface
```

Filtered twice: in the catalog (`build_tools` returns nothing) and at the HTTP
layer (`X-AI-Surface` is verified). Business users never get the "change a user's
password" tool. That is a code-level boundary, not a prompt instruction.

### 2.3 Writes are always suspended until a human confirms

```
model decides to call a write tool
  → a PendingAction is created and the call pauses (nothing executes)
  → the UI shows a confirmation card with every argument
  → the human confirms → the server re-checks permission → it executes
  → past its TTL (10 minutes by default) it simply expires
```

The model proposes, the human decides, the system executes.

### 2.4 Compliance is enforced at the moment of egress

```
tool executes → full payload ─┬─→ UI card / audit   (authorized users, complete)
                              └─→ compliance rules → llm_payload (masked / blocked)
```

Only `llm_payload` reaches the model context. Compliance means "this cannot go to
a third party", not "a human may not see it".

A tool may also return a `ui` field: it is rendered as a card and **never enters
the model context**, which is how "the user sees the real value while the model
only ever saw `***`" is implemented.

### 2.5 Scale control is the framework's job

More tools mean higher token cost and worse selection. The framework provides:

- **tool discovery**: the model calls `find_tools` / `describe_tool` and loads
  definitions on demand;
- **topic boundary**: off-topic questions are rejected locally, without a model call.

Users should not have to manage scale by hand — adding features by the book is enough.

### 2.6 Default to conservative, tighten with data

`SCOPE_GUARD` has three levels: `off` / `prompt` (default, log only) / `strict` (block).

It ships with observation data (`logs/scope.jsonl`), a report command
(`scope_report`) and a negative-sample corpus (`evals/scope.json`). We do not block
hard until the data shows no false positives.

---

## 3. Layers

```
┌──────────────────────────────────────────────────────────┐
│ Entry                                                    │
│   admin panel (/admin/, bottom-right)   business SPA     │
│   same component, distinguished by X-AI-Surface          │
└───────────────────────────┬──────────────────────────────┘
                            │ SSE stream
┌───────────────────────────▼──────────────────────────────┐
│ Conversation   core/agent.py                             │
│   start_turn → intent → tool discovery → model ⇄ tools   │
│   writes → PendingAction → resume_after_action           │
└───────────────────────────┬──────────────────────────────┘
┌───────────────────────────▼──────────────────────────────┐
│ Capability                                               │
│   providers.build_tools(request, surface)                │
│     ├─ surface filter (is_staff)                         │
│     ├─ permission filter (has_*_permission / check)      │
│     └─ tool discovery (list / find / describe)           │
│   registry.ToolSpec  ← the single capability definition   │
└───────────────────────────┬──────────────────────────────┘
┌───────────────────────────▼──────────────────────────────┐
│ Execution   core/executor.py                             │
│   validate args → re-check permission → run handler      │
│   → compliance filter → audit                            │
└───────────────────────────┬──────────────────────────────┘
┌───────────────────────────▼──────────────────────────────┐
│ Business layer   services.py (single source of truth)    │
└───────────────────────────┬──────────────────────────────┘
┌───────────────────────────▼──────────────────────────────┐
│ Storage   conversations / messages / pending / audits /  │
│           model configs / compliance policies            │
└──────────────────────────────────────────────────────────┘
```

---

## 4. One request, end to end

Example: "allocate an IP from 10.20.1.0/24 to printer-01".

```
1. frontend POST /api/ai/chat/  {message, page_context}
2. AIViewMixin.initial
     ├─ verify surface (admin requires is_staff)
     ├─ verify the global switch (AssistantState)
     └─ verify the use_assistant permission
3. start_turn
     ├─ persist the user message
     ├─ topic boundary check (log; reject in strict mode)
     ├─ capability question? → deterministic answer, no model call
     └─ otherwise _run_loop
4. _run_loop
     ├─ build_tools (surface + permission + discovery)
     ├─ build the system prompt (user, page context, tools, rules)
     └─ loop (6 steps max)
          model → asset_ip_allocate
          → executor.execute
               ├─ validate arguments
               ├─ re-check permission
               ├─ write → create PendingAction and pause
               └─ emit events
5. frontend renders the confirmation card
6. user confirms → POST /api/ai/actions/<id>/confirm/
     → resume_after_action
          ├─ re-check permission
          ├─ execute the handler
          ├─ compliance filter → ToolAudit
          └─ continue the loop, model writes the final answer
```

---

## 5. Three independent gates

| Gate | Where | What it stops |
|---|---|---|
| Permission | `providers` + `executor` | tools you may not use never even appear |
| Confirmation | `agent` + `PendingAction` | a write needs a human click |
| Compliance | `compliance` | sensitive fields never leave |

Any single gate can stop a call on its own.

---

## 6. Extending capabilities

```
developer writes code
  ├─ new model → register ModelAdmin → 5 CRUD tools
  ├─ admin-only action → ModelAdmin method + @ai_tool
  └─ business feature → function + @ai_tool(surface=("app",))
                          └─ DRF serializer → generated schema + validation
```

A startup check catches mistakes: an `@ai_tool` that never registers (for example,
a missing `surface=`) raises `ai_assistant.W001` in `manage.py check` instead of
failing silently.

---

## 7. Compliance model

```
DataPolicy (object)          FieldPolicy (per field)
  target: assets.ipaddress     policy → DataPolicy
  mode: allow/mask/deny        field: hostname
  is_active                    mode: allow/mask/deny
```

Priority: object-level `deny` > field rules > object-level `mask`.
Field rules follow the parent policy's active flag — deactivate the policy and
its field rules stop applying.

---

## 8. Observability

| Dimension | Carrier |
|---|---|
| Trace | `[trace_id]` in every log line, `X-Trace-Id` response header |
| Origin | `source=http` (human) / `source=ai-tool` (model) |
| Conversation | `Conversation` + `Message` (what the model actually saw) |
| Execution | `ToolAudit`: tool, arguments, latency, success |
| Pending work | `PendingAction`: pending / executed / rejected / expired |
| Boundary | `logs/scope.jsonl` + `scope_report` |

---

## 9. Frontend

```
frontend/src/         panel (shared by admin and SPA)
  App.vue             floating panel, draggable, remembers position
  useChat.js          SSE consumption, message state, tool chain
  markdown.js         minimal renderer (escape first, then tags)
  ui/registry.js      generative UI allow-list

frontend/spa/         business SPA (IP/subnet management, bulk import)
```

Built with Rollup; `collectstatic` runs after the build.

---

## 10. Trade-offs we accepted

| Trade-off | Why |
|---|---|
| Business data is not shown in the admin | admin manages access; business lives in the SPA |
| Tool discovery is off by default | it costs 2–3 extra calls per turn; worth it only at 100+ tools |
| Topic boundary defaults to `prompt` | not enough negative samples to block hard yet |
| Message history stores text only | card events are not persisted; restoring a conversation shows text |
| No conversation sidebar | rarely revisited in enterprise use; risk outweighs benefit |
| No scheduled tasks | only HTTP and AI trigger paths today |

---

## 11. Related docs

| Doc | Content |
|---|---|
| [ai-capability-model.en.md](ai-capability-model.en.md) | how to add a capability |
| [admin-pages.md](admin-pages.md) | what each admin page does (Chinese) |
| [../README.en.md](../README.en.md) | overview, install, commands |

---

## Appendix: tool discovery, measured

When the tool count grows there are two approaches. This project chose
**model-driven discovery** over **silent framework filtering**:

| Meta tool | Purpose |
|---|---|
| `list_tools` | list every tool name and title (no parameters) |
| `find_tools` | keyword search, returns the closest matches |
| `describe_tool` | return the full definition and activate the tool for the next step |

Config: `AI_ASSISTANT["TOOL_DISCOVERY"] = {"ENABLED": bool, "CORE": [...]}`.

**Measured on the business surface, 13 functional questions:**

| Setup | Pass rate | Avg latency | Avg tool calls |
|---|---|---|---|
| All tools (default) | 13/13 | 3.4s | 1.9 |
| Discovery + MAX_STEPS=6 | 10/13 | 4.7s | 5.2 |
| Discovery + MAX_STEPS=10 | 12/13 | 4.8s | 5.1 |

Discovery works, but it costs **2–3 extra tool calls per turn** — not worth it at
a few dozen tools. It is off by default; enable it when a project has hundreds of
tools, and raise `MAX_STEPS` to 10 or more, otherwise runs end early.

---

## Appendix: where configuration lives

Two kinds, different rules.

**Runtime (change in the admin, effective immediately)**

| Setting | Where |
|---|---|
| Endpoint, model name, key, temperature, timeout | Model configs |
| Compliance policies (object + field) | Data compliance |
| Global switch and note | AI assistant switch |
| Tool discovery, max steps | AI assistant switch |

**Deploy-time (code or environment only)**

| Setting | Why it cannot live in the admin |
|---|---|
| `EXCLUDE_APPS` / `INCLUDE_ONLY_MODELS` | defines which models are exposed — architectural boundary |
| `ALLOW_WRITE_TOOLS` | a safety policy; must not be one click away |
| `CONFIRM_POLICY` | decides whether writes need confirmation — a safety floor |
| `HISTORY_MESSAGES` | affects context size and cost — capacity planning |
| `PENDING_ACTION_TTL` | a business agreement; changes should go through a release |
| `PANEL_*` | frontend assets shipped with the build |

Rule of thumb: **would getting it wrong cause a security incident or break the
structure?** Yes → code only. No, it is just tuning → admin.

Priority: database value > `settings.AI_ASSISTANT` > code default.

---

## Appendix: testing conventions

Tool visibility is affected by three filters (surface / permission / discovery).
Tests **must not rely on defaults**; declare the premise explicitly with the helpers
in `ai_assistant/testing.py`:

```python
from ai_assistant.testing import assistant_state, tool_names

with assistant_state(discovery=True):
    self.assertIn("list_tools", tool_names(user, "app"))
# restored on exit, no leakage into other tests
```

| Helper | Purpose |
|---|---|
| `assistant_state(enabled, discovery, max_steps)` | change runtime state temporarily |
| `tool_names(user, surface)` | set of visible tool names |
| `tool_specs(user, surface)` | name → ToolSpec |
| `capability_names(user, surface)` | what the user sees in "what can you do" |

Why: database values beat `settings`, so `override_settings` does not affect
runtime parameters — you must change `AssistantState`.
