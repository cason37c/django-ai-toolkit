# 快速开始

中文 · [English](quickstart.en.md)

给"想在自己项目里用这个框架"的开发者。示例项目怎么跑见
[README](../README.md)，设计思路见 [architecture.md](architecture.md)。

---

## 1. 安装

> 还没发布到 PyPI，目前从 GitHub 安装。

```bash
pip install "git+https://github.com/cason37c/django-ai-toolkit.git@v0.2.1"
```

DRF 会随主包一起装上。业务端用 JWT 登录（`{% ai_panel %}` 默认需要）再加：

```bash
pip install "git+https://github.com/cason37c/django-ai-toolkit.git@v0.2.1#egg=django-ai-toolkit[api]"
```

需要后台主题（django-unfold）：

```bash
pip install "git+https://github.com/cason37c/django-ai-toolkit.git@v0.2.1#egg=django-ai-toolkit[theme]"
```

本地开发（改框架代码即时生效）：

```bash
git clone https://github.com/cason37c/django-ai-toolkit.git
pip install -e "./django-ai-toolkit[dev]"
```

> PyPI 发布后，以上都可简化为 `pip install django-ai-toolkit`。

---

## 2. 配置

`settings.py`：

```python
INSTALLED_APPS = [
    # ...
    "django.contrib.admin",
    "django.contrib.auth",
    "ai_assistant",
]

MIDDLEWARE = [
    # 放在最前面，trace id 才会覆盖所有请求
    "ai_assistant.core.middleware.TraceMiddleware",
    # ...
]
```

`urls.py`：

```python
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/ai/", include("ai_assistant.core.urls")),
]
```

迁移：

```bash
python manage.py migrate
```

---

## 3. 配置模型

两种方式，任选：

**环境变量**（简单）：

```bash
export AI_ASSISTANT_LLM_BASE_URL=https://api.deepseek.com/v1
export AI_ASSISTANT_LLM_MODEL=deepseek-chat
export AI_ASSISTANT_LLM_API_KEY=sk-xxx
```

**后台**（推荐，改完不用重启）：

登录 `/admin/` → **AI 助手 → 模型配置** → 新增 → 勾选「当前使用」→ 点「测试连接」。

---

## 4. 加第一个能力

业务代码只写这一处：

```python
# myapp/ai_tools.py
from rest_framework import serializers

from ai_assistant.core.decorators import ai_tool


class OrderQuerySerializer(serializers.Serializer):
    order_id = serializers.IntegerField(label="订单号", help_text="订单主键")


@ai_tool(
    surface=("app",),          # 业务用户可用；后台面需要 is_staff
    title="查询订单",
    description="按订单号返回订单状态和金额。",
    serializer=OrderQuerySerializer,
)
def order_get(user, order_id: int):
    """参数由序列化器校验，schema 也由它生成。"""
    order = Order.objects.get(pk=order_id)   # 记得做权限过滤
    return {"ok": True, "data": {"id": order.id, "status": order.status}}


class OrderCreateSerializer(serializers.Serializer):
    sku = serializers.CharField(label="商品编码")
    qty = serializers.IntegerField(label="数量", min_value=1)


@ai_tool(
    surface=("app",),
    title="创建订单",
    description="按商品编码和数量创建订单。属于写操作。",
    serializer=OrderCreateSerializer,
)
def order_create(user, sku: str, qty: int):
    return {"ok": True, "data": {"created": True}}
```

框架会自动：

- 从 `myapp/ai_tools.py` 自动发现并注册（约定优于配置）
- 用序列化器生成 JSON Schema 给模型
- 用序列化器校验模型传来的参数
- 把写操作挂起成确认卡片，等人点确认

**不需要**改注册表、改提示词、改前端。

---

## 接进业务页面（三步）

### 1. 路由

```python
path("", include("ai_assistant.auth_urls")),          # 登录 / 退出（可选）
path("api/ai/", include("ai_assistant.core.urls")),   # 对话、能力、确认
```

### 2. 设置

```python
LOGIN_URL = "/login/"
```

### 3. 页面里加一行

```django
{% load ai_panel %}
...
{% ai_panel surface="app" title="订单助手" summary="正在看订单列表" %}
```

这一行会渲染挂载点、样式、配置脚本，业务端默认用 `/api/ai/bootstrap-app/`
把登录态换成 JWT（只要求登录 + `use_assistant`，不要求 staff）。

不需要自己写 login.html、bootstrap 视图、`__AI_ASSISTANT_CONFIG__`。

### 可选参数

| 参数 | 说明 |
|---|---|
| `surface` | `"app"`（业务）或 `"admin"`（后台） |
| `title` | 面板标题 |
| `summary` | 会随消息发给模型，帮助它理解当前页面 |
| `bootstrap_url` | 自定义换 token 的地址 |
| `extra` | 附加到 pageContext 的 dict |
| `suggestions` | 面板空状态下的建议问题（字符串列表或 `{label, question}`） |
| `empty_title` | 空状态标题，说明这个页面能问什么 |

---

## 5. 让业务用户能用

```bash
python manage.py setup_ai_assistant            # 建「AI 使用者」组
python manage.py setup_ai_assistant --grant alice,bob   # 顺便授权
```

也可以手动给用户勾权限：后台 → 用户 → 「AI 助手」区块。


```bash
# 给某个用户（或用户组）开权限
python manage.py shell -c "
from django.contrib.auth.models import User, Permission
u = User.objects.get(username='zhangsan')
u.user_permissions.add(Permission.objects.get(codename='use_assistant'))
"
```

---

## 6. 挂到页面上

后台面板：装完就有，登录 `/admin/` 后右下角。

业务端：在页面里引入面板资源（见 `frontend/` 示例），请求时带：

```
X-AI-Surface: app
Authorization: Bearer <jwt>
```

---

## 常见问题

**问：为什么模型看不到我的工具？**

按顺序查：

1. `python manage.py ai_tools --surface app` 有没有它
2. 用户有没有 `use_assistant` 权限
3. `X-AI-Surface` 是否是 `app`（业务）或用户是否 `is_staff`（后台）
4. 启动时有没有 `ai_assistant.W001` 警告（`@ai_tool` 漏写 `surface`）

**问：怎么控制哪些数据不能发给模型？**

后台 → 数据合规策略 → 选数据对象 → 逐字段选「允许 / 脱敏 / 禁止」。

**问：写操作会不会直接执行？**

不会。写操作一律先挂起成待确认卡片，人点确认后才执行，超时自动失效。

**问：工具太多了会不会撑爆上下文？**

默认全量发送。工具上百时可在「AI 助手开关」里开启工具发现，
模型先看名字、需要时再加载定义（开启后步数会自动提到 10）。

**问：`python manage.py ai_tools` 报"库里没有超级管理员"？**

先建一个：

```bash
python manage.py createsuperuser
```

这个命令要靠一个超管账号来推导"当前有哪些工具"。

**问：`migrate` 之后 `ai_tools` 能看到工具，但调用报 `no such table`？**

你的业务 app 还没生成迁移：

```bash
python manage.py makemigrations <your_app>
python manage.py migrate
```
