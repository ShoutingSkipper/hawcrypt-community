"""Target rules for the single-endpoint scan.

One host (name or IP address) and one port per scan. The host is resolved once, every answer is
checked, and the connection is pinned to the checked address, so a DNS answer that changes between
check and connect cannot redirect the scan.

In local mode (your own machine) private and loopback addresses are allowed, because the point is
to check devices and services on your network. Cloud metadata endpoints, multicast, broadcast and
unspecified addresses are always refused.
"""

from __future__ import annotations

import ipaddress
import re
import socket

from ..config import settings

HOSTNAME = re.compile(r"^(?=.{1,253}$)(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.(?!-)[A-Za-z0-9-]{1,63}(?<!-))*$")
PUBLIC_PORTS = {22, 443, 465, 636, 853, 993, 995, 2222, 8443, 9443}
METADATA_IPS = {ipaddress.ip_address("169.254.169.254"), ipaddress.ip_address("fd00:ec2::254"),
                ipaddress.ip_address("100.100.100.200")}


class TargetRejected(ValueError):
    pass


def parse_host(target: str) -> str:
    """A hostname or an IP literal; never a URL, path, list or range."""
    host = target.strip().lower().rstrip(".")
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass
    if not HOSTNAME.match(host):
        raise TargetRejected(f"Enter one hostname or IP address, not {target!r}")
    return host


def check_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> None:
    if ip.version == 6:
        inner = ip.ipv4_mapped or (ipaddress.ip_address(int(ip) & 0xFFFFFFFF)
                                   if ip in ipaddress.ip_network("64:ff9b::/96") else None)
        if inner is not None:
            check_ip(inner)
    if ip in METADATA_IPS or (ip.version == 4 and ip in ipaddress.ip_network("169.254.0.0/16")):
        raise TargetRejected("Link-local and cloud metadata addresses are never scanned")
    if ip.is_multicast or ip.is_unspecified or ip.is_reserved or str(ip) == "255.255.255.255":
        raise TargetRejected(f"{ip} is not a scannable host address")
    if not settings.allow_private_targets and not ip.is_global:
        raise TargetRejected(f"{ip} is not a public address")


def resolve_and_validate(target: str, port: int) -> str:
    """Return the one validated IP address to connect to."""
    if not 1 <= port <= 65535:
        raise TargetRejected("Port must be between 1 and 65535")
    if not settings.allow_private_targets and port not in PUBLIC_PORTS:
        raise TargetRejected(f"Port {port} is not allowed on a public deployment")
    host = parse_host(target)
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise TargetRejected(f"Cannot resolve {host}: {exc}") from exc
    addresses = []
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        check_ip(ip)  # every answer must pass
        addresses.append(ip)
    if not addresses:
        raise TargetRejected(f"No addresses for {host}")
    v4 = [a for a in addresses if a.version == 4]
    return str((v4 or addresses)[0])
