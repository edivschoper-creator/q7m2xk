#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读取订阅文件，统计节点数量和协议分布。"""
from __future__ import annotations

import base64
import binascii
import json
import re
from pathlib import Path

SCHEMES = ("vless://", "vmess://", "ss://", "ssr://", "trojan://", "hysteria2://", "hysteria://", "tuic://", "anytls://", "http://", "socks5://")
SCHEME_RE = re.compile(r"^(?:%s)" % "|".join(re.escape(s) for s in SCHEMES), re.IGNORECASE)


def decode_subscription(text: str) -> str:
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


def count_nodes(path: str | Path) -> dict[str, object]:
    p = Path(path)
    raw = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
    decoded = decode_subscription(raw)
    by_type: dict[str, int] = {}
    total = 0
    for line in decoded.splitlines():
        line = line.strip()
        if not line:
            continue
        lower = line.lower()
        for scheme in SCHEMES:
            if lower.startswith(scheme):
                name = scheme[:-3] if scheme.endswith("://") else scheme
                by_type[name] = by_type.get(name, 0) + 1
                total += 1
                break
    return {"file": str(p), "total": total, "by_type": by_type}


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="统计订阅节点数量")
    parser.add_argument("files", nargs="+", help="订阅文件路径")
    args = parser.parse_args()
    result = [count_nodes(f) for f in args.files]
    print(json.dumps(result if len(result) > 1 else result[0], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
