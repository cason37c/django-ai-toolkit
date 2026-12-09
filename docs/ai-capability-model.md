# AI 工具的面（surface）

一句话：**工具只有一套，面由“你是谁”决定——能登录后台的人看后台工具，
业务用户只能看到业务工具。**

## 面的判定

| 面 | 谁能用 | 工具来源 | 权限 |
|---|---|---|---|
| `admin` | `is_staff`（能登录 /admin/） | `admin.site` 自动推导 + `@ai_tool（ModelAdmin 方法上）` 方法 + 显式 `surface=("admin",)` 的注册工具 | `ModelAdmin.has_*_permission` |
| `app` | 已登录的业务用户 | `register_tool(surface=("app",))` | 业务自定 `check(request)`，如 `can_allocate` |

判定发生在 `build_tools(request, surface)`：

```python
if surface == "admin" and not request.user.is_staff:
    return []          # 业务用户拿不到任何后台工具
```

HTTP 层还有一道：`AIViewMixin` 校验 `X-AI-Surface: admin` 必须 `is_staff`。
两道一起，才不会出现“目录给了、接口拒了”或者“接口放过、目录给了”的错位。

## 数据范围

同一个工具，不同身份看到的数据也不同：

- 后台：`ModelAdmin.get_queryset(request)`
- 业务：`services.visible_subnets(user)` 等业务域过滤

## 写一个新能力

**后台能力**（管理类，只有 staff 用）：

```python
class AssistantStateAdmin(admin.ModelAdmin):
    @ai_tool（ModelAdmin 方法上）(kind=ToolKind.ACTION, title="启用或停用 AI 助手",
                risk=RiskLevel.HIGH, parameters={...})
    def switch_toggle(self, request, enabled=True): ...
```

**业务能力**（业务用户用）：

```python
register_tool(
    name="asset_ip_allocate",
    title="分配 IP",
    kind=ToolKind.ACTION,
    surface=("app",),                 # 只给业务面
    check=services.can_allocate,      # 业务权限
    data_target="assets.ipaddress",   # 供合规策略匹配
    handler=allocate,
)
```

## 两个常见误区

1. **把业务工具写进 `surface=("app","admin")`**：等于让后台面也出现业务工具。
   如果确实需要，请确认它也遵守后台的数据范围。
2. **只在 HTTP 层拦、目录不拦**：能力列表会先泄漏工具名，模型会尝试调用再被拒。
   两层都要拦。

## 排除规则

`AI_ASSISTANT["EXCLUDE_APPS"]`（默认 `sessions`、`ai_assistant`）只拦
**自动推导的 CRUD**；`@ai_tool（ModelAdmin 方法上）` 的显式声明不受影响。
