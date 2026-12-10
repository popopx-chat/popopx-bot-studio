"""最小 mDNS 查询器：发现局域网里的 ``_popopx._tcp.local`` 节点。

mac-node 当前版本**不广播** Bonjour 记录（源码里没有任何 NetService/NWBrowser），
因此真实发现处于 BLOCKED：这里的报文编解码与聚合有固定字节级测试，``discover()``
也保留为可选路径，但它只返回候选，连接前仍要求操作员钉扎节点公钥。
"""

from __future__ import annotations

import ipaddress
import socket
import struct
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

MDNS_GROUP = "224.0.0.251"
MDNS_PORT = 5353
PAP_SERVICE = "_popopx._tcp.local"
MAX_MESSAGE_BYTES = 9000
MAX_NAME_JUMPS = 16


class DnsError(ValueError):
    """报文越界/压缩环/标签非法。"""


def encode_name(name: str) -> bytes:
    trimmed = name.rstrip(".")
    if not trimmed:
        return b"\x00"
    out = bytearray()
    for label in trimmed.split("."):
        raw = label.encode("utf-8")
        if not raw or len(raw) > 63:
            raise DnsError(f"非法 DNS 标签：{label!r}")
        out.append(len(raw))
        out += raw
    out.append(0)
    if len(out) > 255:
        raise DnsError("DNS 名称超过 255 字节")
    return bytes(out)


def build_query(service: str = PAP_SERVICE, qtype: int = 12, txid: int = 0) -> bytes:
    """qtype 12=PTR, 16=TXT, 33=SRV, 1=A, 28=AAAA。"""
    header = struct.pack(">HHHHHH", txid & 0xFFFF, 0, 1, 0, 0, 0)
    question = encode_name(service) + struct.pack(">HH", qtype, 1)
    return header + question


def _decode_name(data: bytes, offset: int) -> Tuple[str, int]:
    labels: List[str] = []
    jumps = 0
    cursor = offset
    end = offset
    while True:
        if cursor >= len(data):
            raise DnsError("名称越界")
        length = data[cursor]
        if length == 0:
            cursor += 1
            if jumps == 0:
                end = cursor
            break
        if length & 0xC0 == 0xC0:
            if cursor + 1 >= len(data):
                raise DnsError("压缩指针越界")
            pointer = ((length & 0x3F) << 8) | data[cursor + 1]
            if jumps == 0:
                end = cursor + 2
            jumps += 1
            if jumps > MAX_NAME_JUMPS:
                raise DnsError("压缩指针成环")
            if pointer >= len(data):
                raise DnsError("压缩指针越界")
            cursor = pointer
            continue
        cursor += 1
        if cursor + length > len(data):
            raise DnsError("标签越界")
        labels.append(data[cursor : cursor + length].decode("utf-8", "replace"))
        cursor += length
        if jumps == 0:
            end = cursor
    return ".".join(labels), end


@dataclass
class DnsRecord:
    name: str
    rtype: int
    ttl: int
    value: object  # str | tuple(priority, weight, port, target) | dict | str(ip)


def parse_message(data: bytes) -> List[DnsRecord]:
    if len(data) < 12:
        raise DnsError("报文短于 DNS 头")
    _, _, qdcount, ancount, _, _ = struct.unpack(">HHHHHH", data[:12])
    cursor = 12
    for _ in range(qdcount):
        _, cursor = _decode_name(data, cursor)
        cursor += 4
        if cursor > len(data):
            raise DnsError("问题段越界")
    records: List[DnsRecord] = []
    for _ in range(ancount):
        name, cursor = _decode_name(data, cursor)
        if cursor + 10 > len(data):
            raise DnsError("资源记录头越界")
        rtype, rclass, ttl, rdlength = struct.unpack(">HHIH", data[cursor : cursor + 10])
        cursor += 10
        if cursor + rdlength > len(data):
            raise DnsError("rdata 越界")
        rstart = cursor
        if rtype == 12:
            target, _ = _decode_name(data, rstart)
            value: object = target
        elif rtype == 33:
            if rdlength < 6:
                raise DnsError("SRV 过短")
            priority, weight, port = struct.unpack(">HHH", data[rstart : rstart + 6])
            target, _ = _decode_name(data, rstart + 6)
            value = (priority, weight, port, target)
        elif rtype == 16:
            entries: Dict[str, str] = {}
            pos = rstart
            while pos < rstart + rdlength:
                size = data[pos]
                pos += 1
                chunk = data[pos : pos + size].decode("utf-8", "replace")
                pos += size
                key, _, val = chunk.partition("=")
                entries[key] = val
            value = entries
        elif rtype == 1 and rdlength == 4:
            value = ".".join(str(part) for part in data[rstart : rstart + 4])
        elif rtype == 28 and rdlength == 16:
            value = str(ipaddress.IPv6Address(data[rstart : rstart + 16]))
        else:
            value = data[rstart : rstart + rdlength]
        records.append(DnsRecord(name=name, rtype=rtype, ttl=ttl, value=value))
        cursor = rstart + rdlength
    return records


