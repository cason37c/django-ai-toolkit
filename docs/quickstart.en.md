# Quickstart

[中文](quickstart.md) · English

For developers who want to use the framework in their own project.
Design rationale: [architecture.md](architecture.md) (Chinese).

---

## 1. Install

> Not on PyPI yet — install from GitHub.

```bash
pip install "git+https://github.com/cason37c/django-ai-toolkit.git@v0.2.1"
```

Business pages need JWT (the `{% ai_panel %}` tag relies on it):

```bash
pip install "git+https://github.com/cason37c/django-ai-toolkit.git@v0.2.1#egg=django-ai-toolkit[api]"
```

Admin theme (django-unfold):

```bash
pip install "git+https://github.com/cason37c/django-ai-toolkit.git@v0.2.1#egg=django-ai-toolkit[theme]"
```

Local development (editable):

```bash
git clone https://github.com/cason37c/django-ai-toolkit.git
pip install -e "./django-ai-toolkit[dev]"
```

---

## 2. Configure

`settings.py`:

```python
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "rest_framework",
    "ai_assistant",
]

MIDDLEWARE = [
    # must be first so every request gets a trace id
    "ai_assistant.core.middleware.TraceMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

LOGIN_URL = "/login/"
```

`urls.py`:

```python
urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("ai_assistant.auth_urls")),          # login / logout
    path("api/ai/", include("ai_assistant.core.urls")),   # chat / capabilities / confirm
]
```

Migrate:

```bash
python manage.py migrate
python manage.py setup_ai_assistant
```

---

## 3. Configure the model

Option A — environment variables:

```bash
export AI_ASSISTANT_LLM_BASE_URL=https://api.deepseek.com/v1
export AI_ASSISTANT_LLM_MODEL=deepseek-chat
export AI_ASSISTANT_LLM_API_KEY=sk-xxx
```

Option B — admin (recommended, no restart needed):

Log in to `/admin/` → **AI Assistant → Model configs** → add one → tick “active” → click “Test connection”.

---

## 4. Add your first capability

One file, auto-discovered:

```python
# myapp/ai_tools.py
from rest_framework import serializers

from ai_assistant.core.decorators import ai_tool


class OrderQuerySerializer(serializers.Serializer):
    order_id = serializers.IntegerField(label="Order ID", help_text="Primary key")


@ai_tool(
    surface=("app",),          # business surface; admin surface requires is_staff
    title="Get order",
    description="Return status and amount for an order.",
    serializer=OrderQuerySerializer,
)
def order_get(user, order_id: int):
    order = Order.objects.get(pk=order_id)   # remember to filter by user
    return {"ok": True, "data": {"id": order.id, "status": order.status}}


class OrderCreateSerializer(serializers.Serializer):
    sku = serializers.CharField(label="SKU")
    qty = serializers.IntegerField(label="Quantity", min_value=1)


@ai_tool(
    surface=("app",),
    title="Create order",
    description="Create an order. This is a write operation.",
    serializer=OrderCreateSerializer,
)
def order_create(user, sku: str, qty: int):
    return {"ok": True, "data": {"created": True}}
```

The framework will:

- discover and register `myapp/ai_tools.py` automatically
- generate the JSON schema from the serializer
- validate model-supplied arguments with the serializer
- pause write operations into a confirmation card

No registry edits, no prompt engineering, no frontend work.

---

## 5. Grant access

```bash
python manage.py setup_ai_assistant                     # creates the "AI users" group
python manage.py setup_ai_assistant --grant alice,bob   # and grants them
```

Or tick it manually: admin → user → “AI assistant” section.

---

## 6. Put it on a page

Admin panel: available automatically at `/admin/` (bottom-right).

Business page — one tag:

```django
{% load ai_panel %}
...
{% ai_panel surface="app" title="Order assistant" summary="Looking at the order list" %}
```

That renders the mount point, styles, config, and uses `/api/ai/bootstrap-app/`
to exchange the session for a JWT (requires login + `use_assistant`, not staff).

### Options

| Option | Meaning |
|---|---|
| `surface` | `"app"` or `"admin"` |
| `title` | panel title |
| `summary` | sent with every message; helps the model understand the page |
| `bootstrap_url` | custom token endpoint |
| `extra` | extra keys for `pageContext` |
| `suggestions` | questions shown in the empty state (strings or `{label, question}`) |
| `empty_title` | empty-state title describing what you can ask here |

---

## FAQ

**The model cannot see my tool.**

Check in order:

1. `python manage.py ai_tools --surface app` — is it listed?
2. Does the user have `use_assistant`?
3. Is `X-AI-Surface` correct (`app`), or is the user `is_staff` (admin surface)?
4. Any `ai_assistant.W001` warning at startup (missing `surface=` on `@ai_tool`)?

**How do I keep data away from the model?**

Admin → Data compliance → pick an object → per field: allow / mask / block.

**Will write operations run automatically?**

No. Writes pause as pending actions; a human confirms, then the server executes.
Expired actions are discarded.

**Too many tools for the context window?**

Default is all tools. For hundreds, enable tool discovery in
**AI Assistant → Switch** (the model sees `list_tools` / `find_tools` / `describe_tool`
and loads definitions on demand; raise max steps accordingly).

**`ai_tools` says there is no superuser.**

`python manage.py createsuperuser` first — the command derives the catalog from a superuser.

**`no such table` after migrate.**

Generate migrations for your own app:

```bash
python manage.py makemigrations <your_app>
python manage.py migrate
```
