#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""订阅瘦身：并发真测速（TCP 连接延迟），只保留最快的 N 条节点。

纯标准库，无需 pip 依赖，可直接跑在 GitHub Actions (Ubuntu) 上。
输入是原仓库真测活后的 sub.txt（base64 分享链接），输出是精简后的 base64 订阅。

用法：
    python 脚本/filter_top.py result/sub.txt -o 订阅/sub-top.txt -n 30 --workers 120 --timeout 3
"""
from __future__ import annotations

import argparse
import base64
import binascii
import concurrent.futures
import json
import re
import socket
import sys
import time
from pathlib import Path
from urllib.parse import unquote

SCHEMES = (
    "vless://", "vmess://", "ss://", "ssr://", "trojan://",
    "hysteria2://", "hysteria://", "tuic://", "anytls://",
    "http://", "socks5://",
)
SCHEME_RE = re.compile(r"^(?:%s)" % "|".join(re.escape(s) for s in SCHEMES), re.I)
# UDP-only 协议：TCP 连接测不出真实质量，默认跳过（可在 --include-udp 打开保守保留）
UDP_SCHEMES = ("hysteria2://", "hysteria://", "tuic://")


def decode_subscription(text: str) -> str:
    """把 base64 订阅解码成明文链接列表；如果本来就是明文则原样返回。"""
    text = text.strip()
    if not text:
        return ""
    first = text.splitlines()[0].strip()
    if SCHEME_RE.match(first):
        return text
    compact = re.sub(r"\s+", "", text)
    try:
        padded = compact + "=" * ((4 - len(compact) % 4) % 4)
        decoded = base64.b64decode(padded, validate=True).decode("utf-8", errors="replace")
    except (binascii.Error, ValueError):
        return text
    return decoded if SCHEME_RE.match(decoded.splitlines()[0].strip()) else text


def parse_endpoint(line: str):
    """从一条分享链接中提取 (host, port, scheme)。解析失败返回 None。"""
    low = line.lower()
    scheme = next((s for s in SCHEMES if low.startswith(s)), None)
    if not scheme:
        return None
    body = line[len(scheme):]

    # vmess:// = base64(json)
    if scheme == "vmess://":
        try:
            padded = body + "=" * ((4 - len(body) % 4) % 4)
            obj = json.loads(base64.b64decode(padded).decode("utf-8", errors="replace"))
            host, port = str(obj.get("add", "")), int(obj.get("port", 0))
            return (host, port, scheme) if host and port else None
        except Exception:
            return None

    # ssr:// = base64(host:port:protocol:method:obfs:password/...)
    if scheme == "ssr://":
        try:
            padded = body + "=" * ((4 - len(body) % 4) % 4)
            dec = base64.urlsafe_b64decode(padded).decode("utf-8", errors="replace")
            parts = dec.split(":")
            host, port = parts[0], int(parts[1])
            return (host, port, scheme) if host and port else None
        except Exception:
            return None

    # 其余协议：userinfo@host:port?... 或 host:port?...
    hostport = body.split("#", 1)[0].split("?", 1)[0]
    if "@" in hostport:
        hostport = hostport.rsplit("@", 1)[1]
    hostport = hostport.strip("/")
    if ":" not in hostport:
        return None
    # IPv6 形如 [::1]:443
    if hostport.startswith("["):
        m = re.match(r"\[([^\]]+)\]:(\d+)", hostport)
        if not m:
            return None
        host, port = m.group(1), int(m.group(2))
    else:
        host, port = hostport.rsplit(":", 1)
        if not port.isdigit():
            return None
        port = int(port)
    return (host, port, scheme) if host and 0 < port < 65536 else None


def probe(idx_line, timeout: float, include_udp: bool):
    """测一条节点的 TCP 连接延迟，返回 (idx, latency_ms or None)。"""
    idx, line = idx_line
    ep = parse_endpoint(line)
    if not ep:
        return (idx, None)
    host, port, scheme = ep
    if scheme in UDP_SCHEMES and not include_udp:
        return (idx, None)
    try:
        t0 = time.perf_counter()
        with socket.create_connection((host, port), timeout=timeout):
            pass
        return (idx, (time.perf_counter() - t0) * 1000.0)
    except OSError:
        return (idx, None)


def main() -> int:
    ap = argparse.ArgumentParser(description="订阅真测速瘦身，只留最快 N 条")
    ap.add_argument("input", help="输入订阅文件（base64 或明文）")
    ap.add_argument("-o", "--output", default="订阅/sub-top.txt", help="输出 base64 订阅路径")
    ap.add_argument("-n", "--top", type=int, default=30, help="保留节点条数（默认 30）")
    ap.add_argument("--workers", type=int, default=120, help="并发线程数（默认 120）")
    ap.add_argument("--timeout", type=float, default=3.0, help="单节点超时秒数（默认 3）")
    ap.add_argument("--include-udp", action="store_true", help="是否把 UDP 协议节点也纳入测速")
    ap.add_argument("--plain-out", default="", help="可选：另存一份明文节点列表，便于检查")
    args = ap.parse_args()

    src = Path(args.input)
    if not src.exists():
        print(f"失败：找不到输入文件 {src}", file=sys.stderr)
        return 1

    raw = src.read_text(encoding="utf-8", errors="replace")
    decoded = decode_subscription(raw)
    lines = [ln.strip() for ln in decoded.splitlines() if ln.strip() and SCHEME_RE.match(ln.strip())]
    total = len(lines)
    print(f"[1/3] 读入节点：{total} 条", flush=True)
    if total == 0:
        print("失败：没有可解析的节点", file=sys.stderr)
        return 1

    print(f"[2/3] 并发测速（线程 {args.workers}，超时 {args.timeout}s）…", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(lambda x: probe(x, args.timeout, args.include_udp), enumerate(lines)))

    ranked = sorted(((idx, lat) for idx, lat in results if lat is not None), key=lambda x: x[1])
    print(f"      测速成功：{len(ranked)} 条，失败/跳过：{total - len(ranked)} 条", flush=True)
    if len(ranked) < args.top:
        print(f"警告：存活节点不足 {args.top} 条，实际保留 {len(ranked)} 条", flush=True)

    keep = ranked[: args.top]
    kept_lines = [lines[idx] for idx, _ in keep]
    if not kept_lines:
        print("失败：无可用节点，未覆盖已有订阅", file=sys.stderr)
        return 1

    out_b64 = base64.b64encode("\n".join(kept_lines).encode("utf-8")).decode("ascii")
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out_b64, encoding="utf-8")

    if args.plain_out:
        plain = Path(args.plain_out)
        plain.parent.mkdir(parents=True, exist_ok=True)
        plain.write_text("\n".join(kept_lines), encoding="utf-8")

    lats = [lat for _, lat in keep]
    print(f"[3/3] 完成：已输出 {len(kept_lines)} 条到 {out_path}", flush=True)
    print(
        f"      延迟范围：{min(lats):.0f}ms ~ {max(lats):.0f}ms，"
        f"平均 {sum(lats) / len(lats):.0f}ms；"
        f"体积 {total} 条 -> {len(kept_lines)} 条",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
