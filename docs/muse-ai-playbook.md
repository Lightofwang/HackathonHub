# Muse AI 云端 7×24h Hackathon 监控配置手册（HackathonHub 独立仓库版）

本手册指导你在 **Muse AI (`muse.ai`)** 中配置每日定时任务（Scheduled Task）。Muse AI 在云端每天自动巡检比赛、撰写 `spec.md`、`plan.md` 与 `submission.md`，提交至全新隔离控制面 **`HackathonHub`**；随后 EC2 Worker 自动认领开发，并在测试通过后为每场比赛**单独新建独立 GitHub 仓库 (`hackathon-<slug>`)**，彻底避免 Devpost 评审期锁仓互伤。

---

## 第一步：发布 HackathonHub 并开启 GitHub Pages

1. 使用一键助手脚本创建并推送 `HackathonHub`（及已迁出的 3 个 1 月独立仓）：
   ```powershell
   $env:GITHUB_TOKEN = "<你的_PAT_Token>"
   python c:\noWork\HackathonHub\scripts\bootstrap_github.py
   ```
2. 打开 `Lightofwang/HackathonHub` 仓库的 **Settings → Pages**：
   - 将 **Build and deployment → Source** 设置为 **GitHub Actions**。
3. 打开 **Settings → Secrets and variables → Actions**：
   - 新建 Repository Secret `HUB_PASSCODE`，填入你的管理员密码（可沿用旧密码，无需修改前端哈希）。
4. 部署完成后访问：
   - **看板主页**：`https://lightofwang.github.io/HackathonHub/`
   - **Muse AI 专用提交页**：`https://lightofwang.github.io/HackathonHub/submit.html`
   - **数据接口 URL**：`https://lightofwang.github.io/HackathonHub/data/hackathons.json`

---

## 第二步：在 Muse AI 中更新每日定时任务提示词

> **重要切换提醒**：
> - 旧仓库 `CloudAgentCluster` 已冻结只读（待 `GraphLens` / `TraceLens` 评审结束），**请务必让 Muse AI 停止访问和提交 `CloudAgentCluster`**，全面切换到下面的 `HackathonHub` URL！
> - `HackathonHub` 的 `hackathons.json` 已保留历史 6 场记录，Muse AI 不会重复抓取已做过的比赛。

在 `muse.ai` 更新你的 **Daily Scheduled Task**，将下方完整 Prompt 中的 `<YOUR_SECRET_PASSCODE>` 替换为你的真实口令：

```text
You are my automated Hackathon Scout & Architect. Run this task daily (IMPORTANT: we migrated from CloudAgentCluster to the new HackathonHub — NEVER read from or submit to CloudAgentCluster anymore):

1. Check the already-queued hackathons first by reading:
   https://lightofwang.github.io/HackathonHub/data/hackathons.json
   Collect all existing `slug` and `source_url` values so we never submit duplicates.

2. Browse and monitor the latest active online hackathons on these 3 platforms:
   - Devpost (https://devpost.com/hackathons)
   - Lablab.ai (https://lablab.ai/event)
   - DoraHacks (https://dorahacks.io/hackathon)

3. Filter for AI, AI Agent, Developer Tools, or Full-Stack Web hackathons that are currently open for registration with clear prizes and at least 3 days left before deadline. Score and pick the Top 1-2 best matching NEW hackathons not already in hackathons.json.

4. For each selected hackathon, read the official hackathon **Submission Requirements & Judging Criteria** carefully, then draft three detailed Markdown documents:
   - `spec.md`: Project overview, core features, REST API endpoints & JSON schemas, frontend UI layout, and non-functional constraints (winning, demo-ready Full-Stack Web Application with zero paid API keys required).
   - `plan.md`: Step-by-step implementation phases (Phase 1 Backend, Phase 2 Frontend, Phase 3 Automated Tests & Verification). Note that EC2 worker will publish each project into its own standalone GitHub repo `https://github.com/Lightofwang/hackathon-<slug>` (with root MIT LICENSE and `run.json`).
   - `submission.md`: Actionable **Post-Development Submission Checklist** in Chinese telling me exactly what remaining manual steps I must complete after code is finished:
     1) **Demo Video Requirements**: Whether a video is required, max duration (e.g. 2 min / 3 min), upload platform (YouTube/Loom/Vimeo), and a step-by-step screen-recording script;
     2) **Live Deployment / Hosting**: Whether a live public URL is required (and recommended free deploy command or platform);
     3) **Platform Form Fields**: Exact track/category to select, project tagline, pitch text, standalone repository URL (`https://github.com/Lightofwang/hackathon-<slug>`), and any mandatory sponsor/tool tags or compliance questionnaires;
     4) **Judging Weight & Final Pre-Submit Check**.

5. Also check `hackathons.json` for any `completed` (or `in_progress`/`in_dev`) hackathons whose `submission_path` is empty (`""`) or missing (SKIP any item with `status == "archived"` or `status == "skipped"`). For those existing projects, visit their `source_url`, draft `submission.md` for them, open `submit.html?key=<YOUR_SECRET_PASSCODE>`, check `#submission-only-mode`, fill `#hackathon-slug`, `#hackathon-title`, and `#submission-content`, and submit so their checklist is backfilled WITHOUT re-triggering code development!

6. For new hackathons, open my protected submission hub in your browser (the `?key=` parameter automatically unlocks `#submit-passcode`):
   https://lightofwang.github.io/HackathonHub/submit.html?key=<YOUR_SECRET_PASSCODE>
   Verify `#submit-passcode` is filled with `<YOUR_SECRET_PASSCODE>` (if empty, fill it), then fill in the form fields by their fixed IDs:
   - `#submit-passcode`: <YOUR_SECRET_PASSCODE>
   - `#hackathon-title`: Hackathon & project title
   - `#hackathon-slug`: lowercase kebab-case slug (e.g. devpost-agent-arena-2026)
   - `#hackathon-platform`: devpost | lablab | dorahacks
   - `#hackathon-url`: original hackathon URL
   - `#hackathon-deadline`: ISO date or YYYY-MM-DD
   - `#hackathon-prize`: prize pool string (e.g. $25,000)
   - `#hackathon-score`: match score (1-100)
   - `#hackathon-tags`: comma-separated tags
   - `#hackathon-summary`: one-sentence Chinese summary
   - `#spec-content`: full spec.md markdown
   - `#plan-content`: full plan.md markdown
   - `#submission-content`: full submission.md markdown

7. Click `#btn-submit-issue` (making sure you are signed in to GitHub as `Lightofwang`) to open the pre-filled GitHub Issue page, then click the green "Submit new issue" button on GitHub so the GitHub Actions pipeline automatically verifies your identity & passcode and ingests the Spec, Plan & Submission Checklist into HackathonHub!
```

---

## 第三步：EC2 自动研发与独立建库

EC2 上的 `agy-cli` 会读取 `HackathonHub` 队列并交付到独立仓库，具体配置见 [ec2-setup.md](ec2-setup.md)。
