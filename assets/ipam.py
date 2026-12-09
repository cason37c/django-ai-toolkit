"""IP 计算的纯函数，不碰数据库，方便单测。"""
from __future__ import annotations

import ipaddress

from django.core.exceptions import ValidationError


def parse_network(cidr: str):
    """把 "10.0.20.0/24" 解析成 network 对象；主机位会被抹平。"""
    try:
        return ipaddress.ip_network(str(cidr).strip(), strict=False)
    except ValueError as exc:
        raise ValidationError(f"不是合法的网段：{cidr}") from exc


def normalize_cidr(cidr: str) -> str:
    return str(parse_network(cidr))


def usable_host_count(net) -> int:
    """可用主机数。/31 点对点两个都可用，/32 就一个。"""
    if net.prefixlen >= 31:
        return net.num_addresses
    return max(net.num_addresses - 2, 0)


def next_free(cidr: str, taken: set[int], gateway: str | None = None) -> str | None:
    """第一个未被占用的可用地址。"""
    net = parse_network(cidr)
    occupied = set(taken)
    if gateway:
        try:
            occupied.add(int(ipaddress.ip_address(gateway)))
        except ValueError:
            pass

    for host in net.hosts():
        if int(host) in occupied:
            continue
        return str(host)
    return None


def split_subnet(cidr: str, new_prefix: int) -> list[str]:
    """把一个网段切成若干子网，返回 CIDR 列表。"""
    net = parse_network(cidr)
    if new_prefix <= net.prefixlen:
        raise ValidationError(f"新的掩码 /{new_prefix} 必须比原网段 /{net.prefixlen} 更长")
    if new_prefix > net.max_prefixlen:
        raise ValidationError(f"掩码 /{new_prefix} 超出范围")
    return [str(sub) for sub in net.subnets(new_prefix=new_prefix)]


def address_in_network(address: str, cidr: str) -> bool:
    try:
        return ipaddress.ip_address(address) in parse_network(cidr)
    except ValueError:
        return False


def is_network_or_broadcast(address: str, cidr: str) -> bool:
    net = parse_network(cidr)
    ip = ipaddress.ip_address(address)
    if ip.version != net.version:
        return True
    if net.prefixlen >= 31:
        return False
    return ip == net.network_address or ip == net.broadcast_address


def ip_to_int(address: str) -> int:
    return int(ipaddress.ip_address(address))
