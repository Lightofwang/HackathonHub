#!/usr/bin/env python3
"""
验证已开发的 Hackathon 项目并强制推送到独立 GitHub 仓库：
1. 运行 projects/<slug>/tests/ 单元测试（测试失败则阻止发布，并标记为 failed）；
2. 自动补齐独立仓库根目录的 MIT LICENSE 与 .gitignore；
3. 强制通过 GITHUB_TOKEN / GH_TOKEN / gh auth token 在 GitHub 创建并推送独立仓库 hackathon-<slug>；
   （严格禁用 Monorepo 源码兜底，确保 Hub 仓永不混入参赛代码、各比赛评审锁仓完全隔离）；
4. 仅将 site/data/ 状态（completed + repo_url）同步回 HackathonHub。
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from ingest_spec import load_hackathons_index, slugify  # noqa: E402
from sync_and_queue import mark_status  # noqa: E402

MIT_LICENSE_TEMPLATE = """MIT License

Copyright (c) 2026 {owner}

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

DEFAULT_STANDALONE_GITIGNORE = """# Python
__pycache__/
*.py[cod]
*$py.class
*.egg-info/
.venv/
venv/
.pytest_cache/

# Environment & Secrets
.env
.env.*

# Node
node_modules/
dist/

# Databases & Logs
data/*.db
data/*.db-journal
data/*.db-wal
data/*.sqlite3
*.log

# OS & Editors
.DS_Store
Thumbs.db
.vscode/
.idea/
.junie/
"""


