#!/usr/bin/env python3
"""
一键检查、在 GitHub 创建并推送独立架构所需的 4 个本地仓库：
1. HackathonHub（控制面队列与 GitHub Pages 中转站）
2. hackathon-devpost-twilio-voice-ai-2027（CallDesk 独立仓）
3. hackathon-devpost-skys-the-limit-2026（DraftLens 独立仓）
4. hackathon-devpost-open-agentic-web-2026（AgentBazaar 独立仓）
"""

from __future__ import annotations

import argparse
import base64
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from publish_project import create_github_repo, resolve_github_token  # noqa: E402

DEFAULT_REPOS: list[dict[str, str]] = [
    {
        "dir_name": "HackathonHub",
        "repo_name": "HackathonHub",
        "description": "HackathonHub control plane: Muse AI specs queue, GitHub Pages board & standalone-repo dispatcher",
    },
    {
        "dir_name": "hackathon-devpost-twilio-voice-ai-2027",
        "repo_name": "hackathon-devpost-twilio-voice-ai-2027",
        "description": "CallDesk — Twilio Voice AI Hackathon standalone submission repository",
    },
    {
        "dir_name": "hackathon-devpost-skys-the-limit-2026",
        "repo_name": "hackathon-devpost-skys-the-limit-2026",
        "description": "DraftLens — Cloud9 x JetBrains Sky's the Limit Hackathon standalone submission repository",
    },
    {
        "dir_name": "hackathon-devpost-open-agentic-web-2026",
        "repo_name": "hackathon-devpost-open-agentic-web-2026",
        "description": "AgentBazaar — Open Agentic Web Challenge standalone submission repository",
    },
]


def inspect_local_repo(repo_dir: Path, owner: str, repo_name: str, description: str) -> dict[str, Any]:
    exists = repo_dir.exists()
    is_git = (repo_dir / ".git").exists()
    branch = ""
    commit_count = 0
    dirty_files: list[str] = []

    if is_git:
        br = subprocess.run(
            ["git", "-C", str(repo_dir), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        branch = br.stdout.strip() if br.returncode == 0 else ""

        cnt = subprocess.run(
            ["git", "-C", str(repo_dir), "rev-list", "--count", "HEAD"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if cnt.returncode == 0 and cnt.stdout.strip().isdigit():
            commit_count = int(cnt.stdout.strip())

        st = subprocess.run(
            ["git", "-C", str(repo_dir), "status", "--short"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        dirty_files = [ln for ln in st.stdout.splitlines() if ln.strip()]

    return {
        "local_dir": str(repo_dir),
        "exists": exists,
        "is_git": is_git,
        "branch": branch or "main",
        "commit_count": commit_count,
        "dirty_count": len(dirty_files),
        "target_repo_url": f"https://github.com/{owner}/{repo_name}",
        "description": description,
    }


def bootstrap_all(
    workspace_root: Path,
    owner: str = "Lightofwang",
    dry_run: bool = False,
) -> list[dict[str, Any]]:
    token = "" if dry_run else resolve_github_token()
    if not dry_run and not token:
        raise RuntimeError("未检测到 GITHUB_TOKEN / GH_TOKEN（且 gh auth token 不可用），无法在 GitHub 建库并推送。")

    results: list[dict[str, Any]] = []
    for item in DEFAULT_REPOS:
        repo_dir = workspace_root / item["dir_name"]
        info = inspect_local_repo(repo_dir, owner, item["repo_name"], item["description"])
        if dry_run:
            info["action"] = "dry-run"
            results.append(info)
            continue

        if not info["exists"] or not info["is_git"] or info["commit_count"] == 0:
            raise RuntimeError(f"本地仓库未就绪，请先检查并提交: {repo_dir}")

        html_url = create_github_repo(owner, item["repo_name"], item["description"], token)
        remote_url = f"https://github.com/{owner}/{item['repo_name']}.git"

        has_origin = (
            subprocess.run(
                ["git", "-C", str(repo_dir), "remote", "get-url", "origin"],
                capture_output=True,
            ).returncode
            == 0
        )
        if has_origin:
            subprocess.run(["git", "-C", str(repo_dir), "remote", "set-url", "origin", remote_url], check=True)
        else:
            subprocess.run(["git", "-C", str(repo_dir), "remote", "add", "origin", remote_url], check=True)

        basic_auth = base64.b64encode(f"x-access-token:{token}".encode("utf-8")).decode("ascii")
        push_res = subprocess.run(
            [
                "git",
                "-C",
                str(repo_dir),
                "-c",
                f"http.extraHeader=Authorization: Basic {basic_auth}",
                "push",
                "-u",
                "origin",
                info["branch"],
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if push_res.returncode != 0:
            raise RuntimeError(f"推送 {repo_dir} 到 {remote_url} 失败: {(push_res.stderr or push_res.stdout).strip()}")

        info["action"] = "pushed"
        info["target_repo_url"] = html_url
        results.append(info)

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="检查或一键创建并推送 HackathonHub 与 3 个独立项目仓库到 GitHub")
    parser.add_argument(
        "--workspace-root",
        default=str(Path(__file__).resolve().parent.parent.parent),
        help="平行存放 4 个仓库的父目录（默认 c:/noWork）",
    )
    parser.add_argument("--owner", default="Lightofwang", help="GitHub 账号名")
    parser.add_argument("--dry-run", action="store_true", help="只检查本地 4 个仓库状态与目标 URL，不执行网络建库或推送")
    args = parser.parse_args()

    res = bootstrap_all(
        workspace_root=Path(args.workspace_root).resolve(),
        owner=args.owner,
        dry_run=args.dry_run,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
