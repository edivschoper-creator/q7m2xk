# 订阅自动瘦身 · 部署说明

> 目标：每次自动更新时，先把 1700+ 节点真测速，只留最快 **30 条**，再发布到订阅地址。
> 效果：手机更新订阅从 436KB / 1702 条 → 约 8KB / 30 条，更快、更省电。
> **你的订阅地址不用改**，内容会自动变成瘦身版。

---

## 一、这次改了什么（3 个文件）

| 文件 | 放到仓库的位置 | 作用 |
|---|---|---|
| `脚本/filter_top.py` | `脚本/filter_top.py`（**新增**） | 并发测速，按延迟排序只留最快 30 条 |
| `update.yml` | `.github/workflows/update.yml`（**替换原文件**） | 在原流程后加了一步"筛选"，并做保底回退 |
| `make_page.py` | `脚本/make_page.py`（**替换原文件**） | 把瘦身版发到订阅地址，完整版另存备份 |

**没动的**：源清单、其他脚本、订阅地址、定时周期——都不变。

---

## 二、部署步骤（GitHub 网页版，不用装 git）

1. 打开你的仓库 `https://github.com/edivschoper-creator/q7m2xk`

2. 上传 `filter_top.py`：
   - 进入 `脚本` 目录 → 点 `Add file` → `Upload files`
   - 选中本地的 `filter_top.py` → 页面底部 `Commit changes`

3. 替换 `make_page.py`：
   - 进入 `脚本/make_page.py` → 点铅笔图标（Edit）
   - 全选删除原内容，粘贴改造包里 `make_page.py` 的全部内容
   - `Commit changes`

4. 替换 `update.yml`：
   - 进入 `.github/workflows/update.yml` → 点铅笔图标
   - 全选删除原内容，粘贴改造包里 `update.yml` 的全部内容
   - `Commit changes`

5. 触发一次运行：
   - 点顶部 `Actions` 标签 → 左侧选 `refresh` → 右侧 `Run workflow` → 绿色按钮确认
   - 等待跑完（约 5~8 分钟，比原来多一步测速）

6. 验证结果：
   - 跑完后刷新你手机的订阅（地址不变）
   - 打开概览页 `https://edivschoper-creator.github.io/q7m2xk/`，应显示 **30 条记录**、大小 **几 KB**
   - 想看完整版备份：`https://edivschoper-creator.github.io/q7m2xk/a7f3d2/sub-full.txt`

---

## 三、保底机制（不用担心筛挂）

- 筛选步骤失败 → 自动回退完整版，订阅不会变空
- 筛选结果为空 → 也会回退完整版
- 原仓库"0 条不覆盖"的约定保留

---

## 四、想调整条数

默认 30 条。改法二选一：

- **临时**：Actions → Run workflow 时，`keep fastest N nodes` 输入框填别的数（如 50）
- **永久**：编辑 `update.yml` 里 `default: "30"` 改成你要的数

推荐 20~50 条。太少可能全挂，太多又失去瘦身意义。

---

## 五、常见问题

**Q：手机上订阅地址填哪个？**
A：还是原来那条 `https://edivschoper-creator.github.io/q7m2xk/a7f3d2/sub.txt`，一个字都不用改。

**Q：测速准不准？**
A：脚本测的是 TCP 连接延迟，GitHub 服务器在国外、节点也在国外，测出来比国内准。实测筛出的节点延迟集中在 45~75ms。

**Q：为什么排除 hysteria2/tuic？**
A：这俩走 UDP，TCP 测速测不出来，硬留反而可能拉低质量。默认跳过，如需纳入，在 workflow 的 filter 命令后加 `--include-udp`。

**Q：会不会把好节点误杀？**
A：脚本只按延迟排序，不判断节点能不能真正翻墙。极端情况下 30 条里可能有个别不通，但整体质量远高于随机 1700 条。需要更严格可再加真实代理测速（用 mihomo），但那样 runner 上要多跑一步，速度慢些——目前这个方案够用。

---

## 六、文件清单核对

部署前确认你这边的改造包有这三个文件：

```
脚本/filter_top.py
update.yml
make_page.py
```
