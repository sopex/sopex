#!/usr/bin/env python3
"""Generate a CLI-style "Proud Moments" section for a GitHub profile README.

Zero third-party dependencies (Python 3.9+ stdlib only).
Uses GITHUB_TOKEN / GH_TOKEN when available, or falls back to the `gh` CLI if installed.
All PR links use redirect.github.com so upstream PRs never receive backlink/reference events.
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

START_MARKER = "<!-- PROUD-MOMENTS:START -->"
END_MARKER = "<!-- PROUD-MOMENTS:END -->"


@dataclass
class PullRequest:
    number: int
    title: str
    url: str
    merged_at: str  # ISO-8601 timestamp (closed_at on merged PRs)


@dataclass
class RepoGroup:
    full_name: str
    prs: list[PullRequest] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.prs)

    @property
    def latest_merged_at(self) -> str:
        return max((pr.merged_at for pr in self.prs), default="")


class GitHubClient:
    """Minimal GitHub REST client using urllib or the `gh` CLI as fallback."""

    def __init__(self, token: str | None = None) -> None:
        self.token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        self.use_gh = not self.token and shutil.which("gh") is not None

    def get_json(self, path: str) -> Any:
        if self.use_gh:
            result = subprocess.run(
                ["gh", "api", path],
                check=True,
                capture_output=True,
                text=True,
            )
            return json.loads(result.stdout)

        url = f"https://api.github.com/{path.lstrip('/')}"
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "proud-moments-profile-widget",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"GitHub API error {exc.code} for {path}: {body}") from exc


def parse_csv_set(raw: str | None) -> set[str]:
    if not raw:
        return set()
    return {item.strip().lower() for item in raw.split(",") if item.strip()}


def parse_bool(raw: str | None, default: bool) -> bool:
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def fetch_merged_prs(
    client: GitHubClient,
    username: str,
    exclude_own_repos: bool,
    exclude_owners: set[str],
    exclude_repos: set[str],
    include_repos: set[str],
) -> list[RepoGroup]:
    query_parts = ["type:pr", f"author:{username}", "is:merged", "is:public"]
    if exclude_own_repos:
        query_parts.append(f"-user:{username}")
    query = urllib.parse.quote(" ".join(query_parts), safe=":")

    items: list[dict[str, Any]] = []
    page = 1
    per_page = 100
    while True:
        path = f"search/issues?q={query}&sort=updated&order=desc&per_page={per_page}&page={page}"
        data = client.get_json(path)
        batch = data.get("items", [])
        items.extend(batch)
        total_count = int(data.get("total_count", len(items)))
        if len(batch) < per_page or len(items) >= min(total_count, 1000):
            break
        page += 1

    grouped: dict[str, RepoGroup] = {}
    for item in items:
        repo_url: str = item.get("repository_url", "")
        full_name = repo_url.replace("https://api.github.com/repos/", "")
        if not full_name or "/" not in full_name:
            continue

        owner, _ = full_name.split("/", 1)
        lower_owner = owner.lower()
        lower_name = full_name.lower()

        if exclude_own_repos and lower_owner == username.lower():
            continue
        if lower_owner in exclude_owners:
            continue
        if lower_name in exclude_repos:
            continue
        if include_repos and lower_name not in include_repos:
            continue

        if full_name not in grouped:
            grouped[full_name] = RepoGroup(full_name=full_name)

        # Use redirect.github.com to ensure zero backlinks / cross-reference events on upstream PRs
        pr_url = str(item["html_url"]).replace("https://github.com/", "https://redirect.github.com/", 1)
        grouped[full_name].prs.append(
            PullRequest(
                number=int(item["number"]),
                title=str(item.get("title", "")).strip(),
                url=pr_url,
                merged_at=str(item.get("closed_at") or item.get("updated_at") or ""),
            )
        )

    for group in grouped.values():
        group.prs.sort(key=lambda pr: (pr.merged_at, pr.number), reverse=True)

    repos = list(grouped.values())
    repos.sort(key=lambda r: (-r.count, r.latest_merged_at == "", r.full_name.lower()))
    # Secondary sort by latest merge descending when counts tie
    repos.sort(key=lambda r: (r.count, r.latest_merged_at), reverse=True)
    return repos


def render_bar(value: int, maximum: int, width: int = 30) -> str:
    if value <= 0 or maximum <= 0:
        return ""
    length = max(1, round((value / maximum) * width))
    return "+" * length


def render_cli_block(repos: list[RepoGroup], username: str, exclude_own_repos: bool) -> str:
    cmd = f"$ prs --author {username} --merged" + (" --external" if exclude_own_repos else "")
    if not repos:
        return f"```text\n{cmd}\n(no merged public pull requests found)\n```"

    bar_width = 30
    max_count = max(r.count for r in repos)
    name_width = max(len(r.full_name) for r in repos)
    count_width = max(len(str(r.count)) for r in repos)

    rows: list[str] = [cmd]
    for repo in repos:
        bar = render_bar(repo.count, max_count, width=bar_width)
        rows.append(f"{repo.full_name:<{name_width}} | {repo.count:>{count_width}} {bar}")

    line_width = max(len(row) for row in rows[1:])
    total_prs = sum(r.count for r in repos)
    total_repos = len(repos)
    latest_date = max((r.latest_merged_at[:10] for r in repos if r.latest_merged_at), default="")
    summary = f"{total_prs} merged, {total_repos} {'repo' if total_repos == 1 else 'repos'}"
    if latest_date:
        summary += f", last {latest_date}"

    rows.append("-" * max(line_width, len(summary)))
    rows.append(summary)
    return "```text\n" + "\n".join(rows) + "\n```"


def sanitize_title(text: str) -> str:
    cleaned = " ".join(text.split())
    return cleaned.replace("<", "&lt;").replace(">", "&gt;")


def render_markdown_section(
    repos: list[RepoGroup],
    username: str,
    exclude_own_repos: bool = True,
) -> str:
    if not repos:
        return "`0 merged public PRs`"

    total_prs = sum(r.count for r in repos)
    total_repos = len(repos)
    latest_date = max((r.latest_merged_at[:10] for r in repos if r.latest_merged_at), default="")
    summary = f"{total_prs} merged PRs across {total_repos} {'repo' if total_repos == 1 else 'repos'}"
    if latest_date:
        summary += f" (last {latest_date})"

    lines: list[str] = [
        f"`{summary}`",
        "",
        "<details>",
        "<summary>Full breakdown by repository</summary>",
        "",
        render_cli_block(repos=repos, username=username, exclude_own_repos=exclude_own_repos),
        "",
    ]

    for repo in repos:
        lines.append("<details>")
        lines.append(f"<summary><code>{html.escape(repo.full_name)}</code> ({repo.count})</summary>")
        lines.append("")
        for pr in repo.prs:
            merged = pr.merged_at[:10] if pr.merged_at else ""
            title = sanitize_title(pr.title)
            lines.append(f"- `{merged}` [`#{pr.number}`]({pr.url}) {title}")
        lines.append("")
        lines.append("</details>")

    lines.append("")
    lines.append("</details>")
    return "\n".join(lines).rstrip()


def update_readme(readme_path: Path, generated_md: str) -> None:
    content = readme_path.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        flags=re.DOTALL,
    )
    replacement = f"{START_MARKER}\n{generated_md}\n{END_MARKER}"
    if pattern.search(content):
        updated = pattern.sub(lambda _: replacement, content, count=1)
    else:
        updated = content.rstrip() + f"\n\n### Upstream contributions\n\n{replacement}\n"
    readme_path.write_text(updated, encoding="utf-8")


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    username = os.environ.get("GITHUB_USERNAME", "sopex").strip()
    exclude_own_repos = parse_bool(os.environ.get("EXCLUDE_OWN_REPOS"), default=True)
    exclude_owners = parse_csv_set(os.environ.get("EXCLUDE_OWNERS", "butterproject,tueye"))
    exclude_repos = parse_csv_set(os.environ.get("EXCLUDE_REPOS"))
    include_repos = parse_csv_set(os.environ.get("INCLUDE_REPOS"))

    client = GitHubClient()
    repos = fetch_merged_prs(
        client=client,
        username=username,
        exclude_own_repos=exclude_own_repos,
        exclude_owners=exclude_owners,
        exclude_repos=exclude_repos,
        include_repos=include_repos,
    )

    generated_md = render_markdown_section(
        repos=repos,
        username=username,
        exclude_own_repos=exclude_own_repos,
    )
    update_readme(repo_root / "README.md", generated_md)

    total_prs = sum(r.count for r in repos)
    print(f"Updated Proud Moments for @{username}: {total_prs} merged PRs across {len(repos)} repositories.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
