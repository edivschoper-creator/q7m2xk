#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""调用 wzdnzd/aggregator + Mihomo 做真连接测活，生成订阅。

跨平台：Windows 用 clash-windows-amd.exe，Linux（GitHub Actions）用 clash-linux-amd。
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
AGG = BASE / "external" / "wzdnzd-aggregator"
CONFIG = BASE / "配置" / "local-config.json"
RAW_SUB = BASE / "result" / "sub-raw.txt"
AGG_OUT = AGG / "result" / "aggregator" / "sub.txt"
LOCAL_OUT = BASE / "result" / "aggregator" / "sub.txt"
RUNTIME_CONFIG = BASE / "result" / "config.runtime.json"

VENV_PY = Path(
    os.environ.get("PIPELINE_PYTHON")
    or (BASE / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
)
if not VENV_PY.exists():
    VENV_PY = Path(sys.executable)


def fail(msg: str) -> None:
    print(f"失败：{msg}", file=sys.stderr)
    raise SystemExit(1)


def binary_names() -> tuple[str, str]:
    """与 aggregator/subscribe/executable.py 的 which_bin() 保持一致。"""
    system = platform.system().lower()
    machine = platform.machine().lower()
    arch = "arm" if ("arm" in machine or "aarch64" in machine) else "amd"
    suffix = ".exe" if system == "windows" else ""
    return f"clash/clash-{system}-{arch}{suffix}", f"subconverter-{system}-{arch}{suffix}"


def make_runtime_config() -> Path:
    """把 local-config.json 里的 file:// 订阅指向本机实际路径，避免写死盘符。"""
    data = json.loads(CONFIG.read_text(encoding="utf-8"))
    raw_uri = RAW_SUB.as_uri() if RAW_SUB.exists() else None
    for site in data.get("sites", []):
        subs = site.get("subscribe") or []
        if not isinstance(subs, list):
            continue
        new_subs = []
        for item in subs:
            if not isinstance(item, str):
                new_subs.append(item)
                continue
            if item.startswith("file://"):
                if raw_uri is None:
                    continue
                new_subs.append(raw_uri)
            else:
                new_subs.append(item)
        site["subscribe"] = new_subs
    RUNTIME_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    RUNTIME_CONFIG.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return RUNTIME_CONFIG


def main() -> None:
    parser = argparse.ArgumentParser(description="运行 aggregator 真测活")
    parser.add_argument("--threads", type=int, default=96)
    parser.add_argument("--timeout", type=int, default=5000)
    args = parser.parse_args()

    for p in (VENV_PY, CONFIG, AGG / "subscribe" / "process.py"):
        if not p.exists():
            fail(f"缺少文件：{p}")

    clash_name, sub_name = binary_names()
    clash_bin = AGG / clash_name
    sub_bin = AGG / sub_name
    if not clash_bin.exists() and sub_name != "subconverter-windows-amd.exe":
        # 仓库自带的 subconverter 在各平台目录下，复制到根目录即可
        for candidate in (AGG / "subconverter" / Path(sub_name).name, AGG / "subconverter" / "subconverter-linux-amd"):
            if candidate.exists():
                shutil.copyfile(candidate, sub_bin)
                break
    for p in (clash_bin, sub_bin):
        if not p.exists():
            fail(f"缺少二进制：{p}")
        if os.name != "nt":
            p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    runtime_config = make_runtime_config()

    env = os.environ.copy()
    env["WORKFLOW_MODE"] = "0"
    env["SKIP_ALIVE_CHECK"] = "false"
    env.pop("LOCAL_BASEDIR", None)

    print(f"正在真测活（线程 {args.threads}，超时 {args.timeout}ms），约 5 分钟，别关窗。", flush=True)
    subprocess.run(
        [
            str(VENV_PY),
            "subscribe/process.py",
            "-s",
            str(runtime_config),
            "-n",
            str(args.threads),
            "-t",
            str(args.timeout),
        ],
        cwd=str(AGG),
        env=env,
        check=True,
    )

    if not AGG_OUT.exists() or AGG_OUT.stat().st_size == 0:
        fail(f"未生成订阅：{AGG_OUT}")

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from node_parser import count_nodes

    stats = count_nodes(AGG_OUT)
    if stats["total"] == 0:
        fail("真测活结果为 0 个节点，未覆盖已有订阅")

    LOCAL_OUT.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(AGG_OUT, LOCAL_OUT)
    print(f"真测活完成：{LOCAL_OUT}；节点数 {stats['total']}；协议分布 {stats['by_type']}", flush=True)


if __name__ == "__main__":
    main()
