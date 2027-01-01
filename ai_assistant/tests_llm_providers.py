import json
from unittest.mock import patch

import httpx
from django.test import SimpleTestCase
from .core import llm
from .tests_retry import CONFIG


def reply(request):
    assert str(request.url) == "https://model.invalid/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer fake"
    changes = [
        {"content": "ok"},
        {"tool_calls": [{"index": 0, "id": "c", "type":"function",
                         "function": {"name": "lookup", "arguments": "{"}}]},
        {"tool_calls": [{"index": 0, "function": {"arguments": "}"}}]},
    ]
    body = ""
    for change in changes:
        chunk = dict(id="x", model="demo", object="chat.completion.chunk", created=1,
                     choices=[dict(index=0, delta=change, finish_reason=None)])
        body += "data: " + json.dumps(chunk) + "\n\n"
    return httpx.Response(200, request=request, headers={"content-type":"text/event-stream"},
                          content=body+"data: [DONE]\n\n")


class ProvidersTest(SimpleTestCase):
    def test_stream_parity(self):
        def send(client, request):
            self.assertEqual(json.loads(request.content)["thinking"], {"type":"disabled"})
            return reply(request)

        for provider in ("httpx","openai"):
            cfg = dict(CONFIG, LLM_MODEL="demo", LLM_API_KEY="fake", LLM_BASE_URL="https://model.invalid/v1",
                       LLM_PROVIDER=provider, LLM_THINKING="disabled")
            with patch.object(httpx.Client, "_send_single_request", send), patch.object(llm,"ai_settings",return_value=cfg):
                chunks = llm.stream_chat([{"role":"user","content":"hi"}])
                self.assertEqual(next(chunks), {"type":"token","text":"ok"})
                with self.assertRaises(StopIteration) as result:
                    next(chunks)
                self.assertEqual(result.exception.value["tool_calls"][0]["function"],
                                 {"name":"lookup", "arguments":"{}"})

    def test_sdk_status(self):
        cfg = dict(CONFIG, LLM_PROVIDER="openai")
        msg = httpx.Response(401,request=httpx.Request("POST","https://model.invalid"),json={"error":{"message":"auth"}})
        with patch.object(httpx.Client,"_send_single_request",return_value=msg) as send, patch.object(llm,"ai_settings",return_value=cfg):
            with self.assertRaises(llm.LLMError) as ctx:
                list(llm.stream_chat([]))
            self.assertEqual(ctx.exception.code,"llm_http_error")
            self.assertEqual(send.call_count,1)
