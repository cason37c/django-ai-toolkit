# 贡献指南

欢迎提 issue 和 PR。下面是把项目跑起来、改对一个地方、并通过验收的最短路径。

---

## 环境准备

```bash
git clone https://github.com/cason37c/django-ai-toolkit.git
cd ai-admin-assistant

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -e ".[dev,theme]" whitenoise
python manage.py migrate
python manage.py seed_assets --with-demo    # 演示账号与资产数据
python manage.py runserver 8010
```

打开：

- 后台 `http://127.0.0.1:8010/admin/`（`admin` / `admin123456`）
- 业务端 `http://127.0.0.1:8010/app/`（`netviewer` / `Net@123456`）

模型配置：后台「AI 助手 → 模型配置」，或用环境变量：

```bash
export AI_ASSISTANT_LLM_BASE_URL=https://api.deepseek.com/v1
export AI_ASSISTANT_LLM_MODEL=deepseek-chat
export AI_ASSISTANT_LLM_API_KEY=sk-xxx
```

---

## 跑测试

```bash
python manage.py test                     # 后端全部
python manage.py test ai_assistant        # 只跑框架
python manage.py test ai_assistant.tests.DataPolicyTests
```

前端冒烟：

```bash
cd frontend
npm install
npm run smoke        # 面板
npm run smoke:spa    # 业务端
```

改了前端源码后需要重新构建产物（提交时会一起带上）：

```bash
npm run build
```

---

## 目录

| 目录 | 说明 |
|---|---|
| `ai_assistant/` | 框架本体，会被打包发布 |
| `assets/` | 示例业务，不是框架的一部分 |
| `testapp/` | 框架自测用的最小业务，不发布 |
| `console/` `webapp/` | 示例项目的后台定制与 SPA 外壳 |
| `docs/` | 架构、能力规范、页面清单、快速开始 |

**硬性要求：`ai_assistant/` 不能 import `assets` / `console` / `webapp` / `config`。**
框架要能被单独安装使用，测试同理。

---

## 加一个能力

标准写法见 [docs/ai-capability-model.md](docs/ai-capability-model.md)，最短版本：

```python
from rest_framework import serializers

from ai_assistant.core.decorators import ai_tool


class QuerySerializer(serializers.Serializer):
    name = serializers.CharField(label="名称", required=False)


@ai_tool(surface=("app",), title="查询部件", serializer=QuerySerializer)
def widget_list(user, name: str = ""):
    return {"ok": True, "data": [...]}
```

注意：

- 参数用序列化器定义，schema 和校验都从它来
- 写操作要 `kind=ACTION`，会走确认流程
- 函数里必须按 `user` 做数据过滤，不要假设调用方有权限

---

## 代码约定

- 面向用户的文案用中文
- 配置分两类：运行时（后台可改）和部署时（只写代码），判断标准见
  [docs/architecture.md](docs/architecture.md) 的「配置放在哪里」
- 新增 Provider / 中间件等横切逻辑时，不要破坏 `source`、`trace_id` 这类日志字段
- 安全相关（权限、确认、合规）的改动，必须有对应的负面测试

---

## 测试约定

工具可见性受三层过滤影响（面 / 权限 / 工具发现），**不要依赖默认状态**：

```python
from ai_assistant.testing import assistant_state, tool_names

with assistant_state(discovery=True):
    self.assertIn("list_tools", tool_names(user, "app"))
```

后台数据库值优先于 `settings`，所以 `override_settings` 对运行参数无效，要改
`AssistantState`。

---

## 提交与 PR

- 一个 PR 只做一件事
- 提交信息用中文，前缀：`feat` / `fix` / `docs` / `test` / `ci` / `ui` / `chore`
- 提 PR 前请确认：

```bash
python manage.py check
python manage.py test
cd frontend && npm run smoke && npm run smoke:spa
```

- 涉及界面的改动，附一张截图
- 涉及行为的改动，说明"怎么验证的"

---

## 报 bug

请带上：

1. 期望行为 vs 实际行为
2. 复现步骤
3. 日志里的 **trace id**（响应头 `X-Trace-Id` 或日志方括号里的那串），
   有它才能把一次请求的完整链路捞出来
