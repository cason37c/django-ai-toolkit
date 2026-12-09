"""资产管理：IP 计算、模型校验、分配事务、AI 工具、REST 接口。"""
from __future__ import annotations

import json

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import Client, TestCase

from ai_assistant.core.executor import build_request, execute
from ai_assistant.core.providers import build_tools

from . import ipam, services
from .models import IpAddress, NetworkZone, Subnet

User = get_user_model()


class IpamTests(TestCase):
    def test_normalize(self):
        self.assertEqual(ipam.normalize_cidr("10.0.20.5/24"), "10.0.20.0/24")

    def test_invalid_cidr(self):
        with self.assertRaises(ValidationError):
            ipam.parse_network("10.0.0.0/33")

    def test_usable_hosts(self):
        self.assertEqual(ipam.usable_host_count(ipam.parse_network("10.0.0.0/24")), 254)
        self.assertEqual(ipam.usable_host_count(ipam.parse_network("10.0.0.0/31")), 2)
        self.assertEqual(ipam.usable_host_count(ipam.parse_network("10.0.0.1/32")), 1)

    def test_next_free_skips_used_and_gateway(self):
        taken = {ipam.ip_to_int("10.0.0.1")}
        address = ipam.next_free("10.0.0.0/24", taken, gateway="10.0.0.254")
        self.assertEqual(address, "10.0.0.2")

    def test_split(self):
        parts = ipam.split_subnet("10.0.30.0/24", 26)
        self.assertEqual(len(parts), 4)
        self.assertEqual(parts[0], "10.0.30.0/26")
        self.assertEqual(parts[-1], "10.0.30.192/26")

    def test_split_bad_prefix(self):
        with self.assertRaises(ValidationError):
            ipam.split_subnet("10.0.30.0/24", 24)


class SubnetModelTests(TestCase):
    def setUp(self):
        self.zone = NetworkZone.objects.create(name="南方中心", code="south")

    def test_cidr_normalized_and_usage(self):
        subnet = Subnet.objects.create(zone=self.zone, cidr="10.10.0.7/24")
        self.assertEqual(subnet.cidr, "10.10.0.0/24")
        self.assertEqual(subnet.utilization()["total"], 254)

    def test_gateway_outside(self):
        subnet = Subnet(zone=self.zone, cidr="10.10.0.0/24", gateway="10.99.0.1")
        with self.assertRaises(ValidationError):
            subnet.full_clean()

    def test_overlap_same_zone_rejected(self):
        Subnet.objects.create(zone=self.zone, cidr="10.10.0.0/24")
        subnet = Subnet(zone=self.zone, cidr="10.10.0.128/25")
        with self.assertRaises(ValidationError):
            subnet.full_clean()

    def test_overlap_across_zones_allowed(self):
        other = NetworkZone.objects.create(name="北方中心", code="north")
        Subnet.objects.create(zone=self.zone, cidr="10.10.0.0/24")
        subnet = Subnet(zone=other, cidr="10.10.0.0/24")
        subnet.full_clean()


class AllocationTests(TestCase):
    def setUp(self):
        self.zone = NetworkZone.objects.create(name="南方中心", code="south")
        self.subnet = Subnet.objects.create(
            zone=self.zone, cidr="10.20.0.0/24", gateway="10.20.0.254"
        )

    def test_allocate_picks_first_free(self):
        ip = self.subnet.allocate(hostname="printer-01")
        self.assertEqual(ip.address, "10.20.0.1")
        self.assertEqual(ip.hostname, "printer-01")
        self.assertIsNotNone(ip.allocated_at)

        second = self.subnet.allocate(hostname="printer-02")
        self.assertEqual(second.address, "10.20.0.2")

    def test_utilization_counts(self):
        self.subnet.allocate()
        self.subnet.allocate()
        info = self.subnet.utilization()
        self.assertEqual(info["used"], 2)
        self.assertEqual(info["free"], 252)
        self.assertAlmostEqual(info["percent"], 0.8, places=1)

    def test_exhausted(self):
        Subnet.objects.filter(pk=self.subnet.pk).update(cidr="10.30.0.0/30")
        self.subnet.refresh_from_db()
        self.subnet.allocate()
        self.subnet.allocate()
        with self.assertRaises(ValidationError):
            self.subnet.allocate()

    def test_address_outside_subnet_rejected(self):
        ip = IpAddress(subnet=self.subnet, address="10.99.0.1")
        with self.assertRaises(ValidationError):
            ip.full_clean()

    def test_network_address_rejected(self):
        ip = IpAddress(subnet=self.subnet, address="10.20.0.0")
        with self.assertRaises(ValidationError):
            ip.full_clean()

    def test_duplicate_address_rejected(self):
        IpAddress.objects.create(subnet=self.subnet, address="10.20.0.9")
        with self.assertRaises(Exception):
            IpAddress.objects.create(subnet=self.subnet, address="10.20.0.9")


