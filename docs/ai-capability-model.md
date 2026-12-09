# AI 能力分层

一句话：**能力按「来源」分两层，不按标记分。** ModelAdmin 产出的只服务后台，
业务 service 产出的只服务业务端。

## 两层能力

| | 后台能力 | 业务能力 |
|---|---|---|
| 载体 | `admin.site` 里注册的 ModelAdmin | 业务 service 函数 |
| 声明方式 | 自动推导（CRUD）+ `@admin_tool` 方法 | `register_tool(...)` |
| 面（surface） | 只有 `admin` | `app`（可显式加 `admin`） |
| 权限 | `ModelAdmin.has_view/change/add/delete_permission` | 自定 `check(request)`，如 `services.can_allocate` |
| 数据范围 | `get_queryset(request)`，后台视角全量 | `services.visible_*(user)`，按业务域过滤 |
| 目录构建 | 启动时扫描 + 进程级缓存 | 注册表实时读取 |
| 渲染 | 依赖 ModelAdmin 表单/字段，出 `entity.table / detail / diff` | 返回自定义 payload，按 `spec.view` 渲染 |
| 谁能用 | `is_staff` + 对应 model 权限 | 业务侧权限（如 `assets.change_ipaddress`） |

## 为什么不能混

把 `@ai_tool` 标到 ModelAdmin 上，会让业务装饰器进入后台目录——
权限判断、数据范围、缓存策略全部错位。反过来把后台工具暴露给业务端，
等于绕过业务数据域过滤。

## 写一个新能力的正确姿势

### 后台能力（管理类页面）

```python
class AssistantStateAdmin(admin.ModelAdmin):
    @admin_tool(kind=ToolKind.ACTION, title="启用或停用 AI 助手",
                risk=RiskLevel.HIGH, parameters={...})
    def switch_toggle(self, request, enabled=True):
        ...
```

- 自动出现在后台助手（`surface=admin`）
- 权限自动取 `change_assistantstate`
- 即使所属 app 在 `EXCLUDE_APPS` 里也会被收录（这是显式声明）

### 业务能力（给业务用户）

```python
def allocate(ctx):
    return services.allocate(ctx.user, ...)

register_tool(
    name="asset_ip_allocate",
    title="分配 IP",
    kind=ToolKind.ACTION,
    module="资产管理",
    surface=("app",),          # 只给业务端
    check=services.can_allocate,
    data_target="assets.ipaddress",
    handler=allocate,
)
```

## 助手自身的管理能力

开关、模型配置、数据合规属于「后台能力」，但**不是普通 CRUD**：

- 开关：`AssistantStateAdmin` 上的 `@admin_tool`（见上）
- 模型配置 / 数据合规：`register_tool(surface=("admin",))` 集中注册在
  `compliance_tools.py` / `perm_tools.py`，因为它们操作的是权限表和策略表，
  不是某个业务模型的数据

## 排除规则的位置

`AI_ASSISTANT["EXCLUDE_APPS"]`（默认含 `sessions`、`ai_assistant`）
只拦**自动推导的 CRUD**。`@admin_tool` 的显式声明不受它影响。
