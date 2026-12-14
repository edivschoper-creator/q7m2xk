#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 Base64 通用订阅(ss/vless/vmess/trojan/hysteria2)转换成 sing-box JSON 配置。
- 内置 urltest 策略组：自动测速选最快节点
- 内置 selector 策略组：可手动切换
- 可选：只保留 TCP 能连上的节点（--probe），避免几千条塞满手机

用法:
  python sub2singbox.py sub_full.txt -o config.json --probe --limit 200
"""

import sys, base64, json, argparse, socket, concurrent.futures
from urllib.parse import urlparse, parse_qs, unquote


def b64decode(s: str) -> str:
    s = s.strip()
    s += "=" * ((4 - len(s) % 4) % 4)
    try:
        return base64.b64decode(s).decode("utf-8", "replace")
    except Exception:
        try:
            return base64.urlsafe_b64decode(s).decode("utf-8", "replace")
        except Exception:
            return ""


def tls_conf(params: dict, server: str) -> dict | None:
    sec = params.get("security", [""])[0].lower()
    if sec in ("tls", "reality"):
        tls = {"enabled": True}
        sni = params.get("sni", [""])[0] or params.get("host", [""])[0] or server
        if sni:
            tls["server_name"] = sni
        insecure = params.get("allowInsecure", ["0"])[0]
        if insecure in ("1", "true"):
            tls["insecure"] = True
        fp = params.get("fp", [""])[0]
        if fp and fp != "unsafe":
            tls["utls"] = {"enabled": True, "fingerprint": fp}
        return tls
    return None


def transport_conf(params: dict) -> dict | None:
    t = params.get("type", [""])[0].lower()
    if t in ("", "tcp", "none", "raw"):
        return None
    if t == "ws":
        c = {"type": "ws"}
        path = params.get("path", ["/"])[0]
        c["path"] = unquote(path) if path else "/"
        host = params.get("host", [""])[0]
        if host:
            c["headers"] = {"Host": host}
        return c
    if t in ("grpc",):
        c = {"type": "grpc"}
        if params.get("serviceName"):
            c["service_name"] = params["serviceName"][0]
        return c
    if t in ("httpupgrade",):
        c = {"type": "httpupgrade"}
        if params.get("path"):
            c["path"] = unquote(params["path"][0])
        if params.get("host"):
            c["headers"] = {"Host": params["host"][0]}
        return c
    return None


def parse_ss(link: str) -> dict | None:
    try:
        rest = link[len("ss://"):]
        name = ""
        if "#" in rest:
            rest, name = rest.split("#", 1)
            name = unquote(name)
        if "@" in rest:
            userinfo, hostport = rest.rsplit("@", 1)
            if "%" not in userinfo and ":" not in userinfo:
                cred = b64decode(userinfo)
            else:
                cred = unquote(userinfo)
        else:
            cred = b64decode(rest)
            hostport = ""
            if "@" in cred:
                cred, hostport = cred.rsplit("@", 1)
        method, password = cred.split(":", 1)
        host, port = hostport.rsplit(":", 1)
        return {
            "type": "shadowsocks", "server": host, "server_port": int(port),
            "method": method, "password": password, "name": name or "ss",
        }
    except Exception:
        return None


def parse_vless(link: str) -> dict | None:
    try:
        u = urlparse(link)
        params = parse_qs(u.query)
        name = unquote(u.fragment) if u.fragment else "vless"
        tls = tls_conf(params, u.hostname)
        out = {
            "type": "vless", "server": u.hostname, "server_port": u.port or 443,
            "uuid": u.username, "name": name,
        }
        if tls:
            out["tls"] = tls
        tr = transport_conf(params)
        if tr:
            out["transport"] = tr
        return out
    except Exception:
        return None


def parse_vmess(link: str) -> dict | None:
    try:
        raw = link[len("vmess://"):]
        d = json.loads(b64decode(raw))
        tls = None
        if str(d.get("tls", "0")) in ("1", "tls"):
            tls = {"enabled": True}
            if d.get("sni"):
                tls["server_name"] = d["sni"]
            if str(d.get("allowInsecure", "0")) == "1":
                tls["insecure"] = True
        out = {
            "type": "vmess", "server": d.get("add"), "server_port": int(d.get("port")),
            "uuid": d.get("id"), "alter_id": int(d.get("aid", 0)),
            "security": d.get("scy", "auto") or "auto", "name": d.get("ps", "vmess"),
        }
        if tls:
            out["tls"] = tls
        net = d.get("net", "tcp")
        if net == "ws":
            tr = {"type": "ws", "path": d.get("path", "/") or "/"}
            if d.get("host"):
                tr["headers"] = {"Host": d["host"]}
            out["transport"] = tr
        elif net == "grpc":
            tr = {"type": "grpc"}
            if d.get("path"):
                tr["service_name"] = d["path"]
            out["transport"] = tr
        return out
    except Exception:
        return None


def parse_trojan(link: str) -> dict | None:
    try:
        u = urlparse(link)
        params = parse_qs(u.query)
        name = unquote(u.fragment) if u.fragment else "trojan"
        tls = tls_conf(params, u.hostname)
        if not tls:
            tls = {"enabled": True, "server_name": u.hostname, "insecure": True}
        return {
            "type": "trojan", "server": u.hostname, "server_port": u.port or 443,
            "password": u.username, "name": name, "tls": tls,
        }
    except Exception:
        return None


def parse_hysteria2(link: str) -> dict | None:
    try:
        u = urlparse(link)
        params = parse_qs(u.query)
        name = unquote(u.fragment) if u.fragment else "hysteria2"
        tls = {"enabled": True}
        sni = params.get("sni", [""])[0] or u.hostname
        if sni:
            tls["server_name"] = sni
        if params.get("insecure", ["0"])[0] in ("1", "true"):
            tls["insecure"] = True
        out = {
            "type": "hysteria2", "server": u.hostname, "server_port": u.port or 443,
            "password": u.username, "name": name, "tls": tls,
        }
        return out
    except Exception:
        return None


PARSERS = {
    "ss": parse_ss, "vless": parse_vless, "vmess": parse_vmess,
    "trojan": parse_trojan, "hysteria2": parse_hysteria2, "hy2": parse_hysteria2,
}


def endpoint(node: dict):
    try:
        return (node["server"], int(node["server_port"]))
    except Exception:
        return None


def probe(nodes: list, workers: int, timeout: int) -> list:
    def ok(node):
        ep = endpoint(node)
        if not ep:
            return False
        try:
            s = socket.create_connection(ep, timeout=timeout)
            s.close()
            return True
        except Exception:
            return False
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        flags = list(ex.map(ok, nodes))
    return [n for n, f in zip(nodes, flags) if f]


def build_config(nodes: list, url: str, interval: str) -> dict:
    outbounds = []
    tags = []
    for i, n in enumerate(nodes):
        tag = f"n{i}"
        tags.append(tag)
        ob = {k: v for k, v in n.items() if k != "name"}
        ob["tag"] = tag
        outbounds.append(ob)

    auto = {
        "type": "urltest", "tag": "auto", "outbounds": tags,
        "url": url, "interval": interval,
    }
    selector = {
        "type": "selector", "tag": "proxy",
        "outbounds": ["auto"] + tags, "default": "auto",
    }
    direct = {"type": "direct", "tag": "direct"}
    block = {"type": "block", "tag": "block"}

    # sing-box >= 1.12 新格式:
    #   - DNS server 必须带 type 字段,地址字段用 server(不是 address/url)
    #   - DNS rule 用 action: route 指定 server;route rule 用 action: route 指定 outbound
    #   - "address": "local" -> {"type": "local"}  (legacy 格式已被移除)
    #   - >=1.13 dns outbound 已删除,改用 route.rules 的 action: hijack-dns 接管 DNS
    config = {
        "log": {"level": "info"},
        "dns": {
            "servers": [
                {
                    "type": "https",
                    "tag": "dns-remote",
                    "server": "https://8.8.8.8/dns-query",
                    "detour": "proxy",
                },
                {"type": "local", "tag": "dns-local"},
            ],
            "rules": [
                {"action": "route", "server": "dns-local"},
            ],
            "final": "dns-remote",
        },
        "outbounds": [selector, auto] + outbounds + [direct, block],
        "route": {
            "rules": [
                {"protocol": "dns", "action": "hijack-dns"},
                {"ip_is_private": True, "action": "route", "outbound": "direct"},
            ],
            "final": "proxy",
        },
    }
    return config


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="Base64 订阅文件")
    ap.add_argument("-o", "--output", default="config.json")
    ap.add_argument("--probe", action="store_true", help="只保留 TCP 能连上的节点")
    ap.add_argument("--limit", type=int, default=200, help="最多保留多少节点(0=不限)")
    ap.add_argument("--workers", type=int, default=200)
    ap.add_argument("--timeout", type=int, default=4)
    ap.add_argument("--url", default="https://www.gstatic.com/generate_204")
    ap.add_argument("--interval", default="10m")
    ap.add_argument("--name", default="sing-box 配置")
    args = ap.parse_args()

    raw = open(args.input, "rb").read().strip()
    try:
        link_text = b64decode(raw.decode("ascii", "ignore"))
    except Exception:
        link_text = raw.decode("utf-8", "ignore")
    lines = [l.strip() for l in link_text.splitlines() if l.strip()]

    nodes = []
    seen = set()
    for line in lines:
        scheme = line.split("://", 1)[0].lower() if "://" in line else ""
        fn = PARSERS.get(scheme)
        if not fn:
            continue
        node = fn(line)
        if not node or not node.get("server"):
            continue
        key = (node["server"], node["server_port"], node.get("password") or node.get("uuid"))
        if key in seen:
            continue
        seen.add(key)
        nodes.append(node)

    print(f"解析成功节点: {len(nodes)} / {len(lines)}")
    if not nodes:
        print("错误：没有解析出任何节点，请确认订阅内容格式")
        sys.exit(1)

    if args.probe:
        total = len(nodes)
        nodes = probe(nodes, args.workers, args.timeout)
        print(f"TCP 存活节点: {len(nodes)} / {total}")

    if args.limit and len(nodes) > args.limit:
        nodes = nodes[: args.limit]
        print(f"按上限裁剪到: {len(nodes)} 条")

    config = build_config(nodes, args.url, args.interval)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    print(f"已生成: {args.output}  ({len(nodes)} 个节点)")


if __name__ == "__main__":
    main()
