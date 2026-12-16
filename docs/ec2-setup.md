# EC2 Worker 切换与独立仓库发布配置指南

本指南帮助你将 EC2 上的自动开发流水线从冻结中的 `CloudAgentCluster` 平滑切换到全新的 **`HackathonHub`**（强制独立仓库交付模式）。

---

## 1. 停止旧仓库的 EC2 定时任务

SSH 登录 EC2 后，先检查并暂停指向 `CloudAgentCluster` 的定时任务，确保不再向旧仓产生 `lock(queue)` 或代码 commit：

```bash
crontab -l
# 编辑并注释掉旧 CloudAgentCluster 的定时行：crontab -e
```

---

## 2. 克隆 HackathonHub 并配置独立建库 Token（核心）

在独立仓库模式下，EC2 发布项目时**必须**在 GitHub 自动创建新仓库 `Lightofwang/hackathon-<slug>` 并推送源码（无 Token 时脚本会报错中止，绝不降级提交到 `HackathonHub`）。

1. 准备 GitHub Personal Access Token（PAT）：
   - **Classic PAT**：勾选 **`repo`**（完整仓库创建与读写权限）；
   - 或 **Fine-grained PAT**：Resource owner 选 `Lightofwang`，Repository access 选 **All repositories**，权限授予 **Administration (Read and write)** + **Contents (Read and write)**（注意：创建新仓库需要 Administration 写权限）。
2. 克隆 `HackathonHub` 并配置环境变量（建议写入 `~/.bashrc` 或 cron 环境文件）：

```bash
cd ~
git clone https://github.com/Lightofwang/HackathonHub.git
cd ~/HackathonHub

export GITHUB_TOKEN="ghp_你的_Token"
export WORKER_ID="ec2-worker"
```

3. 运行内置自检命令，确认 Token 生效且具有建库权限：

```bash
python3 scripts/publish_project.py --check-token
```

看到 `"ok": true` 和 `"login": "Lightofwang"` 即表示就绪。

---

## 3. 在 EC2 启动新任务调度（使用 `agy-cli` + `design-taste-frontend`）

让你的 EC2 调度脚本在 `~/HackathonHub` 目录中唤醒 `agy-cli`：

1. **抢单**：`python3 scripts/sync_and_queue.py claim --json`（从 `HackathonHub` 抢占 `pending_dev` 任务并原子锁定）；
2. **阅读设计与脚手架**：读取 `site/data/specs/<slug>/spec.md` 与 `plan.md`，运行 `python3 scripts/scaffold_fullstack.py --slug <slug>` 生成本地工作目录 `projects/<slug>/`（已被 `.gitignore` 忽略，不进 Hub 仓）；
3. **开发全栈代码**：按 `GEMINI.md` 强制先读 `design-taste-frontend` skill 完成高审美前端与后端 API，并附带 `run.json` 与单元测试；
4. **验证并推送到独立仓库**：
   ```bash
   python3 scripts/publish_project.py --slug <slug>
   ```
   该命令会自动：
   - 运行 `projects/<slug>/tests/` 单元测试；
   - 补齐 MIT `LICENSE` 与 `.gitignore`；
   - 在 GitHub 创建并推送独立仓库 `https://github.com/Lightofwang/hackathon-<slug>`；
   - 仅把 `site/data/` 中的 `completed` 状态与独立 `repo_url` 推回 `HackathonHub`。

---

## 4. 本地一键拉起与试玩任意独立项目

在 Windows 本地 `c:\noWork\HackathonHub` 中，如果你想体验 EC2 刚开发完的项目：

```powershell
# 查看所有项目（含尚未克隆到本地的远端独立仓库）
python scripts/run_project.py list

# 自动从独立仓库 git clone 到本地缓存 projects/<slug>/，创建隔离 .venv 并启动
python scripts/run_project.py start <slug>
```