class AssetToolTests(TestCase):
    """资产工具在两个面都可用；后台面额外还有用户/权限工具。"""

    def setUp(self):
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.app_specs = {s.name: s for s in build_tools(build_request(self.admin), "app")}
        self.admin_specs = {s.name: s for s in build_tools(build_request(self.admin), "admin")}
        self.zone = NetworkZone.objects.create(name="南方中心", code="south")
        self.subnet = Subnet.objects.create(
            zone=self.zone, cidr="10.20.0.0/24", gateway="10.20.0.254", purpose="服务器区"
        )

    def test_tools_registered_on_both_surfaces(self):
        expected = [
            "asset_zone_summary",
            "asset_subnet_list",
            "asset_subnet_utilization",
            "asset_subnet_plan",
            "asset_ip_list",
            "asset_ip_locate",
            "asset_ip_next_free",
            "asset_ip_allocate",
            "asset_ip_release",
            "asset_subnet_create",
            "asset_subnet_update",
            "asset_subnet_delete",
            "asset_zone_create",
        ]
        for name in expected:
            self.assertIn(name, self.app_specs)
            self.assertIn(name, self.admin_specs)

    def test_business_surface_has_no_admin_tools(self):
        # 业务端只拿业务工具，绝不能出现用户/权限工具
        self.assertFalse([n for n in self.app_specs if n.startswith("auth_")])

    def test_admin_surface_has_both(self):
        self.assertTrue([n for n in self.admin_specs if n.startswith("auth_")])
        self.assertTrue([n for n in self.admin_specs if n.startswith("asset_")])

    def test_no_asset_crud_in_admin(self):
        # 资产模型已从 admin 移除，不应再有自动生成的 CRUD 工具
        self.assertFalse([n for n in self.admin_specs if n.startswith("assets_")])

    def test_allocate_tool(self):
        result = execute(
            self.app_specs["asset_ip_allocate"],
            {"subnet_id": self.subnet.pk, "hostname": "printer-01"},
            self.admin,
        )
        self.assertTrue(result.ok, result.payload)
        self.assertEqual(result.payload["data"]["ip"], "10.20.0.1")
        self.assertTrue(IpAddress.objects.filter(address="10.20.0.1").exists())

    def test_next_free_tool(self):
        result = execute(
            self.app_specs["asset_ip_next_free"], {"subnet_id": self.subnet.pk}, self.admin
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.payload["data"]["next_free"], "10.20.0.1")

    def test_utilization_tool(self):
        self.subnet.allocate()
        result = execute(
            self.app_specs["asset_subnet_utilization"],
            {"subnet_id": self.subnet.pk},
            self.admin,
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.payload["data"]["used"], 1)
        self.assertEqual(result.payload["data"]["total"], 254)

    def test_release_tool(self):
        ip = self.subnet.allocate(hostname="temp")
        result = execute(self.app_specs["asset_ip_release"], {"ip_id": ip.pk}, self.admin)
        self.assertTrue(result.ok, result.payload)
        self.assertFalse(IpAddress.objects.filter(pk=ip.pk).exists())
        self.assertEqual(self.subnet.allocate().address, "10.20.0.1")

    def test_locate_tool(self):
        ip = self.subnet.allocate(hostname="printer-01")
        result = execute(
            self.app_specs["asset_ip_locate"], {"address": ip.address}, self.admin
        )
        self.assertTrue(result.payload["data"]["found"])
        self.assertEqual(result.payload["data"]["zone"], "南方中心")

    def test_subnet_list_tool(self):
        result = execute(self.app_specs["asset_subnet_list"], {"keyword": "服务器"}, self.admin)
        self.assertTrue(result.ok)
        self.assertEqual(result.payload["data"]["rows"][0]["id"], self.subnet.pk)

    def test_plan_tool(self):
        result = execute(
            self.app_specs["asset_subnet_plan"],
            {"cidr": "10.30.0.0/24", "new_prefix": 26},
            self.admin,
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.payload["data"]["count"], 4)

    def test_zone_summary_tool(self):
        self.subnet.allocate()
        result = execute(self.app_specs["asset_zone_summary"], {}, self.admin)
        self.assertTrue(result.ok)
        row = result.payload["data"]["rows"][0]
        self.assertEqual(row["zone"], "南方中心")
        self.assertEqual(row["used"], 1)

    def test_write_tools_hidden_from_unauthorized_user(self):
        viewer = User.objects.create_user("viewer", "v@example.com", "pwd-123456")
        names = {s.name for s in build_tools(build_request(viewer), "app")}
        self.assertIn("asset_ip_list", names)
        self.assertNotIn("asset_ip_allocate", names)
        self.assertNotIn("asset_ip_release", names)


