"""DRF View / ViewSet 接入 AI 工具的回归测试。"""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from rest_framework import filters, mixins, permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from ai_assistant.contrib.drf import clear_drf_views, register_drf_view
from ai_assistant.core.decorators import RiskLevel, ToolKind, ai_tool
from ai_assistant.core.executor import ToolContext, build_request, execute
from ai_assistant.core.providers import build_tools, find_tool

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "is_active"]
        read_only_fields = ["id"]


class EchoQuerySerializer(serializers.Serializer):
    q = serializers.CharField(required=False, allow_blank=True, label="查询词")


class IsSelf(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.pk == request.user.pk


class EchoAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @ai_tool(
        kind=ToolKind.QUERY,
        title="DRF 回显",
        description="回显路径与查询参数。",
        surface=("app",),
        parameters={
            "type": "object",
            "properties": {"q": {"type": "string", "title": "查询词"}},
            "additionalProperties": False,
        },
    )
    def get(self, request, pk: int):
        return Response({
            "pk": pk,
            "q": request.query_params.get("q"),
            "user": request.user.username,
        })


class UndecoratedAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response({"secret": True})


class GenericEchoView(GenericAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    @ai_tool(
        kind=ToolKind.QUERY,
        title="通用视图查看用户",
        description="复用 GenericAPIView 的 get_object 和 Serializer。",
        surface=("app",),
    )
    def get(self, request, pk: int):
        obj = self.get_object()
        return Response(self.get_serializer(obj).data)


class BusinessConflictAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @ai_tool(
        kind=ToolKind.ACTION,
        title="业务冲突",
        description="测试 APIView 的 handle_exception 映射。",
        surface=("app",),
        confirm=False,
    )
    def post(self, request):
        raise LookupError("状态已变化")

    def handle_exception(self, exc):
        if isinstance(exc, LookupError):
            return Response({"detail": "业务状态冲突"}, status=409)
        return super().handle_exception(exc)


class SerializerAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @ai_tool(
        kind=ToolKind.QUERY,
        title="Serializer 回显",
        description="从 Serializer 生成参数 Schema。",
        surface=("app",),
        serializer=EchoQuerySerializer,
    )
    def get(self, request, pk: int):
        return Response({"pk": pk, "q": request.query_params.get("q")})


class UserTargetAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @ai_tool(
        kind=ToolKind.ACTION,
        title="演示业务对象编号",
        description="测试仅声明 data_target 时也能推导业务对象的中文编号标签。",
        surface=("app",),
        data_target="auth.user",
        labels={"username": "用户名", "first_name": "名字"},
        preview_fields=("username", "first_name"),
    )
    def post(self, request, pk: int):
        return Response({"pk": pk})


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["username", "first_name"]
    ordering_fields = ["username"]

    @ai_tool(
        kind=ToolKind.ACTION,
        title="停用用户",
        description="把一条用户记录停用。",
        risk=RiskLevel.HIGH,
        confirm=True,
        surface=("app",),
    )
    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        obj = self.get_object()
        obj.is_active = False
        obj.save(update_fields=["is_active"])
        return Response({"id": obj.pk, "is_active": obj.is_active})


class SelfOnlyUserViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, IsSelf]


class GetOnlyUserViewSet(UserViewSet):
    http_method_names = ["get"]


class DrfAdapterTests(TestCase):
    def setUp(self):
        clear_drf_views()
        self.user = User.objects.create_user("drf_owner", "owner@example.com", "pw")
        self.other = User.objects.create_user("drf_other", "other@example.com", "pw")
        register_drf_view(EchoAPIView, surface=("app",), name_prefix="drf_echo")
        register_drf_view(UndecoratedAPIView, surface=("app",), name_prefix="drf_secret")
        register_drf_view(GenericEchoView, surface=("app",), name_prefix="drf_generic")
        register_drf_view(BusinessConflictAPIView, surface=("app",), name_prefix="drf_conflict")
        register_drf_view(SerializerAPIView, surface=("app",), name_prefix="drf_serializer")
        register_drf_view(UserTargetAPIView, surface=("app",), name_prefix="drf_target")
        register_drf_view(UserViewSet, surface=("app",), name_prefix="drf_user")
        register_drf_view(SelfOnlyUserViewSet, surface=("app",), name_prefix="drf_self")
        register_drf_view(GetOnlyUserViewSet, surface=("app",), name_prefix="drf_getonly")

    def tearDown(self):
        clear_drf_views()

    def _tool(self, name):
        spec = find_tool(build_request(self.user), name, "app")
        self.assertIsNotNone(spec, f"missing DRF tool {name}")
        return spec

    def _execute(self, name, args, user=None):
        return execute(self._tool(name), args, user or self.user)

    def test_api_view_decorated_method_is_exposed_and_gets_query_and_path(self):
        spec = self._tool("drf_echo_get")
        self.assertEqual(spec.source, "drf")
        self.assertEqual(spec.parameters["required"], ["pk"])
        self.assertIn("q", spec.parameters["properties"])
        result = self._execute("drf_echo_get", {"pk": 5, "q": "hello"})
        self.assertTrue(result.ok, result.payload)
        self.assertEqual(result.payload["data"], {
            "pk": 5,
            "q": "hello",
            "user": "drf_owner",
        })

    def test_undecorated_api_view_methods_are_not_exposed(self):
        names = {spec.name for spec in build_tools(build_request(self.user), "app")}
        self.assertNotIn("drf_secret_get", names)
        self.assertFalse(any(name.startswith("drf_secret") for name in names))

    def test_drf_permissions_hide_from_anonymous_and_allow_authenticated(self):
        anon_request = build_request(AnonymousUser())
        self.assertIsNone(find_tool(anon_request, "drf_echo_get", "app"))
        names = {spec.name for spec in build_tools(build_request(self.user), "app")}
        self.assertIn("drf_echo_get", names)
        self.assertIn("drf_user_list", names)

    def test_generic_api_view_reuses_get_object_and_serializer(self):
        result = self._execute("drf_generic_get", {"pk": self.other.pk})
        self.assertTrue(result.ok, result.payload)
        self.assertEqual(result.payload["data"]["username"], "drf_other")

    def test_drf_method_serializer_builds_parameters_schema(self):
        spec = self._tool("drf_serializer_get")
        self.assertIn("q", spec.parameters["properties"])
        self.assertEqual(spec.parameters["properties"]["q"]["title"], "查询词")
        self.assertEqual(spec.parameters["required"], ["pk"])
        result = self._execute("drf_serializer_get", {"pk": 3, "q": "abc"})
        self.assertTrue(result.ok, result.payload)
        self.assertEqual(result.payload["data"], {"pk": 3, "q": "abc"})

    def test_api_view_handle_exception_is_reused(self):
        result = self._execute("drf_conflict_post", {})
        self.assertFalse(result.ok)
        self.assertEqual(result.payload["error"]["code"], "http_error")
        self.assertEqual(result.payload["error"]["status"], 409)
        self.assertIn("业务状态冲突", result.payload["error"]["message"])

    def test_path_parameters_have_user_facing_titles_not_raw_pk(self):
        from ai_assistant.core.registry import parameter_fields

        for name in (
            "drf_user_retrieve",
            "drf_user_partial_update",
            "drf_user_destroy",
            "drf_user_deactivate",
        ):
            schema = self._tool(name).parameters
            self.assertEqual(schema["properties"]["pk"]["title"], "用户编号", name)
            self.assertNotIn("pk", [field["label"] for field in parameter_fields(self._tool(name))])

        fields = {field["key"]: field for field in parameter_fields(self._tool("drf_user_destroy"))}
        self.assertEqual(fields["pk"]["label"], "用户编号")
        self.assertEqual(self._tool("drf_serializer_get").parameters["properties"]["pk"]["title"], "记录编号")
        self.assertEqual(self._tool("drf_target_post").parameters["properties"]["pk"]["title"], "用户编号")

    def test_action_context_shows_target_record_and_readable_fields(self):
        from ai_assistant.core.registry import action_context

        User.objects.filter(pk=self.other.pk).update(first_name="Other")
        spec = self._tool("drf_target_post")
        context = action_context(spec, self.user, {"pk": self.other.pk})
        self.assertIsNotNone(context)
        self.assertEqual(context["title"], f"用户 #{self.other.pk}")
        self.assertEqual(context["subtitle"], "drf_other")
        fields = {field["key"]: field for field in context["fields"]}
        self.assertEqual(fields["username"]["label"], "用户名")
        self.assertEqual(fields["username"]["value"], "drf_other")
        self.assertEqual(fields["first_name"]["label"], "名字")
        self.assertEqual(fields["first_name"]["value"], "Other")

    def test_model_viewset_generates_crud_and_reuses_serializer_schema(self):
        names = {spec.name for spec in build_tools(build_request(self.user), "app")}
        for name in (
            "drf_user_list", "drf_user_retrieve", "drf_user_create",
            "drf_user_update", "drf_user_partial_update", "drf_user_destroy",
        ):
            self.assertIn(name, names)
        create_params = self._tool("drf_user_create").parameters
        self.assertIn("username", create_params["properties"])
        self.assertIn("username", create_params["required"])
        self.assertTrue(self._tool("drf_user_update").confirm)
        self.assertTrue(self._tool("drf_user_destroy").confirm)

    def test_model_viewset_list_search_and_retrieve(self):
        listed = self._execute("drf_user_list", {"search": "drf_other"})
        self.assertTrue(listed.ok, listed.payload)
        rows = listed.payload["data"]
        self.assertEqual([row["username"] for row in rows], ["drf_other"])

        got = self._execute("drf_user_retrieve", {"pk": self.other.pk})
        self.assertTrue(got.ok, got.payload)
        self.assertEqual(got.payload["data"]["username"], "drf_other")

    def test_model_viewset_update_and_custom_action_execute(self):
        updated = self._execute(
            "drf_user_partial_update",
            {"pk": self.user.pk, "first_name": "Changed"},
        )
        self.assertTrue(updated.ok, updated.payload)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Changed")

        deactivated = self._execute("drf_user_deactivate", {"pk": self.other.pk})
        self.assertTrue(deactivated.ok, deactivated.payload)
        self.other.refresh_from_db()
        self.assertFalse(self.other.is_active)
        self.assertEqual(self._tool("drf_user_deactivate").kind, ToolKind.ACTION)

    def test_object_permission_is_checked_when_get_object_runs(self):
        own = self._execute("drf_self_retrieve", {"pk": self.user.pk})
        self.assertTrue(own.ok, own.payload)
        other = self._execute("drf_self_retrieve", {"pk": self.other.pk})
        self.assertFalse(other.ok)
        self.assertEqual(other.payload["error"]["code"], "permission_denied")

    def test_standard_drf_write_has_action_guard_that_detects_target_change(self):
        spec = self._tool("drf_user_update")
        self.assertIsNotNone(spec.guard)
        args = {"pk": self.other.pk, "username": self.other.username, "first_name": "A", "is_active": True}
        ctx = ToolContext(
            request=build_request(self.user),
            user=self.user,
            args=dict(args),
            conversation_id=None,
        )
        baseline = spec.guard.snapshot(ctx, dict(args))
        self.assertIsNotNone(baseline)
        User.objects.filter(pk=self.other.pk).update(first_name="B")
        recheck = spec.guard.recheck(ctx, dict(args), baseline)
        self.assertTrue(recheck.changed)
        self.assertTrue(recheck.can_rebase)
        self.assertIn("名字", recheck.message)

    def test_http_method_names_limits_generated_tools(self):
        names = {spec.name for spec in build_tools(build_request(self.user), "app") if spec.name.startswith("drf_getonly")}
        self.assertEqual(names, {"drf_getonly_list", "drf_getonly_retrieve"})

    def test_ai_tool_method_does_not_eagerly_register_broken_standalone_tool(self):
        from ai_assistant.core.toolbox import all_registered

        names = {spec.name for spec in all_registered()}
        self.assertNotIn("deactivate", names)
        self.assertNotIn("get", names)
