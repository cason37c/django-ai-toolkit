import threading

from asgiref.sync import sync_to_async
from asgiref.testing import ApplicationCommunicator
from django.core.asgi import get_asgi_application
from django.core.handlers.asgi import ASGIRequest
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import path

from .core.log import current_trace
from .core.views import _sse


def stream_view(request):
    return _sse(request.scope["events"], "probe", asgi=isinstance(request, ASGIRequest))


urlpatterns = [path("", stream_view)]


@override_settings(ROOT_URLCONF=__name__, MIDDLEWARE=[], ALLOWED_HOSTS=["testserver"])
class StreamingTests(SimpleTestCase):
    async def test_first_frame_before_producer_finishes(self):
        release = threading.Event()
        seen = []

        def events():
            seen.append((current_trace(), threading.get_ident()))
            yield {"event": "first", "data": {}}
            ready = release.wait(3)
            seen.append((current_trace(), threading.get_ident()))
            yield {"event": "last", "data": ready}

        app = ApplicationCommunicator(get_asgi_application(), {
            "type": "http", "method": "GET", "path": "/", "headers": [],
            "query_string": b"", "events": events(),
        })
        try:
            await app.send_input({"type": "http.request", "body": b""})
            self.assertEqual((await app.receive_output())["status"], 200)
            self.assertIn(b"event: first", (await app.receive_output(timeout=2))["body"])
            release.set()
            self.assertIn(b"data: true", (await app.receive_output())["body"])
            await app.wait()
            self.assertEqual(seen[0][0], "probe")
            self.assertEqual(seen[0], seen[1])
        finally:
            release.set()
            app.stop()

    async def test_disconnect_closes_source(self):
        closed = []

        def events():
            try:
                yield {"event": "first", "data": {}}
            finally:
                closed.append(current_trace())

        response = _sse(events(), "probe", asgi=True)
        iterator = aiter(response)
        await anext(iterator)
        await sync_to_async(response.close)()
        await iterator.aclose()
        self.assertEqual(closed, ["probe"])


@override_settings(AI_ASSISTANT={"ALLOW_WRITE_TOOLS": True})
class AsyncHandlerTests(TestCase):
    def test_async_action_rolls_back_on_failure(self):
        from .core.executor import execute
        from .core.registry import ToolKind, ToolSpec

        user = get_user_model().objects.create_user(username="probe")
        called = []

        async def action(ctx):
            await get_user_model().objects.filter(pk=user.pk).aupdate(first_name="changed")
            called.append(True)
            raise ValueError("abort")

        spec = ToolSpec(
            name="probe", title="probe", description="", kind=ToolKind.ACTION,
            module="test", parameters={"type": "object", "properties": {}},
            handler=action, check=lambda request: True,
        )
        result = execute(spec, {}, user)
        self.assertEqual(called, [True])
        self.assertFalse(result.payload["ok"])
        user.refresh_from_db()
        self.assertEqual(user.first_name, "")
