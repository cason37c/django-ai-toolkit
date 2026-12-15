# django-ai-toolkit

[中文](README.md) · English

> Turn a Django project's existing features into tools an LLM can call **safely** —
> without rewriting your business code.

- Core: Django 4.2+ / Python 3.10+ / DRF. Admin is optional (without it you only get the business surface).
- Models: any OpenAI-compatible endpoint (DeepSeek / OpenAI / Qwen / vLLM / Ollama).
- Frontend: prebuilt Vue panel; auto-injected into admin, one template tag for your own pages.

## Live demo

Network compliance platform (compliance scanning, change approval, AI assistant): **<http://111.228.38.7:28397/>**

- Demo source: [demo-network](https://github.com/cason37c/demo-network)
- Same scenario with FastAPI + Vue: <http://111.228.38.7:28397/asgi/>
- Demo accounts are listed on the login page; the live demo may be taken offline at any time.

[Quickstart](docs/quickstart.en.md) · [Contributing and demo setup](CONTRIBUTING.md) · [Docs](#docs)

---

## Why

Hand-writing function calling is easy for three tools and painful for thirty. You end up
re-implementing, for every project:

| You would write | The toolkit gives you |
|---|---|
| Tool schemas + argument validation | Write a DRF serializer; schema and validation are derived |
| Per-tool permission checks | Declare `surface` / `check`; filtered twice (catalog + executor) |
| Confirmation flow for writes | `kind=ACTION` → pending action + card + resume after approval |
| PII masking before sending to the model | Per-field policy in the admin (allow / mask / block) |
| Chat UI (streaming, tool cards) | Auto-injected in admin; `{% ai_panel %}` for business pages |
| Audit trail | Every call recorded: tool, args, latency, success |
| Multi-model switching | Configure endpoints in the admin, switch without redeploy |

---

## Two surfaces, enforced in code

| surface | Who | Tools come from | Auth |
|---|---|---|---|
| `admin` | staff users (`is_staff`) | auto-derived from `admin.site` + decorated methods | session → `/api/ai/bootstrap/` → JWT |
| `app` | regular logged-in users | functions registered with `surface=("app",)` | your own session → `/api/ai/bootstrap-app/` |

Business users **never** see `auth_*` tools — it is a code-level filter, not a prompt rule.

```bash
python manage.py ai_tools --surface admin
python manage.py ai_tools --surface app
```

---

## Install (not on PyPI yet)

```bash
pip install "git+https://github.com/cason37c/django-ai-toolkit.git@v0.2.3"
```

With JWT for business pages:

```bash
pip install "git+https://github.com/cason37c/django-ai-toolkit.git@v0.2.3#egg=django-ai-toolkit[api]"
```

Local development:

```bash
git clone https://github.com/cason37c/django-ai-toolkit.git
pip install -e "./django-ai-toolkit[dev]"
```

---

## Setup (three steps)

**1. settings.py**

```python
INSTALLED_APPS = [..., "ai_assistant"]
MIDDLEWARE = [
    "ai_assistant.core.middleware.TraceMiddleware",          # required (trace ids)
    "ai_assistant.contrib.admin.panel.AdminPanelMiddleware",  # optional (admin panel)
    ...,
]
AI_ASSISTANT = {
    "LLM_BASE_URL": "https://api.deepseek.com/v1",
    "LLM_MODEL": "deepseek-chat",
    "LLM_API_KEY": "sk-...",   # or configure in the admin
}
LOGIN_URL = "/login/"
```

**2. urls.py**

```python
path("", include("ai_assistant.auth_urls")),          # login / logout (optional)
path("api/ai/", include("ai_assistant.core.urls")),   # chat, capabilities, confirm
```

**3. migrate + grant access**

```bash
python manage.py migrate
python manage.py setup_ai_assistant --grant alice
```

---

## Add a capability

```python
# orders/ai_tools.py — auto-discovered
from rest_framework import serializers
from ai_assistant.core.decorators import ToolKind, ai_tool


class OrderQuerySerializer(serializers.Serializer):
    order_id = serializers.IntegerField(label="Order ID")


@ai_tool(surface=("app",), title="Get order", view="auto",
         serializer=OrderQuerySerializer)
def order_get(user, order_id: int):
    order = Order.objects.get(pk=order_id)
    return {"ok": True, "data": {"id": order.id, "status": order.status}}


@ai_tool(surface=("app",), kind=ToolKind.ACTION, title="Refund order")
def order_refund(user, order_id: int):
    ...
```

- Serializer defines the schema **and** validates model arguments.
- `kind=ACTION` → the call pauses, the user confirms in the UI, then it executes.
- `view="auto"` → list/dict results render as a table/detail card automatically.

Three ways to expose tools:

| Way | Where | You get |
|---|---|---|
| Register a `ModelAdmin` | `admin.py` | 5 CRUD tools, zero code |
| `@ai_tool` on a `ModelAdmin` method | `admin.py` | admin-only capability |
| `@ai_tool(surface=("app",))` on a function | any `ai_tools.py` | business capability, auto-discovered |

---

## Safety

**Write operations require confirmation.** The model proposes, a human confirms, the server executes.

**Data compliance is per field.** The admin lets you mark each field as allow / mask / block:

```
model sees:  {"password": "***", "dsn": "[blocked]", "account": "order_app"}
```

**Two data channels.** Compliance protects egress, not people:

| Field | Goes to | Masked |
|---|---|---|
| `data` | model context + audit | yes |
| `ui` | rendered card only | no — but it never reaches the model |

So a user can read the real value from a card while the model only ever saw `***`.

---

## Business page in one line

```django
{% load ai_panel %}
...
{% ai_panel surface="app" title="Order assistant" summary="Looking at the order list" %}
```

It renders the mount point, styles, config, and exchanges the session for a JWT via
`/api/ai/bootstrap-app/`.

---

## Commands

```bash
python manage.py ai_tools --surface app        # what is exposed
python manage.py setup_ai_assistant --grant alice
python manage.py scope_report                  # off-topic decisions log
python manage.py eval_ai                       # 13-question benchmark
```

---

## Docs

| Doc | 中文 | English | Content |
|---|---|---|---|
| Quickstart | [quickstart.md](docs/quickstart.md) | [quickstart.en.md](docs/quickstart.en.md) | install, configure, first tool |
| Architecture | [architecture.md](docs/architecture.md) | [architecture.en.md](docs/architecture.en.md) | decisions, layers, trade-offs |
| Capability model | [ai-capability-model.md](docs/ai-capability-model.md) | [ai-capability-model.en.md](docs/ai-capability-model.en.md) | how to add capabilities |
| Admin pages | [admin-pages.md](docs/admin-pages.md) | [admin-pages.en.md](docs/admin-pages.en.md) | what each page does |
| Changelog | [CHANGELOG.md](CHANGELOG.md) | — | release notes |

Chinese README: [README.md](README.md).

---

## Status

- Version 0.2.0, 163 tests, CI on Python 3.10 / 3.12.
- Not on PyPI yet — install from GitHub.
- UI text is Chinese-only for now.
- OpenAI-compatible providers only.

## License

MIT
