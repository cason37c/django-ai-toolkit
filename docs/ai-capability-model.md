# AI 能力规范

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
