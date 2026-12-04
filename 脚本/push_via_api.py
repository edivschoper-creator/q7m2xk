#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通过 GitHub Git Data API 把本地仓库内容推成一个初始提交（github.com git 通道不通时的兜底）。"""
from __future__ import annotations

import base64
import subprocess
import sys
from pathlib import Path

import requests

TOKEN = sys.argv[1] if len(sys.argv) > 1 else __import__("os").environ.get("GITHUB_TOKEN", "")
REPO = sys.argv[2]
BASE = Path(sys.argv[3])
MESSAGE = sys.argv[4] if len(sys.argv) > 4 else "初始化"
BRANCH = "main"

API = f"https://api.github.com/repos/{REPO}"
H = {"Authorization": f"token {TOKEN}", "Accept": "application/vnd.github+json"}


def post(url: str, payload: dict) -> dict:
    r = requests.post(url, headers=H, json=payload, timeout=120)
    if r.status_code >= 300:
        raise SystemExit(f"POST {url} -> {r.status_code}\n{r.text[:600]}")
    return r.json()


raw = subprocess.check_output(["git", "-c", "core.quotepath=false", "ls-files", "-z"], cwd=str(BASE))
names = [n.decode("utf-8") for n in raw.split(b"\0") if n]

items = []
for name in names:
    data = (BASE / name).read_bytes()
    sha = post(f"{API}/git/blobs", {"content": base64.b64encode(data).decode(), "encoding": "base64"})["sha"]
    items.append({"path": name, "mode": "100644", "type": "blob", "sha": sha})
    print(f"  blob {name} ({len(data)} B)")

tree = post(f"{API}/git/trees", {"tree": items})["sha"]

ref = requests.get(f"{API}/git/ref/heads/{BRANCH}", headers=H, timeout=30)
parent = ref.json().get("object", {}).get("sha") if ref.status_code == 200 else None
commit = post(
    f"{API}/git/commits",
    {"message": MESSAGE, "tree": tree, "parents": [parent] if parent else []},
)["sha"]
print(f"tree={tree[:7]} commit={commit[:7]} parent={(parent or 'none')[:7]}")

if parent:
    r = requests.patch(f"{API}/git/refs/heads/{BRANCH}", headers=H, json={"sha": commit}, timeout=60)
else:
    r = requests.post(
        f"{API}/git/refs", headers=H, json={"ref": f"refs/heads/{BRANCH}", "sha": commit}, timeout=60
    )
if r.status_code >= 300:
    raise SystemExit(f"更新分支失败 {r.status_code}\n{r.text[:400]}")
print(f"分支 {BRANCH} 已更新")

print(f"文件数：{len(items)}")
