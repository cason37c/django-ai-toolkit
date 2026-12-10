# AI 能力规范

中文 · [English](ai-capability-model.en.md)

本文是项目里"新增一个 AI 能力"的唯一标准。所有能力最终都变成工具，
由**面（surface）**决定谁能用。

---

## 1. 三条路径

| 你要做的事 | 怎么写 | 面 | 参数从哪来 |
|---|---|---|---|
| 让 AI 能增删改查一个后台模型 | 把 ModelAdmin 注册到 admin | admin | 自动（ModelAdmin 表单） |
| 后台需要一个非 CRUD 的能力 | ModelAdmin 方法 + `@ai_tool` | admin | 自动（方法签名）/ 手写 |
| 业务功能要给 AI 用 | 普通函数 + `@ai_tool(surface=("app",))` | app | 序列化器 / 函数签名 |

**没有第二套装饰器**，也没有"业务专用"的名字。`@ai_tool` 的含义就一句：
**把这个方法/函数暴露给 AI。**

---

## 2. 面（surface）由身份决定

| 面 | 谁能用 | 怎么判定 |
|---|---|---|
| `admin` | 能登录 `/admin/` 的人 | `is_staff` |
| `app` | 已登录的业务用户 | 已认证 |

两道关都要过：

1. **目录层**：`build_tools(request, surface)` 里，非 staff 拿不到任何 admin 工具
2. **接口层**：`X-AI-Surface: admin` 必须 `is_staff`

只拦一层会出问题：目录不拦 → 能力列表泄漏工具名；接口不拦 → 越权。

---

## 3. `@ai_tool` 参数

| 参数 | 说明 | 默认 |
|---|---|---|
| `surface` | `("app",)` 或 `("admin",)` | `("admin",)` |
| `kind` | `QUERY` 只读 / `ACTION` 有副作用 | `QUERY` |
| `title` | 中文标题，能力列表里显示 | 函数首行 docstring |
| `description` | 给模型看的说明，写清"什么时候用它" | 同上 |
| `name` | 工具名，全局唯一 | 函数名 |
| `module` | 能力分组，如「资产管理」 | `业务功能` |
| `serializer` | DRF 序列化器，参数 schema 的唯一来源 | 无（退回函数签名） |
| `risk` | `LOW` / `MEDIUM` / `HIGH` | `LOW` |
| `check` | 权限判定 `callable(request) -> bool` | 无 |
| `data_target` | 数据对象，如 `assets.ipaddress`，供合规策略匹配 | 空 |
| `view` | 卡片渲染类型，如 `entity.table` | 空 |

---

## 4. 参数用序列化器，不要手写 schema

项目规范是"Django + DRF"，参数定义就该只有一份：

```python
class IpQuerySerializer(serializers.Serializer):
    zone_id = serializers.IntegerField(
        required=False, label="网络区域", help_text="留空表示全部区域"
    )
    status = serializers.ChoiceField(
        choices=["allocated", "reserved"], required=False,
        label="状态", help_text="只统计某一状态的地址",
    )


@ai_tool(surface=("app",), title="按条件查询 IP 台账", serializer=IpQuerySerializer)
def asset_ip_query(user, zone_id=None, status=""):
    """按区域或状态统计 IP 台账。"""
    ...
```

装饰器自动转成 JSON Schema：

```json
{"type": "object",
 "properties": {
   "zone_id": {"type": "integer", "title": "网络区域", "description": "留空表示全部区域"},
   "status":  {"type": "string", "title": "状态", "enum": ["allocated", "reserved"]}
 }}
```

并且**用同一个序列化器校验入参**：模型传错值直接返回
`参数校验失败 —— status: 取值必须是 ['allocated', 'reserved']`，
不会带着脏参数进业务代码。

没有序列化器时，退化为从函数签名推导：类型注解定类型，docstring 里
`参数名: 说明` 那种行当字段标题。

---

## 5. 函数的形状

```python
def 函数名(user, ...参数...):
    """一句话说明它做什么。"""
    return {"ok": True, "data": ..., "message": "给人看的一句话"}
```

- 第一个参数固定是 `user`（当前登录用户）
- 其余参数来自序列化器/签名
- 返回值统一 `{"ok", "data", "message"}`

**不要**在函数里做这些事：

| 不要做 | 应该由谁做 |
|---|---|
| 判断用户有没有权限 | `check=` 参数 |
| 决定要不要弹确认 | `kind=ACTION` + `risk` |
| 脱敏、屏蔽字段 | 数据合规策略（`DataPolicy` / `FieldPolicy`） |
| 拼 JSON Schema | `serializer=` |

---

## 6. 放哪里

```
assets/ai_tools.py          ← 业务工具，启动时自动导入并注册
ai_assistant/*_tools.py     ← 框架自身的后台工具
```

`apps.py` 里的 `autodiscover_modules("ai_tools")` 会在启动时导入每个 app 的
`ai_tools.py`，所以**新增工具不需要改任何注册表**。

---

## 7. 常见错误

