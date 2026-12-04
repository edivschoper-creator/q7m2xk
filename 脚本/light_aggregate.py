#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自建零依赖聚合器（备用，非主力）。"""
from __future__ import annotations

import argparse
import base64
import hashlib
from pathlib import Path

SCHEMES = ("vless://", "vmess://", "ss://", "ssr://", "trojan://", "hysteria2://", "hysteria://", "tuic://", "anytls://")


def decode(text: str) -> str:
    text = text.strip()
    if not text:
        return ""
    first = text.splitlines()[0].strip()
    if any(first.lower().startswith(s) for s in SCHEMES):
        return text
    compact = "".join(text.split())
    try:
        padded = compact + "=" * ((4 - len(compact) % 4) % 4)
        raw = base64.b64decode(padded, validate=True).decode("utf-8", errors="replace")
    except Exception:
        return text
    return raw


def main() -> None:
    parser = argparse.ArgumentParser(description="零依赖订阅聚合器（备用）")
    parser.add_argument("inputs", nargs="+", help="输入订阅文件")
    parser.add_argument("--out", required=True, help="输出文件")
    args = parser.parse_args()

    seen: set[str] = set()
    nodes: list[str] = []
    for name in args.inputs:
        text = decode(Path(name).read_text(encoding="utf-8", errors="replace"))
        for line in text.splitlines():
            line = line.strip()
            if not line or not any(line.lower().startswith(s) for s in SCHEMES):
                continue
            key = hashlib.sha256(line.encode("utf-8")).hexdigest()
            if key not in seen:
                seen.add(key)
                nodes.append(line)

    payload = "\n".join(nodes) + "\n"
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(payload, encoding="utf-8")
    print(f"聚合完成：{out}；节点数 {len(nodes)}")


if __name__ == "__main__":
    main()
