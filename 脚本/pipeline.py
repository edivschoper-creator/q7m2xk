#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一键调度：抓源 -> 真测活 -> 发布订阅。"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SCRIPTS = BASE / "脚本"
VENV_PY = Path(
    os.environ.get("PIPELINE_PYTHON")
    or (BASE / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
)
if not VENV_PY.exists():
    VENV_PY = Path(sys.executable)
AGG_OUT = BASE / "result" / "aggregator" / "sub.txt"
PUBLISH = [
    BASE / "result" / "sub.txt",
    BASE / "订阅" / "sub.txt",
    BASE / "订阅" / "甘蔗渣.txt",
]


def fail(msg: str) -> None:
    print(f"失败：{msg}", file=sys.stderr)
    raise SystemExit(1)


def run_script(name: str, extra: list[str] | None = None) -> None:
    script = SCRIPTS / name
    if not script.exists():
        fail(f"缺少脚本：{script}")
    subprocess.run([str(VENV_PY), str(script), *(extra or [])], cwd=str(BASE), check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="节点聚合工具链一键更新")
    parser.add_argument("--no-fetch", action="store_true", help="跳过抓源，直接真测活")
    parser.add_argument("--no-aggregate", action="store_true", help="只用已有真测活结果发布")
    parser.add_argument("--threads", type=int, default=96)
    parser.add_argument("--timeout", type=int, default=5000)
    parser.add_argument("--print-schtasks", action="store_true", help="打印定时任务注册命令")
    args = parser.parse_args()

    if args.print_schtasks:
        print(
            f'schtasks /Create /TN "节点聚合每日更新" /TR "\\"{VENV_PY}\\" \\"{SCRIPTS / "pipeline.py"}\\"" /SC DAILY /ST 09:00 /F'
        )
        return

    if not VENV_PY.exists():
        fail(f"缺少虚拟环境 Python：{VENV_PY}")

    if not args.no_fetch:
        print("[1/3] 抓源", flush=True)
        run_script("bridge.py")
    else:
        print("[1/3] 跳过抓源", flush=True)

    if not args.no_aggregate:
        print("[2/3] 真测活", flush=True)
        run_script("aggregate.py", ["--threads", str(args.threads), "--timeout", str(args.timeout)])
    else:
        print("[2/3] 跳过真测活", flush=True)

    if not AGG_OUT.exists() or AGG_OUT.stat().st_size == 0:
        fail(f"缺少真测活结果：{AGG_OUT}")

    sys.path.insert(0, str(SCRIPTS))
    from node_parser import count_nodes

    stats = count_nodes(AGG_OUT)
    total = int(stats["total"])
    if total == 0:
        fail("存活 0 个节点，未覆盖已有订阅")

    print("[3/3] 发布订阅", flush=True)
    for target in PUBLISH:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(AGG_OUT, target)

    print(f"完成！电脑端去 v2ray 更新订阅。节点数：{total}；协议分布：{stats['by_type']}", flush=True)


if __name__ == "__main__":
    main()