@dataclass
class PapNodeCandidate:
    instance: str
    host: str = ""
    port: int = 0
    addresses: List[str] = field(default_factory=list)
    txt: Dict[str, str] = field(default_factory=dict)

    @property
    def node_id(self) -> str:
        return str(self.txt.get("node_id") or self.instance.split(".")[0])

    @property
    def public_key(self) -> str:
        return str(self.txt.get("pubkey") or self.txt.get("node_key") or "")

    def base_url(self) -> str:
        """只给回环或私网字面量；主机名（.local）不直接用于请求。"""
        host = ""
        for candidate in [*self.addresses, self.host]:
            try:
                parsed = ipaddress.ip_address(candidate)
            except ValueError:
                continue
            if parsed.is_loopback or (parsed.is_private and not parsed.is_link_local):
                host = candidate
                break
        if not host or not self.port:
            return ""
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        return f"http://{host}:{self.port}"


def aggregate(records: List[DnsRecord], service: str = PAP_SERVICE) -> List[PapNodeCandidate]:
    candidates: Dict[str, PapNodeCandidate] = {}
    srv: Dict[str, Tuple[int, int, int, str]] = {}
    targets: Dict[str, List[str]] = {}
    txt: Dict[str, Dict[str, str]] = {}
    for record in records:
        lower = record.name.lower()
        if record.rtype == 12 and isinstance(record.value, str) and lower == service.lower():
            instance = record.value
            candidates.setdefault(instance, PapNodeCandidate(instance=instance))
        elif record.rtype == 33 and isinstance(record.value, tuple):
            instance = record.name
            srv[instance] = record.value
            candidates.setdefault(instance, PapNodeCandidate(instance=instance))
        elif record.rtype == 16 and isinstance(record.value, dict):
            txt[record.name] = dict(record.value)
            candidates.setdefault(record.name, PapNodeCandidate(instance=record.name))
        elif record.rtype in (1, 28) and isinstance(record.value, str):
            targets.setdefault(lower, []).append(record.value.rstrip("."))
    for instance, candidate in candidates.items():
        if instance in srv:
            _, _, port, target = srv[instance]
            candidate.port = int(port)
            candidate.host = target.rstrip(".")
        if instance in txt:
            candidate.txt = txt[instance]
        host = candidate.host.lower().rstrip(".")
        for address in targets.get(host, []):
            try:
                parsed = ipaddress.ip_address(address)
            except ValueError:
                continue
            if parsed.version == 6 and parsed.is_link_local:
                continue
            if address not in candidate.addresses:
                candidate.addresses.append(address)
    return [item for item in candidates.values() if item.port > 0]


def discover(service: str = PAP_SERVICE, timeout: float = 2.0) -> List[PapNodeCandidate]:
    """发一次 mDNS 查询并收集应答；无应答返回空表（真实发现 BLOCKED）。"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("", MDNS_PORT))
        sock.setsockopt(
            socket.IPPROTO_IP,
            socket.IP_ADD_MEMBERSHIP,
            socket.inet_aton(MDNS_GROUP) + socket.inet_aton("0.0.0.0"),
        )
        sock.settimeout(min(max(timeout, 0.2), 5.0))
        sock.sendto(build_query(service), (MDNS_GROUP, MDNS_PORT))
        deadline = time.monotonic() + min(max(timeout, 0.2), 5.0)
        records: List[DnsRecord] = []
        while time.monotonic() < deadline:
            try:
                data, _ = sock.recvfrom(MAX_MESSAGE_BYTES)
            except socket.timeout:
                break
            try:
                records.extend(parse_message(data))
            except DnsError:
                continue
        return aggregate(records, service)
    finally:
        sock.close()


__all__ = (
    "DnsError",
    "DnsRecord",
    "PAP_SERVICE",
    "PapNodeCandidate",
    "aggregate",
    "build_query",
    "discover",
    "encode_name",
    "parse_message",
)
