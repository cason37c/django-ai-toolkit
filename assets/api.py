"""资产管理 REST 接口，供业务 SPA 使用。

业务逻辑全部在 services.py，这里只做参数解析、鉴权和错误码映射。
"""
from __future__ import annotations

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from . import services
from .services import ServiceError

STATUS_BY_CODE = {
    "not_found": 404,
    "permission_denied": 403,
    "exhausted": 409,
    "invalid_cidr": 400,
    "invalid": 400,
    "too_many": 400,
    "allocate_failed": 409,
    "in_use": 409,
}


class AssetView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def handle(self, func, **kwargs):
        try:
            return Response(func(self.request.user, **kwargs))
        except ServiceError as exc:
            return Response(exc.payload(), status=STATUS_BY_CODE.get(exc.code, 400))


class MeView(AssetView):
    def get(self, request):
        return Response({"ok": True, "data": services.user_capabilities(request.user)})


class ZoneListView(AssetView):
    def get(self, request):
        return self.handle(services.zone_summary, keyword=request.query_params.get("q", ""))

    def post(self, request):
        return self.handle(
            services.create_zone,
            name=request.data.get("name", ""),
            code=request.data.get("code", ""),
            kind=request.data.get("kind", "physical"),
            description=request.data.get("description", ""),
        )


class SubnetListView(AssetView):
    def get(self, request):
        zone_id = request.query_params.get("zone")
        return self.handle(
            services.list_subnets,
            zone_id=int(zone_id) if zone_id else None,
            keyword=request.query_params.get("q", ""),
        )

    def post(self, request):
        return self.handle(
            services.create_subnet,
            zone_id=int(request.data.get("zone_id") or 0),
            cidr=request.data.get("cidr", ""),
            gateway=request.data.get("gateway", ""),
            vlan_id=request.data.get("vlan_id"),
            purpose=request.data.get("purpose", ""),
            description=request.data.get("description", ""),
        )


class SubnetUtilizationView(AssetView):
    def get(self, request, pk: int):
        return self.handle(services.subnet_utilization, subnet_id=pk)


class SubnetPlanView(AssetView):
    def get(self, request):
        cidr = request.query_params.get("cidr", "")
        prefix = request.query_params.get("prefix", "")
        if not cidr or not prefix.isdigit():
            return Response(
                {"ok": False, "error": {"code": "bad_request", "message": "需要 cidr 与 prefix 参数"}},
                status=400,
            )
        return self.handle(services.plan_subnets, cidr=cidr, new_prefix=int(prefix))


class SubnetAllocateView(AssetView):
    def post(self, request, pk: int):
        return self.handle(
            services.allocate,
            subnet_id=pk,
            hostname=request.data.get("hostname", ""),
            note=request.data.get("note", ""),
        )


class SubnetDetailView(AssetView):
    def patch(self, request, pk: int):
        payload = request.data
        return self.handle(
            services.update_subnet,
            subnet_id=pk,
            cidr=payload.get("cidr"),
            gateway=payload.get("gateway"),
            vlan_id=payload.get("vlan_id"),
            purpose=payload.get("purpose"),
            description=payload.get("description"),
        )

    def delete(self, request, pk: int):
        return self.handle(services.delete_subnet, subnet_id=pk)


class SubnetReserveView(AssetView):
    def post(self, request, pk: int):
        return self.handle(
            services.reserve,
            subnet_id=pk,
            address=request.data.get("address", ""),
            hostname=request.data.get("hostname", ""),
            note=request.data.get("note", ""),
        )


class SubnetImportView(AssetView):
    def post(self, request, pk: int):
        return self.handle(
            services.import_ips, subnet_id=pk, csv_text=request.data.get("csv", "")
        )


class HistoryView(AssetView):
    def get(self, request):
        return self.handle(
            services.list_history,
            address=request.query_params.get("address", ""),
            limit=request.query_params.get("limit", 50),
        )


class IPListView(AssetView):
    def get(self, request):
        subnet_id = request.query_params.get("subnet")
        zone_id = request.query_params.get("zone")
        return self.handle(
            services.list_ips,
            subnet_id=int(subnet_id) if subnet_id else None,
            zone_id=int(zone_id) if zone_id else None,
            status=request.query_params.get("status", ""),
            keyword=request.query_params.get("q", ""),
            page=request.query_params.get("page", 1),
            page_size=request.query_params.get("page_size", 20),
        )


class IPLocateView(AssetView):
    def get(self, request):
        address = request.query_params.get("address", "")
        if not address:
            return Response(
                {"ok": False, "error": {"code": "bad_request", "message": "需要 address 参数"}},
                status=400,
            )
        return self.handle(services.locate, address=address)


class IPReleaseView(AssetView):
    def post(self, request, pk: int):
        return self.handle(services.release, ip_id=pk)
