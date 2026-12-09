# 更新日志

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
