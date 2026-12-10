# AI capability model

[中文](ai-capability-model.md) · English

This is the single standard for "how to add an AI capability". Every capability ends
up as a tool, and the **surface** decides who can use it.

---

## 1. Three paths

| What you want | How to write it | Surface | Where parameters come from |
|---|---|---|---|
| Let the AI CRUD an admin model | register a ModelAdmin | admin | automatic (ModelAdmin form) |
| A non-CRUD admin action | ModelAdmin method + `@ai_tool` | admin | automatic (signature) / manual |
| A business feature for the AI | function + `@ai_tool(surface=("app",))` | app | serializer / signature |

There is **no second decorator** and no "business-only" name. `@ai_tool` means one
thing: **expose this method/function to the AI.**

---

## 2. Surface is decided by identity

| Surface | Who | How it is decided |
|---|---|---|
| `admin` | anyone who can log into `/admin/` | `is_staff` |
| `app` | any authenticated user | authenticated |

Both gates must pass:

1. **Catalog**: inside `build_tools(request, surface)`, non-staff get no admin tools.
2. **HTTP**: `X-AI-Surface: admin` requires `is_staff`.

Filtering only one layer breaks: without the catalog filter the capability list
leaks tool names; without the HTTP filter you get privilege escalation.

---

## 3. `@ai_tool` parameters

| Parameter | Meaning | Default |
|---|---|---|
| `surface` | `("app",)` or `("admin",)` | `("admin",)` |
| `kind` | `QUERY` read-only / `ACTION` has side effects | `QUERY` |
| `title` | display title in the capability list | first docstring line |
| `description` | what the model reads — say **when** to use it | same |
| `name` | globally unique tool name | function name |
| `module` | grouping, e.g. "Assets" | `业务功能` |
| `serializer` | DRF serializer — the only source of the argument schema | none (falls back to the signature) |
| `risk` | `LOW` / `MEDIUM` / `HIGH` | `LOW` |
| `check` | permission predicate `callable(request) -> bool` | none |
| `data_target` | data object, e.g. `assets.ipaddress`, used by compliance policies | empty |
| `view` | card renderer, e.g. `entity.table` or `auto` | empty |
| `labels` | Chinese column names for auto cards | none |

---

## 4. Define parameters with a serializer, never by hand

The project standard is "Django + DRF", so there must be exactly one definition:

```python
class IpQuerySerializer(serializers.Serializer):
    zone_id = serializers.IntegerField(
        required=False, label="Network zone", help_text="Leave empty for all zones"
    )
    status = serializers.ChoiceField(
        choices=["allocated", "reserved"], required=False, label="Status",
    )


@ai_tool(surface=("app",), title="Query IP inventory", serializer=IpQuerySerializer)
def asset_ip_query(user, zone_id=None, status=""):
    """Count IPs by zone or status."""
    ...
```

The decorator turns it into JSON Schema:

```json
{"type": "object",
 "properties": {
   "zone_id": {"type": "integer", "title": "Network zone", "description": "Leave empty for all zones"},
   "status":  {"type": "string", "title": "Status", "enum": ["allocated", "reserved"]}
 }}
```

and **validates arguments with the same serializer**: a bad value returns
`参数校验失败 — status: must be one of ['allocated', 'reserved']` instead of reaching
business code.

Without a serializer it falls back to the function signature: type annotations set
the type, `param: description` docstring lines become field titles.

---

## 5. Shape of the function

```python
def my_tool(user, ...args...):
    """One sentence about what it does."""
    return {"ok": True, "data": ..., "message": "one line for humans"}
```

- first argument is always `user` (the current user)
- the rest come from the serializer / signature
- return `{"ok", "data", "message"}` consistently

**Do not** do these inside the function:

| Don't | Who does it instead |
|---|---|
| Check permissions | the `check=` parameter |
| Decide whether to confirm | `kind=ACTION` + `risk` |
| Mask or block fields | compliance policies (`DataPolicy` / `FieldPolicy`) |
| Build a JSON schema | `serializer=` |

---

## 6. Where to put it

```
myapp/ai_tools.py            ← business tools, imported and registered at startup
ai_assistant/*_tools.py      ← the framework's own admin tools
```

`autodiscover_modules("ai_tools")` in `apps.py` imports every app's `ai_tools.py` at
startup, so **adding a tool never requires touching a registry**.

---

## 7. Common mistakes

