# 节点聚合工具链（甘蔗渣）

公开节点订阅的自动聚合流水线：**抓源 → Mihomo 真连接测活 → 发布订阅**。
同一套脚本，Windows 本机和 GitHub Actions 云端都能跑。

## 目录

```
脚本/
  bridge.py           抓取 sources.list 里的公开源，产出 result/sub-raw.txt
  aggregate.py        调用 wzdnzd/aggregator + Mihomo 做真连接测活
  pipeline.py         一键调度：抓源 → 真测活 → 发布
  node_parser.py      统计节点数与协议分布
  make_page.py        生成 gh-pages 发布目录（订阅 + 概览页）
  serve.py            本地起 18080 静态服务，给客户端提供订阅
  light_aggregate.py  零依赖备用聚合器（非主力）
配置/
  local-config.json   主力配置：源、分组、输出（file:// 订阅路径运行时会自动改写）
  sources.list        fetch 阶段抓源清单
  云端部署.md          GitHub Actions 部署与排错
  项目总结.md          本机部署与踩坑记录
批处理/
  每日更新.bat        双击 = 完整流程
  真测活更新.bat      跳过抓源，直接用已有原始订阅测活
  install_service.bat 注册 Windows 计划任务
.github/workflows/update.yml   云端定时更新（每 6 小时 + 可手动触发）
```

## 本机运行

```bash
# 完整流程（约 5–15 分钟）
批处理/每日更新.bat

# 或直接用 Python
.venv/Scripts/python.exe 脚本/pipeline.py --threads 96 --timeout 5000
```

产出：`result/sub.txt`，并同步到 `订阅/sub.txt`、`订阅/甘蔗渣.txt`。

本地订阅服务：`批处理/install_service.bat` 注册后，客户端填 `http://127.0.0.1:18080/sub.txt`。

## 云端运行（无 VPS）

仓库：`edivschoper-creator/ganzheza`（Public），已配好定时任务。

**客户端填这个地址：**

```
https://edivschoper-creator.github.io/ganzheza/sub.txt
```

概览页：`https://edivschoper-creator.github.io/ganzheza/`

手机手动更新：打开 `https://github.com/edivschoper-creator/ganzheza/actions` → 「更新甘蔗渣」→ `Run workflow`。

**首次云端实测（2026-12-04）**：抓源后进入真测活约 1 万条，存活 **1070 个**节点（vless 357 / ss 371 / hysteria2 279 / vmess 59 / trojan 4），单轮耗时约 6 分钟。云端网络条件比家用宽带好，节点量显著高于本机实测的十几个。

完整部署与排错见 [`配置/云端部署.md`](配置/云端部署.md)。要点：

- 仓库必须 **Public**，客户端才能免 Token 拉订阅
- `Settings → Actions → General → Workflow permissions` 要给 **Read and write**（已配好）
- Pages 托管在 `gh-pages` 分支（已配好）
- 本机 `git push` 若被墙（`CONNECT tunnel failed`），用 `脚本/push_via_api.py` 走 API 推

## 硬性约定（改代码前先看）

1. `批处理/*.bat` 必须 **GBK + CRLF**，否则中文路径乱码。
2. 分组 `target` 保持 `mixed`，不要改成 `v2ray`。
3. 存活节点为 0 时脚本主动失败、**不覆盖**旧订阅，别把这条保护删掉。
4. `配置/local-config.json` 里不要写死盘符，`file://` 订阅由 `aggregate.py` 运行时改写成本机路径。
