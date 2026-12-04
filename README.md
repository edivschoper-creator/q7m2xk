# q7m2xk

个人自动化小工具：定时抓取 → 筛选 → 生成文本产物，并托管到 GitHub Pages。

## 结构

- `.github/workflows/update.yml` — 定时任务，每 6 小时运行一次，也可在 Actions 页面手动触发
- `脚本/` — 流程脚本：抓取、筛选、统计、页面生成、本地静态服务
- `配置/` — 源清单与运行参数
- `sub.txt`、`stats.json` — 每次运行生成的产物（覆盖写）

## 约定

- 上游仓库在运行时临时拉取，不入库
- 产物为 0 条时流程主动失败，**不覆盖**上一次的结果
- 全部在 GitHub 托管机器上运行，本地无需常开
- 定时任务只在默认分支生效；手动触发可选参数 `threads` / `timeout`

## 本地运行

需要 Python 3.10+ 与 `requirements.txt` 中的依赖；上游仓库放到 `external/` 目录后执行
`python 脚本/pipeline.py`。