| Mistake | Consequence |
|---|---|
| Writing a business tool as `surface=("app", "admin")` | business tools show up in the admin; permissions and data scope mismatch |
| Filtering permission only at the HTTP layer | the capability list leaks tool names |
| Doing permission checks inside the handler | the model may act on stale permissions; use `check` |
| Hand-writing `parameters` instead of a serializer | two definitions, guaranteed to drift |

---

## 8. Related files

| File | Responsibility |
|---|---|
| `ai_assistant/core/decorators.py` | the `@ai_tool` decorator |
| `ai_assistant/core/toolbox.py` | `register_tool()` |
| `ai_assistant/core/drf_schema.py` | serializer → JSON Schema |
| `ai_assistant/core/providers.py` | filter the catalog by surface and permission |
| `ai_assistant/core/executor.py` | execute + re-check + compliance |
| `ai_assistant/contrib/admin/introspection.py` | ModelAdmin → automatic tools |

---

## Two handler signatures

The framework supports two signatures depending on how you register. **Mixing them
up fails silently** (the handler runs with defaults), so make sure they match.

### `@ai_tool` decorator: `(user, **args)`

```python
@ai_tool(surface=("app",), serializer=OrderQuerySerializer)
def order_get(user, order_id: int):
    """The framework unpacks user and the validated arguments."""
    return {"ok": True, "data": {...}}
```

- first argument is always `user`
- the remaining names match the serializer fields
- the return value must be `{"ok": bool, "data": ...}` or `{"ok": False, "error": {...}}`

### `register_tool` function: receives a `ToolContext`

```python
from ai_assistant.core.toolbox import register_tool

def handler(ctx):
    """ctx carries request / user / args."""
    value = ctx.args.get("value", "")
    return {"ok": True, "data": {"value": value}}

register_tool(
    name="demo_action",
    title="Demo action",
    kind=ToolKind.ACTION,
    surface=("app",),
    parameters={"type": "object", "properties": {...}},
    handler=handler,
)
```

- receives a single `ToolContext`
- read arguments from `ctx.args`; they were already validated against `parameters`
- use `ctx.user` for the current user and `ctx.request` for permission decisions

### Which one

| Situation | Use |
|---|---|
| Almost every business capability | `@ai_tool` + DRF serializer |
| You need a hand-written schema, or generate tools dynamically | `register_tool` |

The framework's own tools (`compliance_*`, `assistant_*`, the discovery triple) use
`register_tool` because their schemas are hand-written or decided at runtime.

---

## The `ui` card channel (visible in the UI, invisible to the model)

A tool may return a `ui` field. It is **only used to render the chat card**, and the
framework strips it from the model context.

```python
def credential_list(ctx):
    return {
        "ok": True,
        "data": [...],          # goes to the model, subject to compliance
        "ui": {                 # goes to the UI only, rendered as-is
            "type": "entity.table",
            "props": {
                "title": "Credentials (UI only)",
                "columns": [{"key": "password", "label": "Password"}],
                "rows": [{"id": 1, "cells": {"password": "the real password"}}],
            },
        },
    }
```

**Why it exists**: compliance says "sensitive data must not leave the network",
not "a human may not see it". Typical case: the user asks for a database password —
the model only sees `***` and says so, while the card shows the real value to the
authorized user.

Two channels, two jobs:

| Field | Destination | Compliance applied |
|---|---|---|
| `data` | model context + audit | yes |
| `ui` | frontend rendering only | no (but it never reaches the model) |

> Never duplicate `ui` content into `data`, or compliance will mask it —
> that is exactly what makes "card yes, model no" work.

---

## Automatic cards: `view="auto"`

Custom tools can render cards without hand-writing `ui`:

```python
@ai_tool(
    surface=("app",),
    title="Service list",
    view="auto",
    labels={"name": "Service", "replicas": "Replicas"},
    serializer=ServiceQuerySerializer,
)
def service_list(user, env: str = ""):
    return {"ok": True, "data": [{"name": "order-service", "replicas": 4}]}
```

Rules:

| `data` shape | Card |
|---|---|
| `list[dict]` | table (columns from the first row's keys) |
| `dict` | detail (key/value) |
| anything else | no card |

Column labels: `labels` first, then the serializer field `label`, then the raw key.

> **Note**: auto cards read `payload["data"]`, which goes through compliance.
> To make a field "visible in the UI, masked for the model", return a `ui` field
> instead (see the previous section).
