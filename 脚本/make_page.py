#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 GitHub Pages 发布目录：<secret>/sub.txt + index.html 概览页。

改动：优先发布瘦身版 sub-top.txt 到订阅地址（sub.txt），
完整版另存为 sub-full.txt 备用。若瘦身版不存在则回退完整版。
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
FULL = BASE / "result" / "sub.txt"
TOP = BASE / "sub-top.txt"          # 瘦身版（workflow 新步骤产出）
OUT = BASE / ".publish"
# 随机一层目录，产物路径不可猜（客户端地址要带这个前缀）
SECRET_DIR = "a7f3d2"

TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>甘蔗渣 · 订阅状态</title>
<style>
  :root {{ color-scheme: light dark; }}
  body {{ margin:0; min-height:100vh; display:grid; place-items:center;
         font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
         background:#0f1115; color:#e8eaed; }}
  .card {{ width:min(92vw,520px); padding:28px 26px; border-radius:18px;
          background:linear-gradient(160deg,#1a1d24,#12141a); border:1px solid #262b35;
          box-shadow:0 18px 50px rgba(0,0,0,.45); }}
  h1 {{ margin:0 0 6px; font-size:20px; letter-spacing:.5px; }}
  .sub {{ color:#8b93a1; font-size:13px; margin-bottom:20px; }}
  .big {{ font-size:44px; font-weight:700; line-height:1; color:#5ad19a; }}
  .big span {{ font-size:14px; color:#8b93a1; font-weight:400; margin-left:6px; }}
  .row {{ display:flex; justify-content:space-between; padding:9px 0;
         border-bottom:1px dashed #262b35; font-size:13px; }}
  .row:last-child {{ border-bottom:none; }}
  .k {{ color:#8b93a1; }}
  code {{ background:#0b0d11; padding:2px 7px; border-radius:6px; font-size:12px; color:#9fd6ff; }}
  .types {{ display:flex; flex-wrap:wrap; gap:8px; margin-top:14px; }}
  .tag {{ background:#171b22; border:1px solid #262b35; border-radius:999px;
         padding:4px 11px; font-size:12px; color:#c3cad6; }}(约 ¥13.96)
</style>
</head>
<body>
<div class="card">
  <h1>运行状态</h1>
  <div class="sub">最后更新：{updated}</div>
  <div class="big">{total}<span>条记录（已瘦身）</span></div>
  <div class="types">{tags}</div>
  <div style="margin-top:20px">
    <div class="row"><span class="k">调度周期</span><span>每 6 小时</span></div>
    <div class="row"><span class="k">产物大小</span><span>{size} KB</span></div>
    <div class="row"><span class="k">完整版</span><span><code>{full_url}</code></span></div>
  </div>
</div>
</body>
</html>
"""


def main() -> None:
    # 选发布源：瘦身版优先，缺失则回退完整版
    if TOP.exists() and TOP.stat().st_size > 0:
        publish_src = TOP
        mode = "瘦身版"
    elif FULL.exists():
        publish_src = FULL
        mode = "完整版（瘦身版缺失，已回退）"
    else:
        raise SystemExit("缺少 result/sub.txt 和 sub-top.txt")

    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / SECRET_DIR
    target.mkdir(parents=True, exist_ok=True)
    # 订阅地址不变：仍发布到 <secret>/sub.txt，只是内容换成瘦身版
    shutil.copyfile(publish_src, target / "sub.txt")
    # 完整版另存一份，供需要时手动取用
    if FULL.exists():
        shutil.copyfile(FULL, target / "sub-full.txt")

    # 概览页数据优先用瘦身统计
    stats_path = BASE / "stats-top.json"
    if not stats_path.exists():
        stats_path = BASE / "stats.json"
    stats = json.loads(stats_path.read_text(encoding="utf-8")) if stats_path.exists() else {}
    total = stats.get("total", "—")
    by_type = stats.get("by_type") or {}
    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M (UTC+8)")
    size = round(publish_src.stat().st_size / 1024, 1)
    tags = "".join(f'<span class="tag">{k} · {v}</span>' for k, v in by_type.items()) or '<span class="tag">—</span>'
    full_url = f"{SECRET_DIR}/sub-full.txt"

    (OUT / "index.html").write_text(
        TEMPLATE.format(updated=now, total=total, tags=tags, size=size, full_url=full_url),
        encoding="utf-8",
    )
    print(f"Pages 目录已生成：{OUT}（{mode}，{total} 条）")


if __name__ == "__main__":
    main()
