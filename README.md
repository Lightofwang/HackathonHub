# HackathonHub — 独立仓库模式 Hackathon 全自动监控与研发中转站

一套**控制面（Hub 看板）与数据面（每个参赛项目独立 GitHub 仓库）彻底物理隔离**的 Hackathon 自动化参赛开发流水线，彻底杜绝某场比赛进入 Devpost 评审冻结期后连坐锁定其他比赛或队列：

1. **云端 7×24h 监控与设计（Muse AI）**：每日自动巡检 Devpost、Lablab.ai、DoraHacks，撰写 `spec.md`、`plan.md` 与 `submission.md` 并通过中转网站提交。
2. **控制面中转与零 API 自动入库（GitHub Pages + GitHub Actions）**：
   - `site/index.html`：受口令门禁保护的可视化看板，仅维护任务队列、设计文档与独立仓库链接，**不存放任何参赛源码**；
   - `site/submit.html`：为 Muse AI 浏览器自动化设计的固定 ID 表单工作台，通过 GitHub Issue + 纯 Python 脚本零 API 入库。
3. **EC2 Worker 自动研发与强制独立仓交付**：
   - `scripts/sync_and_queue.py claim`：基于 Git CAS 的多端防冲突抢单；
   - `scripts/scaffold_fullstack.py`：在被 `.gitignore` 忽略的 `projects/<slug>/` 本地缓存区初始化全栈骨架；
   - `scripts/publish_project.py`：跑通全部单元测试、补齐 MIT `LICENSE` 与 `.gitignore`，**强制新建并推送独立 GitHub 仓库 `hackathon-<slug>`**，仅将状态与独立 `repo_url` 回写 `HackathonHub`。

## 一键初始化与部署指南

- **一键创建/推送 Hub 与独立项目仓库**：`python scripts/bootstrap_github.py --dry-run`（去掉 `--dry-run` 并设置 `GITHUB_TOKEN` 执行真实建库推送）
- **配置 Muse AI 与开启 GitHub Pages**：详见 [docs/muse-ai-playbook.md](docs/muse-ai-playbook.md)
- **EC2 节点切换与 Token 自检**：详见 [docs/ec2-setup.md](docs/ec2-setup.md)
- **Antigravity 自动研发规范 Skill**：详见 [.agent/skills/hackathon-auto-dev/SKILL.md](.agent/skills/hackathon-auto-dev/SKILL.md)
- **一键克隆并启动独立项目**：`python scripts/run_project.py list` / `python scripts/run_project.py start <slug>`

## 运行自动化测试

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

## License

本项目采用 [MIT License](LICENSE) 开源许可协议。