| 错误 | 后果 |
|---|---|
| 把业务工具写成 `surface=("app", "admin")` | 后台面也出现业务工具，权限/数据范围错位 |
| 只在接口层拦权限 | 能力列表里先泄漏工具名 |
| 在 handler 里自己判权限 | 模型可能记得过期权限，应交给 `check` |
| 手写 `parameters` 而不写序列化器 | 两处定义，迟早漂移 |

---

## 8. 相关文件

| 文件 | 职责 |
|---|---|
| `ai_assistant/core/decorators.py` | `@ai_tool` 装饰器 |
| `ai_assistant/core/toolbox.py` | `register_tool()` 底层注册 |
| `ai_assistant/core/drf_schema.py` | 序列化器 → JSON Schema |
| `ai_assistant/core/providers.py` | 按面/权限过滤工具目录 |
| `ai_assistant/core/executor.py` | 执行 + 二次鉴权 + 合规 |
| `ai_assistant/contrib/admin/introspection.py` | ModelAdmin → 自动工具 |

---

## 函数签名的两种写法

框架支持两种 handler 签名，取决于你用哪种注册方式。**混用会静默失败**（参数收不到，
handler 用默认值跑完），所以务必对上。

### `@ai_tool` 装饰器：`(user, **参数)`

```python
@ai_tool(surface=("app",), serializer=OrderQuerySerializer)
def order_get(user, order_id: int):
    """框架会把 user 和校验过的参数解包传进来。"""
    return {"ok": True, "data": {...}}
```

- 第一个参数固定是 `user`
- 其余参数名与序列化器字段一一对应
- 返回值必须是 `{"ok": bool, "data": ...}` 或 `{"ok": False, "error": {...}}`

### `register_tool` 函数：接收 `ToolContext`

```python
from ai_assistant.core.toolbox import register_tool

def handler(ctx):
    """ctx 里有 request / user / args。"""
    value = ctx.args.get("value", "")
    return {"ok": True, "data": {"value": value}}

register_tool(
    name="demo_action",
    title="示例动作",
    kind=ToolKind.ACTION,
    surface=("app",),
    parameters={"type": "object", "properties": {...}},
    handler=handler,
)
```

- 只接收一个 `ToolContext`
- 参数从 `ctx.args` 取，框架已经按 `parameters` 校验过
- 需要当前用户用 `ctx.user`，需要请求（做权限判断）用 `ctx.request`

### 怎么选

| 场景 | 用哪个 |
|---|---|
| 绝大多数业务能力 | `@ai_tool` + DRF 序列化器（schema 和校验都自动） |
| 需要手写 JSON Schema、或动态生成工具 | `register_tool` |

内部框架自己注册的工具（`compliance_*`、`assistant_*`、工具发现的三件套）都是
`register_tool` 写法，因为它们的参数结构是手写或运行时决定的。

---

## ui 卡片通道（界面可见、模型不可见）

工具的返回值可以带一个 `ui` 字段，它**只用于渲染聊天卡片**，框架会把它从模型上下文里剔除。

```python
def credential_list(ctx):
    return {
        "ok": True,
        "data": [...],          # 发给模型，会被合规策略处理
        "ui": {                 # 只给界面，原样渲染
            "type": "entity.table",
            "props": {
                "title": "凭据（仅界面可见）",
                "columns": [{"key": "password", "label": "密码"}],
                "rows": [{"id": 1, "cells": {"password": "真实密码"}}],
            },
        },
    }
```

**为什么需要它**：合规要求「敏感数据不出网」，但不代表用户看不到。
典型场景：用户问「数据库密码是多少」——模型只能看到 `***`，如实说明看不到；
而卡片里显示真实值给**有权限的用户**。

两条通道各管一段：

| 字段 | 去向 | 是否经过合规 |
|---|---|---|
| `data` | 模型上下文 + 审计 | 是 |
| `ui` | 仅前端渲染 | 否（但从不进入模型上下文） |

> 注意：不要让 `ui` 里的内容出现在 `data` 里，否则合规会照常脱敏——
> 这正是「卡片看得到、模型看不到」的关键。

---

## 自动卡片：view="auto"

自定义工具不用手写 `ui` 也能出卡片：

```python
@ai_tool(
    surface=("app",),
    title="服务清单",
    view="auto",
    labels={"name": "服务", "replicas": "实例数", "status": "状态"},
    serializer=ServiceQuerySerializer,
)
def service_list(user, env: str = ""):
    return {"ok": True, "data": [{"name": "order-service", "replicas": 4}]}
```

规则：

| 返回的 `data` | 卡片 |
|---|---|
| list[dict] | 表格（列取自第一行的键） |
| dict | 详情（键值对） |
| 其它 | 不渲染 |

列名优先用 `labels`，其次用序列化器字段的 `label`，最后回退字段名。

> **注意**：自动卡片的数据来自 `payload["data"]`，会经过合规策略。
> 想让某个字段「界面可见、模型脱敏」，用工具自带的 `ui` 字段（见上一节）。
