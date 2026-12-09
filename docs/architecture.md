# 架构说明

本文讲"为什么这么设计"，具体怎么写代码见
[docs/ai-capability-model.md](ai-capability-model.md)，每页界面干什么见
[docs/admin-pages.md](admin-pages.md)。

---

## 一、要解决的问题

Django Admin 是给管理员用的后台，但企业里真正耗人力的是重复的数据查询和录入。
这个项目的目标不是"给后台加个聊天框"，而是：

> **让业务系统的操作变成 AI 可调用的能力，同时保证 AI 不能乱来。**

三条必须同时成立：

1. AI 知道系统里有哪些能力、参数是什么
2. AI 只能做当前账号有权限做的事
3. AI 的每个写操作都要有人点头

---

## 二、六条核心设计决策

### 1. 能力从现有代码推导，不重复定义

如果每个功能都手写一份工具定义，业务代码和工具定义就是两套真相，必然漂移。

```
注册 ModelAdmin                → 自动生成 CRUD 工具（零代码）
ModelAdmin 方法 + @ai_tool     → 后台自定义能力
普通函数 + @ai_tool(surface=("app",)) + 序列化器 → 业务能力
```

开发者只写业务代码，**AI 能力是副产品**。

### 2. 面（surface）由身份决定，不由代码位置决定

```
能登录 /admin/（is_staff） → admin 面
普通登录用户               → app 面
```

目录层（`build_tools` 返回空）和接口层（`X-AI-Surface` 校验）各拦一次。
业务用户永远拿不到"改用户密码"的工具，这是代码级隔离，不靠提示词。

### 3. 写操作一律挂起，人确认才执行

```
模型决定调用写工具
  → 生成 PendingAction 并挂起（不执行）
  → 前端弹确认卡片（参数逐项列出）
  → 人点确认 → 服务端再校验权限 → 执行
  → 超过有效期（默认 10 分钟）自动失效
```

模型提议、人决策、系统执行，责任边界清晰。

### 4. 合规边界划在"出网"那一刻

```
工具执行 → 完整 payload ─┬─→ 界面卡片 / 审计（授权用户，完整）
                          └─→ 合规策略 → llm_payload（脱敏/屏蔽）
```

只有 `llm_payload` 会进模型上下文。合规是"不能给第三方"，不是"不能给人"。

### 5. 规模控制是框架的责任

工具越多，token 成本越高、选择越容易出错。框架提供：

- **工具检索**：超过阈值时本地打分，只发 TopK
- **话题边界**：越界问题本地拦截，不调模型

使用者不需要自己控制规模，按规范加功能即可。

### 6. 默认保守，用数据决定何时收紧

`SCOPE_GUARD` 三档：`off` / `prompt`（默认，只记录）/ `strict`（硬拦截）。

配套观察数据（`logs/scope.jsonl`）、报告命令（`scope_report`）和负样本题库
（`evals/scope.json`）。没有数据证明不误伤之前，不默认硬拦。

---

## 三、分层

```
┌──────────────────────────────────────────────────────────┐
│ 接入层                                                    │
│   后台面板（/admin/ 右下角）   业务 SPA（/app/）            │
│   同一套面板组件，靠 X-AI-Surface 区分                     │
└───────────────────────────┬──────────────────────────────┘
                            │ SSE 流式
┌───────────────────────────▼──────────────────────────────┐
│ 对话层  core/agent.py                                     │
│   start_turn → 意图判断 → 工具检索 → 循环：模型 ⇄ 工具      │
│   写操作 → PendingAction 挂起 → resume_after_action        │
└───────────────────────────┬──────────────────────────────┘
┌───────────────────────────▼──────────────────────────────┐
│ 能力层                                                    │
│   providers.build_tools(request, surface)                 │
│     ├─ 面过滤（is_staff）                                  │
│     ├─ 权限过滤（has_*_permission / check）                │
│     └─ 工具检索（retrieval.select_tools）                  │
│   registry.ToolSpec  ← 唯一的能力描述                      │
└───────────────────────────┬──────────────────────────────┘
┌───────────────────────────▼──────────────────────────────┐
│ 执行层  core/executor.py                                  │
│   参数校验 → 二次鉴权 → 调用 handler → 合规过滤 → 审计      │
└───────────────────────────┬──────────────────────────────┘
┌───────────────────────────▼──────────────────────────────┐
│ 业务层  services.py（唯一事实来源） / ModelAdmin            │
└───────────────────────────┬──────────────────────────────┘
┌───────────────────────────▼──────────────────────────────┐
│ 存储层  会话 / 消息 / 待确认 / 审计 / 模型配置 / 合规策略    │
└──────────────────────────────────────────────────────────┘
```

---

