# Admin pages

[中文](admin-pages.md) · English

The admin does three things: **manage users, configure the AI, read the audit trail**.
Business data (assets, subnets, IPs) does not live here — it lives in the business
SPA.

---

## 1. Dashboard

**For**: everyone.
**Solves**: see system state at a glance and know where to click next.

- four metrics on top: users, today's conversations, pending actions, today's tool calls
- four "how to use" cards: configure a model → set compliance → read audits → confirm pending

---

## 2. Users

`/admin/auth/user/`

**For**: administrators.
**Solves**: create accounts, group them, toggle permissions.

| I want to | How |
|---|---|
| create an account | "Add user" at the top right |
| see who can use the assistant | the "AI assistant" icon column |
| filter out disabled users | right-hand filter "AI assistant access → disabled" |
| turn the assistant on/off for one user | open the user → "AI assistant" section at the bottom |
| grant data permissions | open the user → tick the relevant "User permissions" |

> New accounts **get assistant access by default**; untick to disable.
> A superuser's access cannot be disabled (Django semantics: superusers have everything).

---

## 3. Groups

`/admin/auth/group/`

**For**: administrators.
**Solves**: bulk authorization — tick permissions once, then add users to the group.

The example project ships two groups:

| Group | Permissions |
|---|---|
| Network admin | asset CRUD + allocate IPs + assistant |
| Network read-only | read assets + assistant |

---

## 4. Model configs

`/admin/ai_assistant/llmconfig/`

**For**: administrators / ops.
**Solves**: switch model or endpoint without touching code or `.env`.

| I want to | How |
|---|---|
| add a model | "Add model config" — endpoint, model name, key |
| switch the active one | tick "active" on the row |
| verify connectivity | select → action "Test connection" (sends a 1-token request) |

> The API key shows only its last four characters. Leave it empty to reuse the
> environment variable.

---

## 5. Data compliance

`/admin/ai_assistant/datapolicy/`

**For**: security / compliance owners.
**Solves**: decide what may be sent to the model.

| I want to | How |
|---|---|
| restrict a table | new policy → pick the data object → set each field |
| mask a few fields | choose "mask"; values become `***` |
| hide a field entirely | choose "block"; the value becomes `[blocked]` |

**Three modes**:

- allow: sent as-is
- mask: value becomes `***`
- block: value becomes `[blocked]` (the key stays; the model knows the field exists)

> To pause a policy, untick "active" instead of deleting it — deleting removes the
> field rules too, irreversibly.

---

## 6. Assistant switch

`/admin/ai_assistant/assistantstate/`

**For**: administrators.
**Solves**: disable the whole assistant in one click (maintenance, cost, incidents).

Once off, every AI endpoint returns 403 with the reason. **The assistant cannot
re-enable itself**; you have to come back here.

---

## 7. Conversations

`/admin/ai_assistant/conversation/`

**For**: administrators / troubleshooters.
**Solves**: see who asked what and which tools the model called.

Open one to view the full message list, including every tool result.

---

## 8. Pending actions

`/admin/ai_assistant/pendingaction/`

**For**: administrators.
**Solves**: inspect proposed writes that have not executed.

| Status | Meaning |
|---|---|
| pending (amber) | waiting for the user to confirm |
| executed (green) | confirmed and committed |
| rejected (grey) | cancelled by the user |
| expired (grey) | TTL passed |

> You **cannot** confirm on someone's behalf here — only the requester can, from the panel.

---

## 9. Tool audit

`/admin/ai_assistant/toolaudit/`

**For**: administrators / troubleshooters.
**Solves**: a ledger of every tool call.

Each record has: display title, tool name, user, latency, success, arguments JSON.

Use it to answer "what did the AI actually do" and "why did this one fail".

---

## 10. Business surface (not in the admin)

`http://127.0.0.1:8010/app/` in the example project.

Network asset management: zones, subnets, allocate/release/reserve IPs, change
history, bulk import — plus the assistant in the bottom-right corner (business surface).

**The admin shows no asset data at all** — an intentional boundary: the admin manages
access, business lives in the SPA.

---

## Quick reference

| I want to | Go to |
|---|---|
| add a person | Users → Add user |
| stop someone using the assistant | Users → edit → AI assistant → untick |
| try another model | Model configs → tick "active" |
| hide a field from the model | Data compliance → pick field → block |
| switch the assistant off temporarily | Assistant switch → untick enabled |
| see what the AI did yesterday | Tool audit |
| check whether the AI changed data | Pending actions + tool audit |