def resolve_github_token() -> str:
    """按优先级从环境变量或 gh CLI 获取 GitHub Token。"""
    for env_key in ("GITHUB_TOKEN", "GH_TOKEN"):
        val = os.environ.get(env_key, "").strip()
        if val:
            return val

    if shutil.which("gh"):
        try:
            res = subprocess.run(
                ["gh", "auth", "token"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
            )
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip()
        except Exception:
            pass
    return ""


def check_token_status(token: str) -> dict[str, Any]:
    """调用 GitHub API 验证 Token 身份与权限范围。"""
    if not token:
        return {
            "ok": False,
            "error": "未检测到 GITHUB_TOKEN / GH_TOKEN 环境变量，且 gh CLI 未登录",
        }
    req = urllib.request.Request(
        "https://api.github.com/user",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "HackathonHub-Publisher/2.0",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            scopes = resp.headers.get("X-OAuth-Scopes", "")
            return {
                "ok": True,
                "login": data.get("login", ""),
                "scopes": scopes or "(fine-grained PAT 或 GitHub App token)",
            }
    except urllib.error.HTTPError as err:
        return {"ok": False, "error": f"HTTP {err.code}: {err.reason}"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def ensure_standalone_hygiene(project_dir: Path, owner: str) -> dict[str, bool]:
    """确保独立仓库根目录具备开源 LICENSE 与 .gitignore。"""
    added_license = False
    added_gitignore = False

    has_license = any(
        (project_dir / name).exists()
        for name in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING")
    )
    if not has_license:
        (project_dir / "LICENSE").write_text(
            MIT_LICENSE_TEMPLATE.format(owner=owner),
            encoding="utf-8",
        )
        added_license = True

    gitignore_path = project_dir / ".gitignore"
    if not gitignore_path.exists():
        gitignore_path.write_text(DEFAULT_STANDALONE_GITIGNORE, encoding="utf-8")
        added_gitignore = True

    return {"added_license": added_license, "added_gitignore": added_gitignore}


def run_project_tests(project_dir: Path) -> tuple[bool, str]:
    tests_dir = project_dir / "tests"
    if not tests_dir.exists():
        return True, "未发现 tests/ 目录，跳过测试"

    res = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", str(tests_dir), "-p", "test_*.py", "-v"],
        cwd=str(project_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    output = (res.stdout + "\n" + res.stderr).strip()
    return res.returncode == 0, output


def create_github_repo(owner: str, repo_name: str, description: str, token: str) -> str:
    payload = json.dumps(
        {
            "name": repo_name,
            "description": description[:250],
            "private": False,
            "auto_init": False,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/user/repos",
        data=payload,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "HackathonHub-Publisher/2.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["html_url"]
    except urllib.error.HTTPError as err:
        if err.code == 422:
            # 仓库可能已存在，直接返回标准 URL
            return f"https://github.com/{owner}/{repo_name}"
        raise


def _ensure_local_git_identity(repo_dir: Path, owner: str) -> None:
    """在未配置全局 git user.name/email 的环境（如新 EC2 容器）中设置仓库局部签名。"""
    for key, fallback in (
        ("user.name", owner),
        ("user.email", f"{owner}@users.noreply.github.com"),
    ):
        res = subprocess.run(
            ["git", "-C", str(repo_dir), "config", "--get", key],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res.returncode != 0 or not res.stdout.strip():
            subprocess.run(
                ["git", "-C", str(repo_dir), "config", key, fallback],
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )


def _set_clean_origin(repo_dir: Path, remote_url: str) -> None:
    """绑定不带凭证明文的 origin 远端。"""
    existing = subprocess.run(
        ["git", "-C", str(repo_dir), "remote", "get-url", "origin"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if existing.returncode == 0:
        subprocess.run(
            ["git", "-C", str(repo_dir), "remote", "set-url", "origin", remote_url],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    else:
        subprocess.run(
            ["git", "-C", str(repo_dir), "remote", "add", "origin", remote_url],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )


def push_standalone_repo(
    project_dir: Path,
    owner: str,
    repo_name: str,
    token: str,
    remote_url_override: str | None = None,
) -> None:
    remote_url = remote_url_override or f"https://github.com/{owner}/{repo_name}.git"

    subprocess.run(
        ["git", "-C", str(project_dir), "init", "-b", "main"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    _ensure_local_git_identity(project_dir, owner)
    _set_clean_origin(project_dir, remote_url)

    subprocess.run(
        ["git", "-C", str(project_dir), "add", "-A"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    status_res = subprocess.run(
        ["git", "-C", str(project_dir), "status", "--porcelain"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if status_res.stdout.strip():
        has_head = (
            subprocess.run(
                ["git", "-C", str(project_dir), "rev-parse", "--verify", "HEAD"],
                capture_output=True,
            ).returncode
            == 0
        )
        msg = (
            f"feat: update standalone hackathon repo ({repo_name})"
            if has_head
            else f"feat: initial hackathon submission ({repo_name})"
        )
        subprocess.run(
            ["git", "-C", str(project_dir), "commit", "-m", msg],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

    git_prefix = ["git", "-C", str(project_dir)]
    if not remote_url_override and token:
        basic_auth = base64.b64encode(f"x-access-token:{token}".encode("utf-8")).decode("ascii")
        git_prefix.extend(["-c", f"http.extraHeader=Authorization: Basic {basic_auth}"])

    lease_res = subprocess.run(
        [*git_prefix, "push", "-u", "origin", "main", "--force-with-lease"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if lease_res.returncode != 0:
        # 新建空仓尚无远端跟踪分支时，回退常规 push
        push_res = subprocess.run(
            [*git_prefix, "push", "-u", "origin", "main"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if push_res.returncode != 0:
            detail = (push_res.stderr or push_res.stdout or lease_res.stderr or lease_res.stdout).strip()
            raise RuntimeError(f"独立仓库 git push 失败 ({remote_url}): {detail}")


def commit_and_push_hub_metadata(root_dir: Path, slug: str, dry_run: bool) -> tuple[bool, str]:
    """仅向 HackathonHub 推送 site/data/ 状态元数据，绝对不提交 projects/ 源码。"""
    if dry_run:
        return True, "dry-run 模式：跳过 Hub 仓库 git commit/push"

    git_dir = root_dir / ".git"
    if not git_dir.exists():
        return False, "Hub 仓库未初始化 .git"

    subprocess.run(
        ["git", "-C", str(root_dir), "add", "site/data/"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    diff_res = subprocess.run(
        ["git", "-C", str(root_dir), "diff", "--cached", "--quiet"],
        capture_output=True,
    )
    if diff_res.returncode != 0:
        subprocess.run(
            ["git", "-C", str(root_dir), "commit", "-m", f"chore(hub): mark '{slug}' completed (standalone repo)"],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

    remote_res = subprocess.run(
        ["git", "-C", str(root_dir), "remote"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if not remote_res.stdout.strip():
        return True, "Hub 元数据本地已提交 commit（尚未配置远程 origin，未执行 git push）"

    subprocess.run(
        ["git", "-C", str(root_dir), "pull", "--rebase", "origin", "main"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    push_res = subprocess.run(
        ["git", "-C", str(root_dir), "push", "-u", "origin", "main"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if push_res.returncode == 0:
        return True, "Hub 元数据已推送到 origin/main（projects/ 未提交）"
    return False, (push_res.stderr or push_res.stdout).strip()


def publish_project(
    slug: str,
    root_dir: Path,
    owner: str | None = None,
    dry_run: bool = False,
    repo_name: str | None = None,
    remote_url_override: str | None = None,
) -> dict[str, Any]:
    normalized_slug = slugify(slug)
    project_dir = root_dir / "projects" / normalized_slug
    if not project_dir.exists():
        raise FileNotFoundError(f"项目目录不存在: {project_dir}")

    # 1. 运行项目单元测试
    passed, test_output = run_project_tests(project_dir)
    if not passed:
        mark_status(normalized_slug, "failed", root_dir)
        raise RuntimeError(f"项目 {normalized_slug} 测试未通过，中止发布：\n{test_output}")

    index_data = load_hackathons_index(root_dir)
    site_cfg = index_data.get("site_config", {})
    github_owner = owner or site_cfg.get("github_owner") or "Lightofwang"

    entry = next((h for h in index_data.get("hackathons", []) if h.get("slug") == normalized_slug), {})
    title = entry.get("title", normalized_slug)

    # 2. 自动补齐独立仓开源卫生文件
    hygiene = ensure_standalone_hygiene(project_dir, github_owner)

    # 3. 强制独立仓库发布，严格禁止降级塞入 Hub 主仓库
    standalone_name = repo_name or f"hackathon-{normalized_slug}"
    repo_url = f"https://github.com/{github_owner}/{standalone_name}"

    if dry_run:
        mode = "standalone-repo-dry-run"
        publish_note = f"dry-run 模式：模拟创建并推送独立仓库 {repo_url}"
    elif remote_url_override:
        push_standalone_repo(
            project_dir,
            github_owner,
            standalone_name,
            token="",
            remote_url_override=remote_url_override,
        )
        mode = "standalone-repo"
        publish_note = f"已推送独立仓库到指定远端: {remote_url_override}"
    else:
        token = resolve_github_token()
        if not token:
            raise RuntimeError(
                "强制独立仓库模式未检测到 GITHUB_TOKEN / GH_TOKEN（且 gh auth token 不可用），"
                "已拒绝将源码回退提交到 HackathonHub 主仓！请在 EC2/本机环境变量设置具有建库与推送权限的 GITHUB_TOKEN。"
            )
        created_url = create_github_repo(
            github_owner,
            standalone_name,
            f"Hackathon submission for {title}",
            token,
        )
        push_standalone_repo(project_dir, github_owner, standalone_name, token)
        repo_url = created_url
        mode = "standalone-repo"
        publish_note = f"已创建并推送独立 GitHub 仓库: {repo_url}"

    # 4. 仅回写 Hub 状态为 completed 并填充独立 repo_url
    updated_entry = mark_status(normalized_slug, "completed", root_dir, repo_url=repo_url)

    # 5. 仅同步 Hub 仓库的 site/data/ 元数据
    hub_ok, hub_msg = commit_and_push_hub_metadata(root_dir, normalized_slug, dry_run=dry_run)

    return {
        "slug": normalized_slug,
        "mode": mode,
        "dry_run": dry_run,
        "repo_url": repo_url,
        "tests_passed": passed,
        "hygiene": hygiene,
        "publish_note": publish_note,
        "hub_sync": {"ok": hub_ok, "message": hub_msg},
        "monorepo_sync": {"ok": hub_ok, "message": hub_msg},
        "entry": updated_entry,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="验证并强制推送 Hackathon 项目至独立 GitHub 仓库")
    parser.add_argument("--slug", default="", help="比赛 Slug")
    parser.add_argument("--root-dir", default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--owner", default="", help="GitHub 用户名（默认读取 site_config）")
    parser.add_argument("--repo-name", default="", help="可选：自定义独立仓库名（默认 hackathon-<slug>）")
    parser.add_argument("--dry-run", action="store_true", help="只运行测试并模拟状态更新，不执行远程推送")
    parser.add_argument("--check-token", action="store_true", help="验证当前环境 GitHub Token 是否可用并退出")
    args = parser.parse_args()

    if args.check_token:
        token = resolve_github_token()
        status = check_token_status(token)
        print(json.dumps(status, ensure_ascii=False, indent=2))
        return 0 if status.get("ok") else 1

    if not args.slug:
        parser.error("请提供 --slug 参数（或使用 --check-token 检查凭据）")

    result = publish_project(
        slug=args.slug,
        root_dir=Path(args.root_dir).resolve(),
        owner=args.owner or None,
        dry_run=args.dry_run,
        repo_name=args.repo_name or None,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
