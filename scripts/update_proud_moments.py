#!/usr/bin/env python3
"""Generate the "Proud Moments" SVG cards and Markdown PR breakdown for a GitHub profile README.

Zero third-party dependencies (Python 3.9+ stdlib only).
Uses GITHUB_TOKEN / GH_TOKEN when available, or falls back to the `gh` CLI if installed.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

START_MARKER = "<!-- PROUD-MOMENTS:START -->"
END_MARKER = "<!-- PROUD-MOMENTS:END -->"

LANGUAGE_COLORS: dict[str, str] = {
    "C": "#555555",
    "C#": "#178600",
    "C++": "#f34b7d",
    "CSS": "#563d7c",
    "Dockerfile": "#384d54",
    "Go": "#00ADD8",
    "HTML": "#e34c26",
    "Java": "#b07219",
    "JavaScript": "#f1e05a",
    "Kotlin": "#A97BFF",
    "Lua": "#000080",
    "Makefile": "#427819",
    "PHP": "#4F5D95",
    "Perl": "#0298c3",
    "PowerShell": "#012456",
    "Python": "#3572A5",
    "Ruby": "#701516",
    "Rust": "#dea584",
    "SCSS": "#c6538c",
    "Shell": "#89e051",
    "Swift": "#F05138",
    "TypeScript": "#3178c6",
    "Vue": "#41b883",
}

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0d1117",
        "card_bg": "#161b22",
        "border": "#30363d",
        "divider": "#21262d",
        "title": "#f0f6fc",
        "text": "#e6edf3",
        "muted": "#8b949e",
        "subtle": "#6e7681",
        "accent": "#a371f7",
        "accent_soft": "#2d1f4d",
        "accent_border": "#6e40c9",
        "bar_track": "#21262d",
        "bar_start": "#8957e5",
        "bar_end": "#bc8cff",
        "stat_bg": "#0d1117",
        "stat_border": "#30363d",
        "pill_bg": "#1f1a2e",
        "pill_text": "#d2a8ff",
        "pill_border": "#4c3282",
        "star": "#e3b341",
    },
    "light": {
        "bg": "#ffffff",
        "card_bg": "#f6f8fa",
        "border": "#d0d7de",
        "divider": "#d8dee4",
        "title": "#1f2328",
        "text": "#24292f",
        "muted": "#656d76",
        "subtle": "#8c959f",
        "accent": "#8250df",
        "accent_soft": "#fbefff",
        "accent_border": "#c297ff",
        "bar_track": "#eaeef2",
        "bar_start": "#8250df",
        "bar_end": "#a475f9",
        "stat_bg": "#ffffff",
        "stat_border": "#d0d7de",
        "pill_bg": "#fbefff",
        "pill_text": "#6639ba",
        "pill_border": "#d8b9ff",
        "star": "#bf8700",
    },
}


@dataclass
class PullRequest:
    number: int
    title: str
    url: str
    merged_at: str  # ISO-8601 timestamp (closed_at on merged PRs)


@dataclass
class RepoGroup:
    full_name: str
    stars: int = 0
    language: str | None = None
    description: str | None = None
    prs: list[PullRequest] = field(default_factory=list)

    @property
    def owner(self) -> str:
        return self.full_name.split("/", 1)[0]

    @property
    def name(self) -> str:
        return self.full_name.split("/", 1)[1]

    @property
    def count(self) -> int:
        return len(self.prs)

    @property
    def url(self) -> str:
        return f"https://github.com/{self.full_name}"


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


def format_compact_number(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return str(n)


def format_date(iso_ts: str) -> str:
    if not iso_ts:
        return ""
    return iso_ts[:10]


def truncate(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def fetch_merged_prs(
    client: GitHubClient,
    username: str,
    exclude_own_repos: bool,
    exclude_repos: set[str],
    include_repos: set[str],
) -> list[RepoGroup]:
    query_parts = [f"type:pr", f"author:{username}", "is:merged", "is:public"]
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

        lower_name = full_name.lower()
        if exclude_own_repos and lower_name.startswith(f"{username.lower()}/"):
            continue
        if lower_name in exclude_repos:
            continue
        if include_repos and lower_name not in include_repos:
            continue

        if full_name not in grouped:
            grouped[full_name] = RepoGroup(full_name=full_name)

        pr_url = str(item["html_url"]).replace("https://github.com/", "https://redirect.github.com/", 1)
        grouped[full_name].prs.append(
            PullRequest(
                number=int(item["number"]),
                title=str(item.get("title", "")).strip(),
                url=pr_url,
                merged_at=str(item.get("closed_at") or item.get("updated_at") or ""),
            )
        )

    # Fetch repository metadata (stars, primary language, description)
    for full_name, group in grouped.items():
        try:
            meta = client.get_json(f"repos/{full_name}")
            group.stars = int(meta.get("stargazers_count", 0))
            group.language = meta.get("language")
            group.description = meta.get("description")
        except Exception as exc:  # noqa: BLE001
            print(f"Warning: could not fetch metadata for {full_name}: {exc}", file=sys.stderr)

        group.prs.sort(key=lambda pr: (pr.merged_at, pr.number), reverse=True)

    repos = list(grouped.values())
    repos.sort(key=lambda r: (-r.count, -r.stars, r.full_name.lower()))
    return repos


def render_svg(
    repos: list[RepoGroup],
    username: str,
    theme_name: str,
    max_svg_repos: int,
    exclude_own_repos: bool,
    updated_on: dt.date,
) -> str:
    t = THEMES[theme_name]
    width = 840
    pad_x = 28

    total_prs = sum(r.count for r in repos)
    total_repos = len(repos)
    total_stars = sum(r.stars for r in repos)

    displayed = repos[:max_svg_repos]
    overflow = repos[max_svg_repos:]
    has_overflow = len(overflow) > 0
    row_count = max(1, len(displayed) + (1 if has_overflow else 0))

    header_height = 104
    row_height = 36
    list_pad_top = 18
    list_pad_bottom = 14
    footer_height = 44
    height = header_height + list_pad_top + (row_count * row_height) + list_pad_bottom + footer_height

    max_count = max((r.count for r in repos), default=1)
    bar_x = 420
    bar_width = 290
    count_right_x = width - pad_x

    # Header KPI cards (3 equal pills on the right)
    kpi_items = [
        (str(total_prs), "MERGED PRS"),
        (str(total_repos), "REPOSITORIES"),
        (format_compact_number(total_stars), "REPO STARS"),
    ]
    kpi_w = 106
    kpi_h = 54
    kpi_gap = 10
    kpi_start_x = width - pad_x - (3 * kpi_w + 2 * kpi_gap)
    kpi_y = 25

    kpi_svg_parts: list[str] = []
    for idx, (val, label) in enumerate(kpi_items):
        x = kpi_start_x + idx * (kpi_w + kpi_gap)
        cx = x + kpi_w / 2
        kpi_svg_parts.append(
            f"""    <g>
      <rect x="{x}" y="{kpi_y}" width="{kpi_w}" height="{kpi_h}" rx="10" fill="{t['stat_bg']}" stroke="{t['stat_border']}" stroke-width="1"/>
      <text x="{cx}" y="{kpi_y + 26}" text-anchor="middle" class="kpi-val">{html.escape(val)}</text>
      <text x="{cx}" y="{kpi_y + 43}" text-anchor="middle" class="kpi-lbl">{html.escape(label)}</text>
    </g>"""
        )

    # Repository rows
    row_svg_parts: list[str] = []
    list_start_y = header_height + list_pad_top

    if not repos:
        cy = list_start_y + 20
        row_svg_parts.append(
            f'    <text x="{width / 2}" y="{cy}" text-anchor="middle" class="muted">No merged public pull requests found yet.</text>'
        )
    else:
        for idx, repo in enumerate(displayed):
            y = list_start_y + idx * row_height
            cy = y + 18

            # Language color dot
            dot_color = LANGUAGE_COLORS.get(repo.language or "", t["accent"])
            dot_x = pad_x + 5

            # Repo name (owner/ muted + repo bold), safely truncated so it never collides with stars/bar
            full_display = truncate(repo.full_name, 37)
            if "/" in full_display:
                owner_part, name_part = full_display.split("/", 1)
                name_tspan = (
                    f'<tspan fill="{t["muted"]}" font-weight="400">{html.escape(owner_part)}/</tspan>'
                    f'<tspan fill="{t["text"]}" font-weight="600">{html.escape(name_part)}</tspan>'
                )
            else:
                name_tspan = f'<tspan fill="{t["text"]}" font-weight="600">{html.escape(full_display)}</tspan>'

            # Star badge right-aligned just before the progress bar
            star_svg = ""
            if repo.stars > 0:
                star_text = f"★ {format_compact_number(repo.stars)}"
                star_svg = (
                    f'<text x="{bar_x - 16}" y="{cy + 4}" text-anchor="end" class="star-txt">'
                    f'<tspan fill="{t["star"]}">★</tspan> {html.escape(format_compact_number(repo.stars))}</text>'
                )

            # Bar width (honest linear scale with clean minimum pill width of 8px)
            filled_w = max(8.0, (repo.count / max_count) * bar_width)
            bar_y = cy - 4

            # PR count badge
            pr_label = f"{repo.count} PR" if repo.count == 1 else f"{repo.count} PRs"
            pill_w = 76
            pill_x = count_right_x - pill_w
            pill_y = cy - 11

            row_svg_parts.append(
                f"""    <g>
      <circle cx="{dot_x}" cy="{cy}" r="4.5" fill="{dot_color}"/>
      <text x="{pad_x + 18}" y="{cy + 4}" class="repo-name">{name_tspan}</text>
      {star_svg}
      <rect x="{bar_x}" y="{bar_y}" width="{bar_width}" height="8" rx="4" fill="{t['bar_track']}"/>
      <rect x="{bar_x}" y="{bar_y}" width="{filled_w:.1f}" height="8" rx="4" fill="url(#barGrad)"/>
      <rect x="{pill_x}" y="{pill_y}" width="{pill_w}" height="22" rx="11" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
      <text x="{pill_x + pill_w / 2}" y="{cy + 4}" text-anchor="middle" class="pill-txt">{html.escape(pr_label)}</text>
    </g>"""
            )

        if has_overflow:
            idx = len(displayed)
            y = list_start_y + idx * row_height
            cy = y + 18
            other_prs = sum(r.count for r in overflow)
            other_label = f"+ {len(overflow)} more {'repository' if len(overflow) == 1 else 'repositories'}"
            pr_label = f"{other_prs} PR" if other_prs == 1 else f"{other_prs} PRs"
            filled_w = max(8.0, min(bar_width, (other_prs / max_count) * bar_width))
            bar_y = cy - 4
            pill_w = 76
            pill_x = count_right_x - pill_w
            pill_y = cy - 11

            row_svg_parts.append(
                f"""    <g>
      <circle cx="{pad_x + 5}" cy="{cy}" r="4.5" fill="{t['subtle']}"/>
      <text x="{pad_x + 18}" y="{cy + 4}" class="muted">{html.escape(other_label)}</text>
      <rect x="{bar_x}" y="{bar_y}" width="{bar_width}" height="8" rx="4" fill="{t['bar_track']}"/>
      <rect x="{bar_x}" y="{bar_y}" width="{filled_w:.1f}" height="8" rx="4" fill="{t['subtle']}" opacity="0.65"/>
      <rect x="{pill_x}" y="{pill_y}" width="{pill_w}" height="22" rx="11" fill="{t['stat_bg']}" stroke="{t['stat_border']}" stroke-width="1"/>
      <text x="{pill_x + pill_w / 2}" y="{cy + 4}" text-anchor="middle" class="muted-pill">{html.escape(pr_label)}</text>
    </g>"""
            )

    footer_y = height - footer_height
    scope_note = f"github.com/{username} · External open-source repos" if exclude_own_repos else f"github.com/{username} · All public repos"
    latest_ts = max((pr.merged_at for r in repos for pr in r.prs if pr.merged_at), default="")
    if latest_ts:
        latest_date = dt.date.fromisoformat(latest_ts[:10])
        updated_str = latest_date.strftime("Latest merge: %b %d, %Y")
    else:
        updated_str = updated_on.strftime("Updated %b %d, %Y")

    # Crisp GitHub Git-Merge octicon path (16x16 scaled to 22x22 inside a 42x42 badge)
    merge_icon = (
        '<path d="M5.45 5.154A4.25 4.25 0 0 0 9.25 7.5h1.378a2.251 2.251 0 1 1 0 1.5H9.25A5.734 5.734 0 0 1 5 7.123v3.505a2.25 2.25 0 1 1-1.5 0V5.372a2.25 2.25 0 1 1 1.95-.218ZM4.25 13.5a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Zm8.5-4.5a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5ZM5 3.25a.75.75 0 1 0 0 .005V3.25Z"/>'
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Proud Moments: {total_prs} merged pull requests across {total_repos} repositories">
  <defs>
    <linearGradient id="barGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['bar_start']}"/>
      <stop offset="100%" stop-color="{t['bar_end']}"/>
    </linearGradient>
    <linearGradient id="topAccent" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['bar_start']}"/>
      <stop offset="55%" stop-color="{t['bar_end']}"/>
      <stop offset="100%" stop-color="{t['bar_start']}" stop-opacity="0.25"/>
    </linearGradient>
    <clipPath id="cardClip">
      <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="13.5"/>
    </clipPath>
  </defs>
  <style>
    .title {{ font: 700 20px -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: {t['title']}; }}
    .subtitle {{ font: 400 12.5px -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: {t['muted']}; }}
    .kpi-val {{ font: 700 18px -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: {t['title']}; }}
    .kpi-lbl {{ font: 600 9.5px -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: {t['muted']}; letter-spacing: 0.6px; }}
    .repo-name {{ font: 500 13px -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; }}
    .star-txt {{ font: 500 11.5px -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: {t['muted']}; }}
    .pill-txt {{ font: 600 11.5px -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: {t['pill_text']}; }}
    .muted-pill {{ font: 600 11.5px -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: {t['muted']}; }}
    .muted {{ font: 500 13px -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: {t['muted']}; }}
    .footer {{ font: 400 11.5px -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: {t['subtle']}; }}
  </style>

  <!-- Outer card -->
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>

  <!-- Clipped header strip & top accent bar -->
  <g clip-path="url(#cardClip)">
    <rect x="1" y="1" width="{width - 2}" height="{header_height - 1}" fill="{t['card_bg']}" opacity="0.6"/>
    <rect x="1" y="1" width="{width - 2}" height="4" fill="url(#topAccent)"/>
  </g>

  <!-- Header icon badge + title -->
  <g transform="translate({pad_x}, 31)">
    <rect x="0" y="0" width="42" height="42" rx="11" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="1"/>
    <g transform="translate(10, 10) scale(1.375)" fill="{t['accent']}">
      {merge_icon}
    </g>
    <text x="56" y="18" class="title">Proud Moments</text>
    <text x="56" y="36" class="subtitle">Merged Open-Source Pull Requests</text>
  </g>

  <!-- KPI Summary Pills -->
{chr(10).join(kpi_svg_parts)}

  <!-- Header divider -->
  <line x1="1" y1="{header_height}" x2="{width - 1}" y2="{header_height}" stroke="{t['divider']}" stroke-width="1"/>

  <!-- Repository Breakdown -->
{chr(10).join(row_svg_parts)}

  <!-- Footer -->
  <line x1="{pad_x}" y1="{footer_y}" x2="{width - pad_x}" y2="{footer_y}" stroke="{t['divider']}" stroke-width="1"/>
  <text x="{pad_x}" y="{footer_y + 27}" class="footer">{html.escape(scope_note)}</text>
  <text x="{width - pad_x}" y="{footer_y + 27}" text-anchor="end" class="footer">{html.escape(updated_str)}</text>
</svg>
"""