## 四、一次提问的完整链路

以「给 10.20.1.0/24 分配一个 IP 给 printer-01」为例：

```
1. 前端 POST /api/ai/chat/  {message, page_context}
2. AIViewMixin.initial
     ├─ 校验 surface（admin 面需 is_staff）
     ├─ 校验总开关（AssistantState）
     └─ 校验 use_assistant 权限
3. start_turn
     ├─ 存用户消息
     ├─ 话题边界检查（记录；strict 时直接回绝）
     ├─ 能力问题？→ 确定性回答，不调模型
     └─ 否则进 _run_loop
4. _run_loop
     ├─ build_tools（面过滤 + 权限过滤 + 检索）
     ├─ 组装系统提示（用户、页面上下文、工具清单、工作规则）
     └─ 循环（最多 6 步）
          模型 → 调用 asset_ip_allocate
          → executor.execute
               ├─ 参数校验
               ├─ 二次鉴权
               ├─ 写操作 → 生成 PendingAction，暂停
               └─ 返回事件给前端
5. 前端显示确认卡片
6. 用户点确认 → POST /api/ai/actions/<id>/confirm/
     → resume_after_action
          ├─ 再校验权限
          ├─ 执行 services.allocate
          ├─ 合规过滤 → 写 ToolAudit
          └─ 继续循环，模型生成最终回答
```

---

## 五、三道安全关卡

| 关卡 | 位置 | 拦什么 |
|---|---|---|
| 权限 | `providers` + `executor` | 没权限的工具连名字都看不到 |
| 确认 | `agent` + `PendingAction` | 写操作必须人点确认 |
| 合规 | `compliance` | 敏感字段不出网 |

三者独立，任何一关都能单独拦住。

---

## 六、能力扩展

```
开发者写代码
  ├─ 新模型 → 注册 ModelAdmin → 自动 5 个 CRUD 工具
  ├─ 后台特殊操作 → ModelAdmin 方法 + @ai_tool
  └─ 业务功能 → 普通函数 + @ai_tool(surface=("app",))
                  └─ 参数用 DRF 序列化器 → 自动生成 Schema + 校验
```

启动检查兜底：`@ai_tool` 用了但没注册（例如忘写 `surface`）会在
`manage.py check` 报 `ai_assistant.W001`，不会静默失效。

---

## 七、数据合规模型

```
DataPolicy（整体）          FieldPolicy（逐字段）
  target: assets.ipaddress    policy → DataPolicy
  mode: allow/mask/deny       field: hostname
  is_active                   mode: allow/mask/deny
```

优先级：整体 deny > 字段规则 > 整体 mask。
字段规则跟随外层策略的启用状态——停用策略，字段规则一起失效。

---

## 八、可观测性

| 维度 | 载体 |
|---|---|
| 链路 | `[trace_id]` 贯穿日志，`X-Trace-Id` 响应头 |
| 触发来源 | `source=http`（人工）/ `source=ai-tool`（AI） |
| 会话 | `Conversation` + `Message`（存的是模型实际看到的内容） |
| 执行 | `ToolAudit`：工具、入参、耗时、成败 |
| 待办 | `PendingAction`：pending / executed / rejected / expired |
| 边界 | `logs/scope.jsonl` + `scope_report` |

---

## 九、前端

```
frontend/src/         面板（后台与 SPA 共用）
  App.vue             悬浮面板，可拖拽、位置记忆
  useChat.js          SSE 消费、消息状态、工具链
  markdown.js         轻量渲染（先转义再套标签）
  ui/registry.js      生成式 UI 白名单

frontend/spa/         业务 SPA（登录、IP/子网、批量导入）
```

构建用 Rollup（这台机器上 esbuild 的子进程会被安全策略拦），
构建后自动执行 `collectstatic`。

---

## 十、有意的取舍

| 取舍 | 理由 |
|---|---|
| 后台不显示业务数据 | 后台管权限，业务在 SPA，避免两套入口 |
| 工具检索默认阈值 40 | 当前规模不触发，避免"漏工具"；规模大了自动生效 |
| 话题边界默认 `prompt` | 负样本不足前不硬拦，先用数据观察 |
| 消息历史只存文本 | 卡片事件不落库，恢复会话只能看文本（成本考量） |
| 不做对话历史侧栏 | 企业场景很少回翻，收益低于风险 |
| 定时任务未纳入 | 目前只有 HTTP 和 AI 两种触发来源 |

---

## 十一、相关文档

| 文档 | 内容 |
|---|---|
| [ai-capability-model.md](ai-capability-model.md) | 新增能力的标准写法 |
| [admin-pages.md](admin-pages.md) | 后台每页干什么 |
| [../README.md](../README.md) | 概览、安装、命令、评测 |
