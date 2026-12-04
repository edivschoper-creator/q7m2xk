#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地订阅服务，默认 127.0.0.1:18080。"""
from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="本地订阅服务")
    parser.add_argument("--dir", default=str(Path(__file__).resolve().parents[1] / "result"))
    parser.add_argument("--port", type=int, default=18080)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()

    directory = Path(args.dir).resolve()
    if not directory.is_dir():
        raise SystemExit(f"目录不存在：{directory}")

    handler = partial(SimpleHTTPRequestHandler, directory=str(directory))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"订阅服务已启动：http://{args.host}:{args.port}/sub.txt", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("已停止", flush=True)
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