class AssetApiTests(TestCase):
    def setUp(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        self.client = Client()
        self.user = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.token = str(RefreshToken.for_user(self.user).access_token)
        self.zone = NetworkZone.objects.create(name="南方中心", code="south")
        self.subnet = Subnet.objects.create(
            zone=self.zone, cidr="10.20.0.0/24", gateway="10.20.0.254"
        )
        self.auth = {"HTTP_AUTHORIZATION": f"Bearer {self.token}"}

    def test_requires_auth(self):
        self.assertEqual(self.client.get("/api/assets/zones/").status_code, 401)

    def test_zone_list(self):
        response = self.client.get("/api/assets/zones/", **self.auth)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["rows"][0]["zone"], "南方中心")

    def test_subnet_and_utilization(self):
        response = self.client.get("/api/assets/subnets/", **self.auth)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["count"], 1)

        response = self.client.get(
            f"/api/assets/subnets/{self.subnet.pk}/utilization/", **self.auth
        )
        self.assertEqual(response.json()["data"]["total"], 254)

    def test_allocate_and_release(self):
        response = self.client.post(
            f"/api/assets/subnets/{self.subnet.pk}/allocate/",
            data=json.dumps({"hostname": "printer-01"}),
            content_type="application/json",
            **self.auth,
        )
        self.assertEqual(response.status_code, 200, response.content)
        payload = response.json()["data"]
        self.assertEqual(payload["ip"], "10.20.0.1")

        response = self.client.post(
            f"/api/assets/ips/{payload['id']}/release/", **self.auth
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(IpAddress.objects.exists())

    def test_ip_list_and_locate(self):
        self.subnet.allocate(hostname="printer-01")
        response = self.client.get("/api/assets/ips/", **self.auth)
        self.assertEqual(response.json()["data"]["count"], 1)

        response = self.client.get(
            "/api/assets/ips/locate/?address=10.20.0.1", **self.auth
        )
        self.assertTrue(response.json()["data"]["found"])

    def test_plan_endpoint(self):
        response = self.client.get(
            "/api/assets/subnets/plan/?cidr=10.40.0.0/24&prefix=26", **self.auth
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["count"], 4)

    def test_service_permission_denied(self):
        # 应用层也会再判一次权限，不只依赖工具过滤
        self.assertFalse(services.can_allocate(None))


class TopologyApiTests(TestCase):
    """新建区域/子网，以及只读账号的越权拦截。"""

    def setUp(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        self.client = Client()
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.viewer = User.objects.create_user("viewer", "v@example.com", "pwd-123456")
        self.admin_auth = {
            "HTTP_AUTHORIZATION": f"Bearer {RefreshToken.for_user(self.admin).access_token}"
        }
        self.viewer_auth = {
            "HTTP_AUTHORIZATION": f"Bearer {RefreshToken.for_user(self.viewer).access_token}"
        }

    def _post(self, url, payload, auth):
        return self.client.post(
            url, data=json.dumps(payload), content_type="application/json", **auth
        )

    def test_me_reports_capabilities(self):
        response = self.client.get("/api/assets/me/", **self.admin_auth)
        data = response.json()["data"]
        self.assertTrue(data["can_allocate"])
        self.assertTrue(data["can_manage_subnet"])

        response = self.client.get("/api/assets/me/", **self.viewer_auth)
        data = response.json()["data"]
        self.assertFalse(data["can_allocate"])
        self.assertFalse(data["can_manage_zone"])

    def test_create_zone(self):
        response = self._post(
            "/api/assets/zones/",
            {"name": "华东中心", "code": "east", "kind": "logical"},
            self.admin_auth,
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(NetworkZone.objects.filter(code="east").exists())

    def test_create_zone_forbidden_for_viewer(self):
        response = self._post(
            "/api/assets/zones/", {"name": "华南", "code": "south2"}, self.viewer_auth
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(NetworkZone.objects.filter(code="south2").exists())

    def test_create_subnet(self):
        zone = NetworkZone.objects.create(name="南方中心", code="south")
        response = self._post(
            "/api/assets/subnets/",
            {"zone_id": zone.pk, "cidr": "10.20.3.0/24", "gateway": "10.20.3.254", "purpose": "办公网"},
            self.admin_auth,
        )
        self.assertEqual(response.status_code, 200, response.content)
        subnet = Subnet.objects.get(cidr="10.20.3.0/24")
        self.assertEqual(subnet.zone_id, zone.pk)

    def test_create_subnet_rejects_overlap(self):
        zone = NetworkZone.objects.create(name="南方中心", code="south")
        Subnet.objects.create(zone=zone, cidr="10.20.3.0/24")
        response = self._post(
            "/api/assets/subnets/",
            {"zone_id": zone.pk, "cidr": "10.20.3.128/25"},
            self.admin_auth,
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("重叠", response.json()["error"]["message"])

    def test_create_subnet_forbidden_for_viewer(self):
        zone = NetworkZone.objects.create(name="南方中心", code="south")
        response = self._post(
            "/api/assets/subnets/", {"zone_id": zone.pk, "cidr": "10.99.0.0/24"}, self.viewer_auth
        )
        self.assertEqual(response.status_code, 403)


class RoleCommandTests(TestCase):
    def test_setup_roles_creates_groups(self):
        from django.core.management import call_command

        call_command("setup_roles", verbosity=0)

        from django.contrib.auth.models import Group

        admin_group = Group.objects.get(name="网络管理员")
        viewer_group = Group.objects.get(name="网络只读")
        self.assertTrue(admin_group.permissions.filter(codename="change_ipaddress").exists())
        self.assertFalse(viewer_group.permissions.filter(codename="change_ipaddress").exists())
        self.assertTrue(viewer_group.permissions.filter(codename="view_ipaddress").exists())


class SubnetEditTests(TestCase):
    """子网编辑/删除与 IP 分页。"""

    def setUp(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        self.client = Client()
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.auth = {
            "HTTP_AUTHORIZATION": f"Bearer {RefreshToken.for_user(self.admin).access_token}"
        }
        self.zone = NetworkZone.objects.create(name="南方中心", code="south")
        self.subnet = Subnet.objects.create(
            zone=self.zone, cidr="10.20.0.0/24", gateway="10.20.0.254", purpose="办公网"
        )

    def test_update_subnet(self):
        response = self.client.patch(
            f"/api/assets/subnets/{self.subnet.pk}/",
            data=json.dumps({"purpose": "服务器区", "vlan_id": 130}),
            content_type="application/json",
            **self.auth,
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.subnet.refresh_from_db()
        self.assertEqual(self.subnet.purpose, "服务器区")
        self.assertEqual(self.subnet.vlan_id, 130)

    def test_update_subnet_rejects_overlap(self):
        Subnet.objects.create(zone=self.zone, cidr="10.20.1.0/24")
        response = self.client.patch(
            f"/api/assets/subnets/{self.subnet.pk}/",
            data=json.dumps({"cidr": "10.20.1.0/25", "gateway": ""}),
            content_type="application/json",
            **self.auth,
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("重叠", response.json()["error"]["message"])

    def test_delete_subnet(self):
        response = self.client.delete(f"/api/assets/subnets/{self.subnet.pk}/", **self.auth)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Subnet.objects.filter(pk=self.subnet.pk).exists())

    def test_delete_subnet_blocked_when_has_ips(self):
        self.subnet.allocate(hostname="keep")
        response = self.client.delete(f"/api/assets/subnets/{self.subnet.pk}/", **self.auth)
        self.assertEqual(response.status_code, 409)
        self.assertIn("请先回收", response.json()["error"]["message"])
        self.assertTrue(Subnet.objects.filter(pk=self.subnet.pk).exists())

    def test_ip_pagination(self):
        for _ in range(25):
            self.subnet.allocate()

        response = self.client.get(
            f"/api/assets/ips/?subnet={self.subnet.pk}&page=2&page_size=10", **self.auth
        )
        data = response.json()["data"]
        self.assertEqual(data["count"], 25)
        self.assertEqual(data["pages"], 3)
        self.assertEqual(data["page"], 2)
        self.assertEqual(len(data["rows"]), 10)

    def test_param_titles_are_chinese(self):
        spec = {s.name: s for s in build_tools(build_request(self.admin), "app")}[
            "asset_ip_allocate"
        ]
        props = spec.parameters["properties"]
        self.assertEqual(props["subnet_id"]["title"], "子网")
        self.assertEqual(props["hostname"]["title"], "主机名")


class SubnetToolTests(TestCase):
    """子网的建/改/删也要能通过 AI 工具触发。"""

    def setUp(self):
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.specs = {s.name: s for s in build_tools(build_request(self.admin), "app")}
        self.zone = NetworkZone.objects.create(name="南方中心", code="south")

    def test_create_subnet_via_tool(self):
        result = execute(
            self.specs["asset_subnet_create"],
            {"zone_id": self.zone.pk, "cidr": "10.77.0.0/24", "purpose": "测试"},
            self.admin,
        )
        self.assertTrue(result.ok, result.payload)
        self.assertTrue(Subnet.objects.filter(cidr="10.77.0.0/24").exists())

    def test_create_zone_via_tool(self):
        result = execute(
            self.specs["asset_zone_create"],
            {"name": "华东中心", "code": "east", "kind": "logical"},
            self.admin,
        )
        self.assertTrue(result.ok, result.payload)
        self.assertTrue(NetworkZone.objects.filter(code="east").exists())

    def test_update_subnet_via_tool(self):
        subnet = Subnet.objects.create(zone=self.zone, cidr="10.78.0.0/24")
        result = execute(
            self.specs["asset_subnet_update"],
            {"subnet_id": subnet.pk, "purpose": "服务器区"},
            self.admin,
        )
        self.assertTrue(result.ok, result.payload)
        subnet.refresh_from_db()
        self.assertEqual(subnet.purpose, "服务器区")

    def test_delete_subnet_via_tool(self):
        subnet = Subnet.objects.create(zone=self.zone, cidr="10.79.0.0/24")
        result = execute(
            self.specs["asset_subnet_delete"], {"subnet_id": subnet.pk}, self.admin
        )
        self.assertTrue(result.ok, result.payload)
        self.assertFalse(Subnet.objects.filter(pk=subnet.pk).exists())

    def test_delete_subnet_via_tool_blocked(self):
        subnet = Subnet.objects.create(zone=self.zone, cidr="10.80.0.0/24")
        subnet.allocate(hostname="keep")
        result = execute(
            self.specs["asset_subnet_delete"], {"subnet_id": subnet.pk}, self.admin
        )
        self.assertFalse(result.ok)
        self.assertIn("请先回收", result.payload["error"]["message"])


class HistoryAndReserveTests(TestCase):
    """IP 变更流水与保留地址。"""

    def setUp(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        self.client = Client()
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.auth = {
            "HTTP_AUTHORIZATION": f"Bearer {RefreshToken.for_user(self.admin).access_token}"
        }
        self.zone = NetworkZone.objects.create(name="南方中心", code="south")
        self.subnet = Subnet.objects.create(
            zone=self.zone, cidr="10.20.0.0/24", gateway="10.20.0.254"
        )

    def test_allocate_writes_history(self):
        from assets.models import IPHistory

        ip = self.subnet.allocate(hostname="app-01")
        record = IPHistory.objects.filter(address=ip.address).first()
        self.assertIsNotNone(record)
        self.assertEqual(record.action, "allocate")
        self.assertEqual(record.hostname, "app-01")
        self.assertEqual(record.subnet_cidr, "10.20.0.0/24")

    def test_release_keeps_history_after_row_deleted(self):
        from assets.models import IPHistory

        ip = self.subnet.allocate(hostname="temp")
        address = ip.address
        services.release(self.admin, ip.pk)
        self.assertFalse(IpAddress.objects.filter(pk=ip.pk).exists())
        actions = list(IPHistory.objects.filter(address=address).values_list("action", flat=True))
        self.assertIn("allocate", actions)
        self.assertIn("release", actions)

    def test_reserve_marks_status_and_blocks_allocation(self):
        result = services.reserve(self.admin, self.subnet.pk, "10.20.0.5", hostname="VIP")
        self.assertTrue(result["ok"])
        ip = IpAddress.objects.get(subnet=self.subnet, address="10.20.0.5")
        self.assertEqual(ip.status, "reserved")
        # 保留地址不会被自动分配
        for _ in range(4):
            self.subnet.allocate()
        addresses = set(IpAddress.objects.values_list("address", flat=True))
        self.assertNotIn("10.20.0.6", addresses)
        self.assertIn("10.20.0.1", addresses)

    def test_reserve_conflict(self):
        self.subnet.allocate()
        with self.assertRaises(services.ServiceError):
            services.reserve(self.admin, self.subnet.pk, "10.20.0.1")

    def test_history_api(self):
        ip = self.subnet.allocate(hostname="app-01")
        services.release(self.admin, ip.pk)

        response = self.client.get("/api/assets/history/", **self.auth)
        self.assertEqual(response.status_code, 200)
        rows = response.json()["data"]["rows"]
        self.assertGreaterEqual(len(rows), 2)
        self.assertEqual(rows[0]["action_code"], "release")

    def test_reserve_api(self):
        response = self.client.post(
            f"/api/assets/subnets/{self.subnet.pk}/reserve/",
            data=json.dumps({"address": "10.20.0.9", "hostname": "网闸"}),
            content_type="application/json",
            **self.auth,
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["data"]["status"], "保留")


class ImportTests(TestCase):
    """CSV 批量导入。"""

    CSV = """地址,主机名,备注
10.20.0.10,app-10,业务应用
10.20.0.11,app-11,
10.20.0.12,,备用
"""

    def setUp(self):
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.zone = NetworkZone.objects.create(name="南方中心", code="south")
        self.subnet = Subnet.objects.create(
            zone=self.zone, cidr="10.20.0.0/24", gateway="10.20.0.254"
        )

    def test_import_creates_ips_and_history(self):
        from assets.models import IPHistory

        result = services.import_ips(self.admin, self.subnet.pk, self.CSV)
        self.assertEqual(result["data"]["imported"], 3)
        self.assertEqual(result["data"]["skipped"], [])
        self.assertEqual(IpAddress.objects.filter(subnet=self.subnet).count(), 3)
        self.assertEqual(IPHistory.objects.filter(action="allocate").count(), 3)

    def test_import_skips_duplicate_and_invalid(self):
        IpAddress.objects.create(subnet=self.subnet, address="10.20.0.10")
        csv = "10.20.0.10,dup\n10.99.0.5,out\nnot-an-ip,bad\n10.20.0.20,ok\n"
        result = services.import_ips(self.admin, self.subnet.pk, csv)
        self.assertEqual(result["data"]["imported"], 1)
        reasons = [item["address"] for item in result["data"]["skipped"]]
        self.assertIn("10.20.0.10", reasons)
        self.assertIn("10.99.0.5", reasons)

    def test_import_requires_permission(self):
        viewer = User.objects.create_user("viewer", "v@example.com", "pwd-123456")
        with self.assertRaises(services.ServiceError):
            services.import_ips(viewer, self.subnet.pk, self.CSV)

    def test_import_api(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        client = Client()
        token = str(RefreshToken.for_user(self.admin).access_token)
        response = client.post(
            f"/api/assets/subnets/{self.subnet.pk}/import/",
            data=json.dumps({"csv": self.CSV}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["data"]["imported"], 3)


class ZoneFilterTests(TestCase):
    """IP 列表要能按区域过滤。"""

    def setUp(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        self.client = Client()
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.auth = {
            "HTTP_AUTHORIZATION": f"Bearer {RefreshToken.for_user(self.admin).access_token}"
        }
        self.south = NetworkZone.objects.create(name="南方中心", code="south")
        self.north = NetworkZone.objects.create(name="北方中心", code="north")
        self.south_subnet = Subnet.objects.create(zone=self.south, cidr="10.10.0.0/24")
        self.north_subnet = Subnet.objects.create(zone=self.north, cidr="10.20.0.0/24")
        self.south_subnet.allocate(hostname="south-1")
        self.north_subnet.allocate(hostname="north-1")

    def test_filter_by_zone(self):
        response = self.client.get(
            f"/api/assets/ips/?zone={self.south.pk}", **self.auth
        )
        data = response.json()["data"]
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["rows"][0]["hostname"], "south-1")

    def test_filter_by_subnet_still_works(self):
        response = self.client.get(
            f"/api/assets/ips/?subnet={self.north_subnet.pk}", **self.auth
        )
        self.assertEqual(response.json()["data"]["rows"][0]["hostname"], "north-1")
