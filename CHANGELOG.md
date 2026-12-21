# 更新日志

## 0.2.12

- 写操作确认卡片新增业务对象摘要（`context`）：展示「变更单 #11」、可读标题/副标题和业务字段，不再只有参数表。
- DRF 适配器为 ViewSet 标准写操作自动生成目标摘要；APIView 写操作可用 `@ai_tool(preview_fields=(...))` 明确展示哪些字段（例如标题、设备、状态、配置命令），敏感字段自动跳过。
- 对象摘要同时写入初始 `action_proposal` 和记录发生变化后的重算提案；预览失败或对象不可见时退回仅显示参数，不影响权限和确认执行。

## 0.2.11

- 修复 AI 助手向用户直接展示 `pk` 等内部参数名的问题：DRF 路径参数按 `data_target` / 模型生成中文标题（如「变更单编号」），Serializer 字段补齐 `title`，`@ai_tool(labels=...)` 可覆盖显示名。
- `tool_start` / `action_proposal` 统一使用中文参数标签；面板展开工具详情不再显示原始 JSON 参数键，改为「标签 + 值」；确认卡片提示改为面向用户的文案。
- 工具结果和写操作确认的底层仍保留原始参数键，模型调用和审计不受影响。

## 0.2.10

- DRF 适配器在调用 APIView 方法时复用 `handle_exception()`，让业务异常继续映射为原来的 HTTP 响应（如 demo 的 `ChangeConflict` → 409、`ChangeForbidden` → 403）。

## 0.2.9

- 新增 `ai_assistant.contrib.drf`：显式注册 DRF `APIView`、`GenericAPIView`、`ViewSet`、`GenericViewSet`、`ModelViewSet`。
- `ModelViewSet` 等自动生成标准 CRUD 工具（受 `http_method_names` 限制）；`@action` 与 APIView 的 `get/post/...` 方法可用 `@ai_tool` 标注。
- 复用 DRF `permission_classes`、对象级权限、Serializer Schema/校验、`get_queryset()` 与 `Response`；写操作接入 PendingAction、确认、Action Guard 和审计。
- 标准 update / partial_update / destroy 自动带上目标记录基线 guard；`APIView` 的 `@ai_tool` 方法不会像普通函数一样被误注册。

## 0.2.8

- `ToolSpec` 构造时强制校验 `description` 必须是字符串；传错类型会立即抛出带工具名的 `TypeError`，避免到模型请求时才出现 400。

## 0.2.7

- 修复 `assistant_access_set` 工具的 `description` 因尾逗号变成 tuple，导致全权限后台助手的模型请求被 DashScope 以 400 拒绝的问题。
- 新增测试确保所有后台工具的模型工具描述都是字符串。

## 0.2.6

- 动作基线增加多对多字段摘要，修改/删除确认时也能检测 M2M 字段的并发变化。

## 0.2.5

- 保持“确认时工具已不可用”动作的原有 `error` 字段值 `tool_unavailable`，兼容既有调用方和测试。

## 0.2.4

- 写操作新增 Action Guard 基线机制：自动 CRUD 的修改/删除在提议时保存目标记录摘要，确认时在事务内锁定并重算。
  如果记录在等待确认期间发生变化，旧动作标记为 `superseded`，不执行，系统生成新的待确认动作并返回给用户重新确认。
- 新增 `ActionRecheck` 以及 `ToolSpec.guard`、`@ai_tool(guard=...)`、`register_tool(guard=...)`，自定义写工具可接入同一套重算流程。
- 确认接口在重算时通过 SSE 返回提示文本和新的 `action_proposal`，需要用户再次确认；记录已被删除或无法重算时返回冲突并保持目标不变。

## 0.2.3

- 修复 AI 面板在较矮视口/旧内核浏览器下输入区被长内容顶出视口：面板高度加回退与 max-height 约束，消息区补 `min-height: 0`，输入区保持可见。

## 0.2.2

- LLM 客户端加入有界重试：连接错误、超时、429、5xx 按指数退避重试
  （默认 2 次，`LLM_MAX_RETRIES` / `LLM_RETRY_BACKOFF` 可配）。
