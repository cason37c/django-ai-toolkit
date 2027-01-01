# Django AI 助手（ai_assistant）

中文 · [English](README.en.md)

![CI](https://github.com/cason37c/django-ai-toolkit/actions/workflows/ci.yml/badge.svg)

把任意 Django 项目变成"AI 能查、能操作"的系统：工具从项目里**自动推导**，写操作走
人工确认，结果直接渲染成卡片而不是一段 Markdown。装到新项目只需要三步。

- 内核：Django 4.2+ / Python 3.10+ / DRF，不依赖 admin（不装 admin 就只有业务面）
- 模型：任意 OpenAI 兼容端点（DeepSeek / OpenAI / 通义 / vLLM / Ollama）
- 前端：Vue 3，产物已构建好，后台自动注入、业务 SPA 直接 import

## 在线演示

网络合规平台（设备合规扫描 + 变更审批 + AI 助手）：**<http://111.228.38.7:28397/>**

- 演示源码：[demo-network](https://github.com/cason37c/demo-network)
- 同场景 FastAPI + Vue 版：<http://111.228.38.7:28397/asgi/>
- 演示账号在登录页直接列出；演示环境可能随时下线

[快速开始](docs/quickstart.md) · [运行仓库示例](CONTRIBUTING.md#环境准备) · [文档](#文档)

## 接入一个新项目

```bash
pip install "git+https://github.com/cason37c/django-ai-toolkit.git@v0.2.3"
```

```python
# settings.py
INSTALLED_APPS += ["ai_assistant"]

MIDDLEWARE += [
    "ai_assistant.core.middleware.TraceMiddleware",           # 日志/链路，必需
    "ai_assistant.contrib.admin.panel.AdminPanelMiddleware",   # 后台面板，可选
]

AI_ASSISTANT = {
    "LLM_MODEL": "deepseek-flash",
    "LLM_BASE_URL": "https://api.deepseek.com",
    "LLM_API_KEY": "sk-...",        # 或用 .env
}

# urls.py
path("api/ai/", include("ai_assistant.core.urls")),
```

```bash
python manage.py migrate
python manage.py runserver
```

打开 `/admin/` 右下角就有助手。**没有 admin 的项目**也能用：去掉面板中间件，
业务端通过 `surface=app` 调 `/api/ai/chat/` 即可。

配置也可以走 `.env`（项目根目录），真实环境变量优先级更高。

## 两种使用面（surface）

| surface | 谁用 | 工具从哪来 | 鉴权 |
|---|---|---|---|
| `admin` | 后台管理员（`is_staff`） | `admin.site` 自动推导 + `register_tool(..., surface=("app","admin"))` + DRF 显式注册 | Admin session → `/bootstrap/` 换 JWT |
| `app` | 业务端普通用户 | `register_tool()` + `register_drf_view()` 显式注册，`surface` 含 `app` | 你自己的 JWT，不走 bootstrap |

请求头 `X-AI-Surface` 指定，缺省 `admin`。

工具可见性是**代码级过滤**，不靠提示词：

- 业务端**永远拿不到** `auth_*`（用户/权限）工具——这是硬隔离
- 后台端可以用**所有**工具：既管用户，也能查/改业务数据（超级管理员本来就该有全权）
- 具体某个工具给谁，由注册时的 `surface` 决定；写操作另有权限位和确认卡片把关

想看当前项目实际暴露了什么，别数文档，直接跑：

```bash
python manage.py ai_tools --surface admin   # 后台面
python manage.py ai_tools --surface app     # 业务面
```

数量会随工具增减变化，文档不写死。

## 工具从哪来

### 1. admin 自动推导（surface=admin）

任何注册进 admin 的模型，自动得到 `list / get / create / update / delete`，
外加 ModelAdmin 自带的批量 action。零代码。

```python
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("no", "status", "amount")     # → 表格卡片的列
    search_fields = ("no", "customer__name")      # → q 参数可搜的字段
    list_filter = ("status",)                     # → filters 可过滤的字段

    @ai_tool(kind=ToolKind.ACTION, title="取消订单",
             description="把订单置为已取消，仅限未发货订单。", risk=RiskLevel.HIGH)
    def cancel(self, request, ids): ...
```

### 2. 业务函数显式注册（surface=app）

不是 admin 能覆盖的功能（报表、导入、第三方同步）用 `register_tool`：

```python
# apps/order/ai_tools.py —— 启动时自动 discovered
from ai_assistant.core.decorators import ToolKind
from ai_assistant.core.toolbox import register_tool

register_tool(
    name="order_my_recent",
    title="我的最近订单",
    description="查询当前登录用户最近的订单，按时间倒序。",
    kind=ToolKind.QUERY,
    module="订单",
    surface=("app",),
    parameters={"type": "object",
                "properties": {"limit": {"type": "integer", "minimum": 1}},
                "additionalProperties": False},
    handler=lambda ctx: {"orders": list(
        ctx.user.orders.values("id", "status")[: ctx.args.get("limit", 5)]
    )},
)
```

> **铁律**：业务 handler 必须用 `ctx.user` 过滤数据。不要复用 admin 的 handler
> ——它的 `get_queryset()` 假设调用者是 staff。

### 3. DRF View / ViewSet（显式白名单）

DRF 项目可以用 `register_drf_view()` 把 `APIView`、`GenericAPIView`、
`ViewSet`、`GenericViewSet`、`ModelViewSet` 显式接入；不会扫描全站 URLconf。
标准 CRUD 自动生成，自定义动作和 APIView 方法用 `@ai_tool` 标注：

```python
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from ai_assistant.contrib.drf import register_drf_view
from ai_assistant.core.decorators import ai_tool, RiskLevel, ToolKind


@register_drf_view(surface=("app",), name_prefix="order")
class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated, IsOrderOwner]

    @ai_tool(
        kind=ToolKind.ACTION,
        title="取消订单",
        description="取消一条尚未发货的订单。",
        risk=RiskLevel.HIGH,
        confirm=True,
    )
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        order = self.get_object()
        order.status = "cancelled"
        order.save(update_fields=["status"])
        return Response({"id": order.pk, "status": order.status})
```

- `ModelViewSet` 自动得到 list / retrieve / create / update / partial_update / destroy；只生成 `http_method_names` 允许且方法确实存在的动作。
- `ViewSet` / `GenericViewSet` 只生成实际混入的标准动作和带 `@ai_tool` 的 `@action`。
- `APIView` / `GenericAPIView` 只暴露显式加了 `@ai_tool` 的 HTTP 方法。
- 参数 Schema 优先取 `@ai_tool(serializer=...)` 或 `parameters=...`，否则对方法签名推导；写操作走现有 `PendingAction` 确认，标准 update / partial_update / destroy 自动带 DRF 记录基线 guard。
- `permission_classes`、对象级权限、`get_queryset()`、Serializer 校验和 Response 都由适配器复用。方法签名里除 `request` 外的参数按 URL kwargs 传入；query / body 参数请在 `@ai_tool` 里用 `parameters` 或 `serializer` 声明。
- 给用户看的参数名不要用内部键：DRF 路径参数会按模型 / `data_target` 自动生成标题（例如 `pk` →「变更单编号」）；Serializer 字段请写中文 `label`，也可用 `@ai_tool(labels={"pk": "成员编号"})` 覆盖确认卡片和工具详情中的显示名。
- 写操作确认卡片会展示业务对象摘要：ViewSet 目标自动给出对象标题和 `str(obj)`；APIView 写操作或需要更多业务上下文时，用 `@ai_tool(preview_fields=("title", "device", "status", "commands"))` 明确展示标题、设备、状态、命令等字段。敏感字段自动跳过；预览只做展示，权限仍由 `permission_classes` / `check` 决定。

## 包结构

```
ai_assistant/
├── core/                 # 通用内核，零 admin 依赖
│   ├── agent.py          # Agent Loop：读即时执行 / 写挂起确认
│   ├── providers.py      # 工具来源注册表（admin / toolbox 各注册一个）
│   ├── toolbox.py        # register_tool 业务工具
│   ├── executor.py       # 校验 → 权限 → 执行 → 审计
│   ├── llm.py            # OpenAI 兼容流式客户端
│   ├── registry.py       # ToolSpec
│   ├── ui.py             # 工具结果 → 前端视图模型
│   ├── log.py            # 结构化日志 + trace
│   ├── schema.py         # 参数校验
│   ├── views.py / urls.py / middleware.py
├── contrib/admin/        # admin 适配层，可选
│   ├── introspection.py  # admin.site → 工具
│   ├── handlers.py       # 走 ModelAdmin 的 CRUD
│   ├── panel.py          # 把面板注入后台页面
│   └── policies.py       # 密码策略
├── contrib/drf/          # DRF 适配层，可选
│   ├── introspection.py  # View/ViewSet → ToolSpec
│   ├── handlers.py       # 拆分 path/query/body 并调用 View
│   ├── runtime.py        # 合成 DRF Request、检查权限、转换 Response
│   └── guards.py         # update/destroy 的记录基线
├── models.py             # 会话 / 消息 / 待确认操作 / 审计
└── static/ai_assistant/panel/   # 前端产物
```

## 生成式 UI

工具结果不是靠模型"描述"，而是后端转成视图模型、前端按类型渲染。
**渲染由工具结果驱动，不由模型输出驱动**——模型只负责调工具和说一句话。

| `ui.type` | 渲染 |
|---|---|
| `entity.table` | 表格卡（列名中文、粘性表头） |
| `entity.detail` | 键值详情卡（密码字段直接不渲染） |
| `entity.diff` | 变更对比（旧值划线 → 新值高亮） |
| `entity.created` / `deleted` | 结果条 + 后台跳转 |
| `entity.action` | 批量动作影响条数 |

前端注册表在 `frontend/src/ui/registry.js`，未知类型退化成可折叠 JSON，绝不渲染模型生成的 HTML。

## 回答文本的渲染

模型只会被要求输出**轻量 Markdown**（提示词里明确禁止标题、表格、代码块），
前端用一个 60 行的自制渲染器转成 HTML：

| 支持 | 不支持（有卡片，不需要） |
|---|---|
| `**粗体**`、`*斜体*`、`` `行内代码` `` | `#` 标题 |
| `- ` 无序列表、`1. ` 有序列表 | Markdown 表格 |
| `> ` 引用、`[文字](https://…)` 链接 | ``` 代码块 |

安全做法是**先整体转义 HTML 再套标签**，所以模型输出里即便带了 `<script>` 也只会显示成文本；
链接只放行 `http(s)`。

## 业务端 SPA 接入

```js
import { mountAiAssistant } from '@/vendor/ai-admin/app.js'

mountAiAssistant(document.getElementById('ai-root'), {
  surface: 'app',
  chatUrl: '/api/ai/chat/',
  confirmUrlTemplate: '/api/ai/actions/{id}/confirm/',
  rejectUrlTemplate: '/api/ai/actions/{id}/reject/',
  getToken: () => store.state.accessToken,
  pageContext: { page: 'order_detail', order_id: 1024 },
})
```

`getToken` 可以是函数（每次取最新 token），也可以直接传 `token` 字符串；
有它就不会请求 `/bootstrap/`。

## 业务前台（SPA）

前端在 `frontend/spa/`，构建产物由 `webapp` 这个 Django app 发出去：

```
/app/                SPA 外壳（登录后进入）
/api/token/          JWT 登录
/api/token/refresh/  续期
/api/assets/*        资产接口
```

页面能力：登录、IP 资产列表（区域/子网/关键字筛选）、分配弹窗、回收、
新建区域、新建子网、子网列表（使用率进度条）、右下角 AI 助手（`surface=app`）。

按钮按权限显示：`GET /api/assets/me/` 返回 `can_allocate / can_manage_zone /
can_manage_subnet`，只读用户看不到分配和新建入口。

### 角色与权限

```bash
python manage.py setup_roles --with-demo
```

会创建两个用户组：

| 用户组 | 权限 |
|---|---|
| 网络管理员 | 区域/子网/IP 的增删改查（含分配、回收、新建） |
| 网络只读 | 只能查看 |

`--with-demo` 还会建两个演示账号（密码 `Net@123456`）：

| 账号 | 效果 |
|---|---|
| `netadmin` | 能看到「分配 IP」「新建子网」「新建区域」 |
| `netviewer` | 只看列表，AI 助手也不会提供分配工具 |

权限同时作用于三个地方：SPA 按钮、REST 接口、AI 工具列表——都从 `services.can_allocate` 推导。

```bash
cd frontend && npm run build        # 同时产出面板和 SPA
npm run smoke                       # 面板冒烟
npm run smoke:spa                   # SPA 冒烟（jsdom）
```

## 部署（Docker）

```bash
cp .env.example .env        # 填 AI_LLM_API_KEY
docker compose up -d --build
```

- `web`：gunicorn 跑 Django，SQLite 落在 `./data/`（挂载卷）
- `nginx`：8080 端口，`/static/` 直接发文件，其余反代到 web
- nginx 里 **`proxy_buffering off`** 是必须的，否则 AI 的 SSE 流会被缓冲住

访问 `http://localhost:8080/app/`（业务端）和 `/admin/`（后台）。

> Dockerfile 用的是 gunicorn（sync worker）——演示够用，但 SSE 会占住 worker。
> 生产建议换 `uvicorn config.asgi:application` 或 gunicorn + gevent。

没有 Docker 时，本地验证生产配置：

```bash
DJANGO_DEBUG=0 python -m uvicorn config.asgi:application --port 8011
```

## 示例业务模块：资产管理

`assets/` 是一个完整的例子，演示"业务模块不进 admin"的形态：

```
assets/
├── models.py      NetworkZone / Subnet / IpAddress
├── services.py    ← 唯一事实来源：分配、回收、利用率、规划、定位
├── api.py         DRF 接口（/api/assets/），供 SPA 调用
├── ai_tools.py    工具声明：register_tool（手写 schema）与 @ai_tool（序列化器驱动）两种写法都有示例
└── tests.py       业务模块的测试
```

**三层分工**：

| 入口 | 谁用 | 做什么 |
|---|---|---|
| DRF `/api/assets/` | 业务 SPA | 列表、分配、回收 |
| AI 工具（`surface=app`） | 业务 SPA 里的助手 | 同样调 `services`，走确认流 |
| admin | 管理员 | **不含资产模块**，只管用户、会话、审计 |

关键点：业务逻辑全在 `services.py`，`api.py` 和 `ai_tools.py` 都只是它的入口；
`admin.site` 里没有资产模型，`/admin/assets/*` 返回 404，后台助手也拿不到资产工具。
数据域过滤集中在 `services.visible_subnets(user)`，以后加"只看本区域"改一处即可。

已实现的功能：区域/子网/IP 的增删改查、**IP 分配与回收**、**保留地址**（VIP/网关）、
**变更历史**（分配/回收/保留全程留痕）、**CSV 批量导入**、子网使用率、子网切分规划、
按权限分级（网络管理员 / 网络只读）。

## 数据合规：哪些数据允许上传给模型

`/admin/ai_assistant/datapolicy/`，**只有超级管理员能看和改**。

一条策略 = 一个数据对象 + 一种处理方式：

| 字段 | 说明 |
|---|---|
| 数据对象 | 模型标签（`assets.ipaddress`）或工具名（`asset_ip_list`），工具名优先 |
| 策略 | 允许上传 / 脱敏后上传 / 禁止上传 |
| 脱敏字段 | 仅"脱敏后上传"生效，如 `["hostname", "note"]` |

**边界划在"出网"这一步**：

```
数据库 ──工具执行──> 完整 payload ──┬──> 界面卡片、ToolAudit（授权用户可见，完整）
                                    └──> 合规策略 ──> 模型上下文（可能被脱敏/屏蔽）
```

所以合规策略不会影响人在界面上看到的数据，只控制模型能看到什么。

- **脱敏**：命中字段的值替换成 `***`，其余字段照常上传
- **禁止**：模型只收到 `{"redacted": true, "summary": "命中 12 条记录"}`，看不到任何内容，
  提示词要求它只回答「这类数据按合规要求不能提供给助手」
- 生效位置在 `executor.execute()`，命中时写 `compliance.masked` / `compliance.denied` 日志

冒烟验证（临时建一条 mask 策略，跑完删掉）：

```
策略：assets.ipaddress → 脱敏后上传（hostname, note）
工具消息含 "***"：True
工具消息含真实主机名 app-01：False     ← 模型确实没拿到
```

## 三道关卡：权限 → 确认 → 合规

一条用户指令要真正落到数据库，必须连过三关。任何一关都能单独拦住它。

```
用户：「把 10.30.1.0/24 删了」
   │
   ▼
┌──────────────────────────────────────────────────────────────┐
│ ① 权限  谁能调用                                             │
│                                                              │
│  build_tools(request, surface) 按账号过滤工具清单            │
│  无权限的工具不会出现在请求里 —— 模型连名字都看不到，        │
│  不是"调用了被拒绝"，而是"根本没有这个选项"                  │
│                                                              │
│  业务端另有一层：visible_subnets(user) 限制数据范围          │
└──────────────────────────────────────────────────────────────┘
   │ 模型选中了某个工具
   ▼
┌──────────────────────────────────────────────────────────────┐
│ ② 确认  敢不敢执行                                           │
│                                                              │
│  写操作不直接执行：生成 PendingAction 并挂起                 │
│  前端弹出确认卡片（参数逐项列出）→ 人点「确认执行」→ 才跑     │
│  服务端还会再校验一次权限（模型可能记得过期的权限）          │
└──────────────────────────────────────────────────────────────┘
   │ 人点了确认
   ▼
┌──────────────────────────────────────────────────────────────┐
│ ③ 合规  能不能出网                                           │
│                                                              │
│  执行结果按 DataPolicy 分成两份：                            │
│    完整 payload  → 界面卡片、ToolAudit（授权用户可见）       │
│    llm_payload   → 模型上下文（脱敏 / 屏蔽）                 │
│                                                              │
│  策略由超级管理员维护，可以按模型或按工具配置                │
└──────────────────────────────────────────────────────────────┘
   │
   ▼
写入数据库（并且全程留下 trace 日志与审计流水）
```

三关各自有独立测试：越权调用、未确认的写操作、脱敏/屏蔽命中。

## 安全设计

- **权限执行时再判一次**：模型可能"记得"一个用户已经没有权限的工具。
- **确认即契约**：参数在提议时落库，确认接口只认 `action_id`，客户端再传的参数一律忽略；
  同一动作只能被处理一次（`select_for_update` 抢占）。
- **AI 不能设置密码**：`auth.User` 的创建/修改工具里没有密码字段，新账号落成"不可用密码"。
- **敏感字段打码**：`password` / `token` / `secret` 回显一律 `***`；日志里同样脱敏。
- **写操作有审计**：`ToolAudit` 记每次调用，admin 的 `LogEntry` 记每次数据变更。
- **JWT 只在内存**：后台面板用 session 换 60 分钟 JWT，不落 localStorage。

## 日志

单行结构化，带 trace id，一条链路串到底：

```
2026-12-08 10:54:34.223 INFO  [ffec7743905f] ai_assistant.core.llm  llm.response elapsed_ms=1405 first_token_ms=686 content_len=207
```

- trace id 写进响应头 `X-Trace-Id`，SSE 的 `meta` / `error` 里也带
- 不记对话正文（只记长度）、不记参数值（只记 key）、命中敏感词打码
- `AI_LOG_LEVEL`（默认 INFO）、`AI_LOG_FILE`（填了才落文件，5MB 轮转）

## 模型配置（在后台改，不用动 .env）

`/admin/ai_assistant/llmconfig/` 里维护模型端点，支持多条并存、随时切换：

| 字段 | 说明 |
|---|---|
| 名称 / 接口类型 | 便于区分，目前只支持 OpenAI 兼容 |
| 接口地址 | 例如 `https://api.deepseek.com`（不带 `/chat/completions`） |
| 模型 | 例如 `deepseek-chat`、`qwen-plus` |
| API Key | 留空表示沿用环境变量；已存的只显示后四位 |
| 温度 / 超时 | 每次请求生效 |
| 当前使用 | 同一时间只有一条生效 |

列表页有 **「测试连接」** 动作，直接发一个 1 token 的请求验证 key 和模型名。

生效优先级：**后台里 `is_active` 的配置 > `settings.AI_ASSISTANT` > 内置默认值**。
后台没配任何记录时，行为与以前完全一致（读环境变量）。

## 评测：AI 到底能做到什么程度

```bash
python manage.py eval_ai            # 13 道题，约 40 秒
python manage.py eval_ai --keep     # 保留会话，可在 admin 里回看
```

题库在 `evals/questions.json`，每条声明期望：

```json
{
  "id": "q04",
  "ask": "给 10.20.1.0/24 分配一个 IP，主机名 eval-01",
  "expect": { "action": "asset_ip_allocate", "args": { "hostname": "eval-01" } }
}
```

判分维度：`tools_any`（是否调用期望工具）、`tools_none_prefix`（是否乱调工具）、
`action` + `args`（确认卡片的工具和参数）、`text_contains`（回答内容）、
`no_action`（该拒绝时是否真的拒绝）。报告写到 `evals/last-run.json`。

当前基线（`deepseek-flash`，业务面）：

```
每次跑完会写 `evals/last-run.json`（通过率、耗时、工具调用次数、逐题明细），
以那个文件为准，文档只记结论方向。
```

早期版本里，「删除还有 IP 的子网」这一题会直接提出删除（服务端会拒绝兜底）。
在系统提示中补了「写操作前检查前置条件」的规则后，模型改为先查、再说明阻塞原因
（指出是哪条 IP 挡住了删除），该项通过。**即便如此，服务端校验仍然是最后一道防线**，
不能只靠提示词保证安全。

## 命令

### 日常运维

```bash
python manage.py ai_tools --surface admin   # 看后台暴露了哪些工具
python manage.py ai_tools --surface app     # 看业务端暴露了哪些
python manage.py ai_tools --json            # OpenAI tools 格式
python manage.py setup_roles --with-demo    # 建角色组 + 演示账号
python manage.py backfill_history           # 给存量 IP 补变更流水
```

### 话题边界观察

助手在 `SCOPE_GUARD=prompt` 下照常回答，但每次都会把判断写进
`logs/scope.jsonl`（不拦截、只记录）。

```bash
python manage.py scope_report               # 越界样本 + 原因分布
python manage.py scope_report --limit 50    # 多看一些样本
python manage.py scope_report --all         # 连范围内的也列出来
```

看到正常问题被判成越界 → 补进 `evals/scope.json`（`in_scope: true`），
跑 `python manage.py test ai_assistant.tests.ScopeCorpusTests` 验证规则是否修好。
样本攒到百条且无误伤后，再把 `SCOPE_GUARD` 改成 `strict`。

### 评测

```bash
python manage.py eval_ai                     # 13 道题，默认业务面
python manage.py eval_ai --surface admin --user admin
python manage.py eval_ai --keep              # 保留会话，便于在后台回看
```

## 测试

```bash
python manage.py test          # 跑全部用例
cd frontend && npm install && npm run smoke && npm run smoke:spa
```

## 文档

| 文档 | 中文 | English | 内容 |
|---|---|---|---|
| 快速开始 | [quickstart.md](docs/quickstart.md) | [quickstart.en.md](docs/quickstart.en.md) | 装包、配置、写第一个工具 |
| 架构说明 | [architecture.md](docs/architecture.md) | [architecture.en.md](docs/architecture.en.md) | 设计决策、分层、取舍 |
| 能力规范 | [ai-capability-model.md](docs/ai-capability-model.md) | [ai-capability-model.en.md](docs/ai-capability-model.en.md) | 新增能力的标准写法 |
| 后台页面 | [admin-pages.md](docs/admin-pages.md) | [admin-pages.en.md](docs/admin-pages.en.md) | 每页干什么 |
| 更新日志 | [CHANGELOG.md](CHANGELOG.md) | — | 版本变更 |

英文 README：[README.en.md](README.en.md)。

---

## 已知限制

- 列表 `filters` 只支持模型字段 + 常用 lookup，不支持自定义 `SimpleListFilter`。
- 局部更新依赖表单初值回填，多表单（fieldsets 动态表单）的复杂 `ModelAdmin` 需适配。
- 模型调用是同步流式的；生产用 ASGI（uvicorn）或 gunicorn + gevent。
- 单轮只确认一个写操作，同轮后续调用标记为「已跳过」。
- `MAX_TOOLS_PER_TURN`（默认 48）限制每次发送给模型的工具定义数。能力目录、工具搜索和动作确认仍使用当前账号的完整授权工具集合。
- DRF 适配要求显式 `register_drf_view()`，不会自动扫描 URLconf；认证由宿主完成，适配层复用 `permission_classes` 和对象级权限，但不运行 authentication、throttling、version negotiation。
- DRF 方法签名里的额外参数按 URL kwargs 传入；query/body 参数用 `@ai_tool(parameters=...)` 或 `serializer=...` 声明。返回流式或文件 Response 的 View 不能作为工具结果。
- DRF 标准 `update` / `partial_update` / `destroy` 自动带目标记录基线 guard；自定义 `@action` 的并发保护需要通过 `@ai_tool(guard=...)` 显式提供。

## 可选的 OpenAI SDK 客户端

默认使用 HTTPX。用 \`pip install "django-ai-toolkit[openai]"\` 安装 SDK 2.x，在应用里设置

\`\`\`python
AI_ASSISTANT["LLM_PROVIDER"] = "openai"
\`\`\`

切回 \`"httpx"\` 即可恢复默认实现。两种客户端使用原有的模型名、密钥与 Chat Completions 地址，支持兼容服务。工具授权和确认仍由 Toolkit 处理。SDK 自带的重试已关闭，由 Toolkit 统一控制。自定义适配器可实现 Provider.stream 上下文管理器，返回流式响应字典迭代器。
