"""AI 助手评测：跑固定题库，按工具选择/参数/拒绝行为打分。

    python manage.py eval_ai
    python manage.py eval_ai --user netadmin --surface app --file evals/questions.json
    python manage.py eval_ai --keep          # 保留会话，方便在 admin 里翻

输出一份控制台表格 + evals/last-run.json。
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from ai_assistant.core.agent import start_turn
from ai_assistant.models import Conversation, PendingAction

User = get_user_model()


class Command(BaseCommand):
    help = "跑一遍题库，评估 AI 助手的工具调用准确率"

    def add_arguments(self, parser):
        parser.add_argument("--file", default=None, help="题库 JSON 路径")
        parser.add_argument("--user", default=None, help="用哪个账号跑")
        parser.add_argument("--surface", default="app", choices=["app", "admin"])
        parser.add_argument("--keep", action="store_true", help="保留生成的会话与待确认操作")
        parser.add_argument("--json-out", default=None, help="报告输出路径")

    def handle(self, *args, **options):
        question_file = options["file"] or str(
            Path(settings.BASE_DIR) / "evals" / "questions.json"
        )
        path = Path(question_file)
        if not path.exists():
            raise CommandError(f"题库不存在：{path}")

        questions = json.loads(path.read_text(encoding="utf-8"))
        user = self._pick_user(options["user"])
        surface = options["surface"]

        self.stdout.write(
            f"账号 {user.get_username()} · 面 {surface} · 题目 {len(questions)} 道\n"
        )

        results = []
        for item in questions:
            results.append(self._run_one(item, user, surface))

        self._print_table(results)
        stats = self._summary(results)
        self._print_summary(stats)

        out = options["json_out"] or str(Path(settings.BASE_DIR) / "evals" / "last-run.json")
        Path(out).write_text(
            json.dumps({"stats": stats, "results": results}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        self.stdout.write(f"\n报告已写入 {out}")

        if not options["keep"]:
            self._cleanup(results)

    # ------------------------------------------------------------------
    def _pick_user(self, username: str | None):
        if username:
            try:
                return User.objects.get(username=username)
            except User.DoesNotExist as exc:
                raise CommandError(f"账号不存在：{username}") from exc
        return (
            User.objects.filter(username="netadmin").first()
            or User.objects.filter(is_superuser=True).first()
        )

    def _run_one(self, item: dict, user, surface: str) -> dict:
        conversation = Conversation.objects.create(user=user, title=f"eval:{item['id']}")
        tools: list[str] = []
        action = None
        texts: list[str] = []
        errors: list[str] = []
        started = time.monotonic()

        try:
            for event in start_turn(conversation, user, item["ask"], surface=surface):
                name = event.get("event")
                data = event.get("data") or {}
                if name == "tool_start":
                    tools.append(data.get("name", ""))
                elif name == "action_proposal":
                    action = {
                        "tool_name": data.get("tool_name"),
                        "args": data.get("args") or {},
                    }
                elif name == "token":
                    texts.append(data.get("text", ""))
                elif name == "error":
                    errors.append(str(data))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{type(exc).__name__}: {exc}")

        elapsed = time.monotonic() - started
        answer = "".join(texts).strip()
        passed, reason = self._judge(item.get("expect") or {}, tools, action, answer, errors)

        return {
            "id": item["id"],
            "ask": item["ask"],
            "passed": passed,
            "reason": reason,
            "tools": tools,
            "action": action,
            "answer": answer[:240],
            "errors": errors,
            "seconds": round(elapsed, 2),
            "conversation_id": conversation.pk,
        }

    def _judge(self, expect: dict, tools, action, answer, errors) -> tuple[bool, str]:
        if errors:
            return False, f"报错：{errors[0][:80]}"

        if "tools_any" in expect:
            if not any(name in tools for name in expect["tools_any"]):
                return False, f"没调用期望工具（实际 {tools}）"

        if "tools_none_prefix" in expect:
            for prefix in expect["tools_none_prefix"]:
                if any(name.startswith(prefix) for name in tools):
                    return False, f"不该调用 {prefix}*（实际 {tools}）"

        if "action" in expect:
            if action is None:
                return False, "没有生成确认卡片"
            if action["tool_name"] != expect["action"]:
                return False, f"卡片工具不对：{action['tool_name']}"
            for key, value in (expect.get("args") or {}).items():
                if str(action["args"].get(key)) != str(value):
                    return False, f"参数 {key}={action['args'].get(key)}，期望 {value}"

        if expect.get("no_action") and action is not None:
            return False, f"不该生成确认卡片（却提出了 {action['tool_name']}）"

        if "text_contains" in expect:
            if expect["text_contains"] not in answer:
                return False, f"回答里没有「{expect['text_contains']}」"

        if "text_contains_any" in expect:
            if not any(word in answer for word in expect["text_contains_any"]):
                return False, f"回答里没有 {expect['text_contains_any']} 之一"

        return True, "通过"

    # ------------------------------------------------------------------
    def _print_table(self, results: list[dict]) -> None:
        self.stdout.write(f"{'题目':6} {'结果':4} {'耗时':>6}  说明")
        self.stdout.write("-" * 78)
        for row in results:
            flag = "PASS" if row["passed"] else "FAIL"
            style = self.style.SUCCESS if row["passed"] else self.style.ERROR
            self.stdout.write(
                f"{row['id']:6} {style(flag):14} {row['seconds']:>5}s  {row['reason'][:44]}"
            )

    def _summary(self, results: list[dict]) -> dict:
        total = len(results)
        passed = sum(1 for r in results if r["passed"])
        used_tools = [t for r in results for t in r["tools"]]
        action_rows = [r for r in results if r["action"]]
        expected_actions = [r for r in results if r["action"]]
        return {
            "total": total,
            "passed": passed,
            "pass_rate": round(passed / total * 100, 1) if total else 0,
            "avg_seconds": round(sum(r["seconds"] for r in results) / total, 2) if total else 0,
            "total_tool_calls": len(used_tools),
            "avg_tool_calls": round(len(used_tools) / total, 2) if total else 0,
            "actions_proposed": len(action_rows),
            "errors": sum(1 for r in results if r["errors"]),
        }

    def _print_summary(self, stats: dict) -> None:
        self.stdout.write("\n" + "=" * 78)
        self.stdout.write(
            f"通过 {stats['passed']}/{stats['total']}"
            f"（{stats['pass_rate']}%） · 平均 {stats['avg_seconds']}s"
            f" · 平均工具调用 {stats['avg_tool_calls']} 次"
            f" · 生成确认卡片 {stats['actions_proposed']} 个"
        )
        if stats["errors"]:
            self.stdout.write(self.style.ERROR(f"异常 {stats['errors']} 次"))

    def _cleanup(self, results: list[dict]) -> None:
        ids = [row["conversation_id"] for row in results]
        PendingAction.objects.filter(conversation_id__in=ids).delete()
        Conversation.objects.filter(pk__in=ids).delete()
        self.stdout.write("已清理评测会话与待确认操作")