- 已经输出 token 后不再重试，避免重复输出和重复计费；400 / 401 / 403 立即抛出。
- `llm.retry` 事件记录尝试次数、状态码和退避时长；`llm.response` 增加 `attempts`。

## 0.2.1

- 工具结果在截断前应用模型侧数据策略。现有卡片和流式事件继续使用原有格式。
- 确认和拒绝会在返回对话流前保存结果。可用 `GET /api/ai/actions/<id>/` 查看自己的动作状态，请求使用动作发起时的面。
- 业务工具装饰器会处理 `enabled=False` 和 `confirm=True`。旧的 `confirm=False` 写法继续沿用全局确认策略。
- `MAX_TOOLS_PER_TURN` 只限制模型请求中的工具定义数，已授权的工具仍可用于发现和确认。

## 0.2.0

面向"别人能接进自己项目"的一版：接入从 60 行胶水降到一行标签，
并补上合规数据"界面可见、模型不可见"的通道。

**业务页面接入**

- 新增 `{% ai_panel surface="app" %}` 模板标签：挂载点、样式、配置脚本一次渲染
- 新增 `ai_assistant.auth_urls`：可直接 include 的登录 / 退出路由（自带登录页）
- 新增业务面 `POST /api/ai/bootstrap-app/`：只要求登录 + `use_assistant`，不要求 `is_staff`
- 修正：模板里的配置 JSON 被 HTML 转义，导致面板脚本失效

**数据合规**

- 新增 `ui` 卡片通道：工具可返回只给界面渲染的数据（可含真实值），框架保证它不进入模型上下文
- 提示词新增脱敏引导：字段为 `***` / `[已屏蔽]` 时，引导用户查看卡片，而不是回答"查不到"

**自定义工具的卡片**

- 新增 `view="auto"`：按返回数据形状自动生成表格 / 详情卡片，无需手写 `ui` JSON
- 新增 `labels` 参数：给自动卡片指定中文列名

**初始化**

- 新增 `manage.py setup_ai_assistant`：建授权组、给账号授权、打印下一步

**兼容性**

- 现有 `register_tool` / `@ai_tool` 用法不变；新增参数均为可选

## 0.1.0

首个可用版本。

**能力发现**

- 三条路径：注册 `ModelAdmin` 自动生成 CRUD 工具；`ModelAdmin` 方法 + `@ai_tool`；普通函数 + `@ai_tool(surface=("app",))`
- DRF 序列化器自动生成 JSON Schema，并用它校验模型传入的参数
- 启动检查 `ai_assistant.W001`：`@ai_tool` 用了但没注册时报警

**面与权限**

- `admin` / `app` 两个面，由"能否登录后台"决定
- 目录层与接口层各过滤一次
- 全局开关（`AssistantState`）与单账号权限（`use_assistant`）分离

**执行安全**

- 写操作挂起为 `PendingAction`，人工确认后执行，超时失效
- 合规策略：对象级 + 字段级，逐字段允许 / 脱敏 / 禁止
- 合规过滤只作用于"发给模型的内容"，界面与审计保留完整数据

**运行与观测**

- 全链路 `trace_id`（`X-Trace-Id`），日志区分 `source=http` / `source=ai-tool`
- `ToolAudit` 记录每次工具调用的入参、耗时、成败
- 后台看板：会话数、待确认、今日调用

**规模控制**

- 工具发现（默认关闭）：`list_tools` / `find_tools` / `describe_tool` 三个元工具，按需加载定义
- 话题边界三档：`off` / `prompt`（记录不拦截）/ `strict`（本地拦截）
- 边界观察记录与 `scope_report` 报告命令

**前端**

- 后台与业务端共用的悬浮面板：流式输出、工具链、确认卡片、可拖拽
- 生成式 UI 白名单：表格 / 详情 / 差异 / 创建 / 删除 / 操作
- 业务端 SPA 示例（IP 资产管理）

**配置**

- 模型端点、合规策略、开关、工具发现与步数均可在后台修改，保存即生效
- 优先级：后台数据库值 > `settings.AI_ASSISTANT` > 代码默认值
