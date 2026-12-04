#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取公开订阅源，生成 result/sub-raw.txt。"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
FETCH = BASE / "external" / "AutoMergePublicNodes"
RESULT = BASE / "result"
# Windows 用 .venv\Scripts\python.exe，Linux/云端用 .venv/bin/python 或系统解释器
VENV_PY = Path(
    os.environ.get("PIPELINE_PYTHON")
    or (BASE / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
)
if not VENV_PY.exists():
    VENV_PY = Path(sys.executable)
SOURCE_LIST = BASE / "配置" / "sources.list"


def fail(msg: str) -> None:
    print(f"失败：{msg}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    if not VENV_PY.exists():
        fail(f"缺少虚拟环境 Python：{VENV_PY}")
    if not (FETCH / "fetch.py").exists():
        fail(f"缺少 fetch 仓库：{FETCH}")
    if not SOURCE_LIST.exists():
        fail(f"缺少源清单：{SOURCE_LIST}")

    RESULT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SOURCE_LIST, FETCH / "sources.list")
    print(f"[1/2] 正在抓取公开订阅源，源清单：{SOURCE_LIST}", flush=True)
    subprocess.run([str(VENV_PY), "fetch.py"], cwd=str(FETCH), check=True)

    list_txt = FETCH / "list.txt"
    if not list_txt.exists() or list_txt.stat().st_size == 0:
        fail("fetch.py 未生成 list.txt")

    raw = RESULT / "sub-raw.txt"
    shutil.copyfile(list_txt, raw)
    print(f"[2/2] 已生成原始订阅：{raw}", flush=True)

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from node_parser import count_nodes

    stats = count_nodes(raw)
    print(f"原始节点数：{stats['total']}；协议分布：{stats['by_type']}", flush=True)
    if stats["total"] == 0:
        fail("原始订阅为空")


if __name__ == "__main__":
    main()