def escape_md_cell(text: str) -> str:
    cleaned = " ".join(text.split())
    cleaned = cleaned.replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")
    return cleaned


def render_markdown_section(
    repos: list[RepoGroup],
    username: str,
    exclude_own_repos: bool = True,
) -> str:
    total_prs = sum(r.count for r in repos)
    total_repos = len(repos)

    lines: list[str] = [
        '<picture>',
        '  <source media="(prefers-color-scheme: dark)" srcset="assets/proud-moments-dark.svg" />',
        '  <source media="(prefers-color-scheme: light)" srcset="assets/proud-moments-light.svg" />',
        f'  <img alt="Proud Moments — {total_prs} merged pull requests across {total_repos} repositories" src="assets/proud-moments-dark.svg" width="100%" />',
        '</picture>',
        "",
    ]

    if not repos:
        lines.append("_No merged public pull requests found yet._")
        return "\n".join(lines)

    for repo in repos:
        pr_word = "PR" if repo.count == 1 else "PRs"
        meta_bits: list[str] = [f"{repo.count} merged {pr_word}"]
        if repo.stars > 0:
            meta_bits.append(f"★ {format_compact_number(repo.stars)}")
        if repo.language:
            meta_bits.append(f"<code>{html.escape(repo.language)}</code>")
        meta_str = " · ".join(meta_bits)

        lines.append("<details>")
        lines.append(f"<summary><strong>{html.escape(repo.full_name)}</strong> — {meta_str}</summary>")
        lines.append("")
        lines.append("| PR | Title | Merged |")
        lines.append("| ---: | :--- | :---: |")
        for pr in repo.prs:
            title = escape_md_cell(pr.title)
            merged = format_date(pr.merged_at)
            lines.append(f"| [#{pr.number}]({pr.url}) | {title} | {merged} |")
        lines.append("")
        lines.append("</details>")
        lines.append("")

    q_parts = [f"is:pr", f"author:{username}", "is:merged", "is:public"]
    if exclude_own_repos:
        q_parts.append(f"-user:{username}")
    search_url = "https://github.com/pulls?q=" + urllib.parse.quote_plus(" ".join(q_parts))
    lines.append(f"<sub>Explore all merged pull requests on [GitHub]({search_url}). Updated automatically via GitHub Actions.</sub>")

    return "\n".join(lines)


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
        updated = content.rstrip() + f"\n\n## Proud Moments\n\n{replacement}\n"
    readme_path.write_text(updated, encoding="utf-8")


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    username = os.environ.get("GITHUB_USERNAME", "sopex").strip()
    exclude_own_repos = parse_bool(os.environ.get("EXCLUDE_OWN_REPOS"), default=True)
    exclude_repos = parse_csv_set(os.environ.get("EXCLUDE_REPOS"))
    include_repos = parse_csv_set(os.environ.get("INCLUDE_REPOS"))
    max_svg_repos = int(os.environ.get("MAX_SVG_REPOS", "12"))

    client = GitHubClient()
    repos = fetch_merged_prs(
        client=client,
        username=username,
        exclude_own_repos=exclude_own_repos,
        exclude_repos=exclude_repos,
        include_repos=include_repos,
    )

    today = dt.datetime.now(dt.timezone.utc).date()
    assets_dir = repo_root / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    for theme_name in ("dark", "light"):
        svg_content = render_svg(
            repos=repos,
            username=username,
            theme_name=theme_name,
            max_svg_repos=max_svg_repos,
            exclude_own_repos=exclude_own_repos,
            updated_on=today,
        )
        (assets_dir / f"proud-moments-{theme_name}.svg").write_text(svg_content, encoding="utf-8")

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
