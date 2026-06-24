#!/usr/bin/env python3
"""
Git Timeline - Visualize git history as a beautiful timeline
============================================================
A CLI tool that generates stunning visual timelines of your git repository
history, showing commits, branches, authors, and activity patterns.

Author: Alan Zhang
License: MIT
"""

import argparse
import json
import os
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

__version__ = "1.0.0"

# ─── Git Operations ──────────────────────────────────────────────────────────

def run_git(args: List[str], cwd: str = ".") -> Tuple[str, int]:
    """Run a git command and return output."""
    try:
        result = subprocess.run(
            ["git"] + args,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return result.stdout.strip(), result.returncode
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        return str(e), 1


def is_git_repo(path: str) -> bool:
    """Check if path is a git repository."""
    _, code = run_git(["rev-parse", "--git-dir"], cwd=path)
    return code == 0


def get_commits(cwd: str, limit: int = 100, branch: Optional[str] = None,
                since: Optional[str] = None, until: Optional[str] = None,
                author: Optional[str] = None) -> List[Dict]:
    """Get commit history with metadata."""
    fmt = "%H|%h|%an|%ae|%at|%s|%D"
    args = ["log", f"--pretty=format:{fmt}", f"-{limit}"]

    if branch:
        args.append(branch)
    if since:
        args.append(f"--since={since}")
    if until:
        args.append(f"--until={until}")
    if author:
        args.append(f"--author={author}")

    output, code = run_git(args, cwd=cwd)
    if code != 0:
        return []

    commits = []
    for line in output.split("\n"):
        if not line.strip():
            continue
        parts = line.split("|", 6)
        if len(parts) < 6:
            continue

        commit = {
            "hash": parts[0],
            "short_hash": parts[1],
            "author": parts[2],
            "email": parts[3],
            "timestamp": int(parts[4]),
            "date": datetime.fromtimestamp(int(parts[4])),
            "message": parts[5],
            "refs": parts[6] if len(parts) > 6 else "",
        }
        commits.append(commit)

    return commits


def get_branches(cwd: str) -> List[Dict]:
    """Get all branches with their latest commit."""
    output, code = run_git(["branch", "-v", "--all"], cwd=cwd)
    if code != 0:
        return []

    branches = []
    for line in output.split("\n"):
        if not line.strip():
            continue
        current = line.startswith("*")
        line = line.lstrip("* ").strip()
        parts = line.split(None, 2)
        if len(parts) >= 2:
            branches.append({
                "name": parts[0],
                "hash": parts[1],
                "current": current,
                "remote": "remotes/" in parts[0],
            })

    return branches


def get_tags(cwd: str) -> List[Dict]:
    """Get all tags."""
    output, code = run_git(["tag", "-l", "--sort=-creatordate"], cwd=cwd)
    if code != 0:
        return []

    tags = []
    for tag in output.split("\n"):
        if tag.strip():
            tags.append({"name": tag.strip()})
    return tags


def get_stats(cwd: str, commit_hash: str) -> Dict:
    """Get file change stats for a commit."""
    output, code = run_git(["show", "--stat", "--format=", commit_hash], cwd=cwd)
    if code != 0:
        return {"files_changed": 0, "insertions": 0, "deletions": 0}

    files_changed = 0
    insertions = 0
    deletions = 0

    for line in output.split("\n"):
        line = line.strip()
        if "file" in line and "changed" in line:
            # Parse summary line like "3 files changed, 120 insertions(+), 45 deletions(-)"
            import re
            files_match = re.search(r'(\d+) files? changed', line)
            ins_match = re.search(r'(\d+) insertion', line)
            del_match = re.search(r'(\d+) deletion', line)
            if files_match:
                files_changed = int(files_match.group(1))
            if ins_match:
                insertions = int(ins_match.group(1))
            if del_match:
                deletions = int(del_match.group(1))

    return {
        "files_changed": files_changed,
        "insertions": insertions,
        "deletions": deletions,
    }


def get_repo_info(cwd: str) -> Dict:
    """Get repository metadata."""
    info = {}

    # Remote URL
    output, _ = run_git(["config", "--get", "remote.origin.url"], cwd=cwd)
    info["remote"] = output if output else "No remote"

    # Current branch
    output, _ = run_git(["branch", "--show-current"], cwd=cwd)
    info["current_branch"] = output if output else "HEAD"

    # Total commits
    output, _ = run_git(["rev-list", "--count", "HEAD"], cwd=cwd)
    info["total_commits"] = int(output) if output.isdigit() else 0

    # First commit date
    output, _ = run_git(["log", "--reverse", "--format=%at", "-1"], cwd=cwd)
    if output.isdigit():
        info["first_commit"] = datetime.fromtimestamp(int(output))
    else:
        info["first_commit"] = None

    # Contributors
    output, _ = run_git(["shortlog", "-sn", "--all", "HEAD"], cwd=cwd)
    contributors = []
    for line in output.split("\n"):
        line = line.strip()
        if line:
            parts = line.split("\t", 1)
            if len(parts) == 2:
                contributors.append({
                    "name": parts[1].strip(),
                    "commits": int(parts[0].strip()),
                })
    info["contributors"] = contributors

    return info


# ─── Visualization ───────────────────────────────────────────────────────────

# Color codes for terminal
COLORS = {
    "red": "\033[91m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "blue": "\033[94m",
    "magenta": "\033[95m",
    "cyan": "\033[96m",
    "white": "\033[97m",
    "dim": "\033[2m",
    "bold": "\033[1m",
    "reset": "\033[0m",
}

BRANCH_COLORS = ["cyan", "magenta", "yellow", "green", "blue", "red"]

# Timeline characters
TIMELINE_CHARS = {
    "commit": "●",
    "merge": "⊕",
    "branch": "├",
    "merge_line": "│",
    "horizontal": "─",
    "corner": "└",
    "arrow": "→",
}


def get_color(name: str) -> str:
    """Get ANSI color code."""
    return COLORS.get(name, "")


def colorize(text: str, color: str) -> str:
    """Apply color to text."""
    return f"{get_color(color)}{text}{get_color('reset')}"


def dim(text: str) -> str:
    """Dim text."""
    return f"{get_color('dim')}{text}{get_color('reset')}"


def bold(text: str) -> str:
    """Bold text."""
    return f"{get_color('bold')}{text}{get_color('reset')}"


def format_date(dt: datetime, relative: bool = True) -> str:
    """Format a datetime, optionally as relative time."""
    if not relative:
        return dt.strftime("%Y-%m-%d %H:%M")

    now = datetime.now()
    delta = now - dt

    if delta.days == 0:
        hours = delta.seconds // 3600
        if hours == 0:
            minutes = delta.seconds // 60
            return f"{minutes}m ago"
        return f"{hours}h ago"
    elif delta.days == 1:
        return "yesterday"
    elif delta.days < 7:
        return f"{delta.days}d ago"
    elif delta.days < 30:
        weeks = delta.days // 7
        return f"{weeks}w ago"
    elif delta.days < 365:
        months = delta.days // 30
        return f"{months}mo ago"
    else:
        years = delta.days // 365
        return f"{years}y ago"


def truncate(text: str, max_len: int) -> str:
    """Truncate text to max length."""
    if len(text) <= max_len:
        return text
    return text[:max_len - 3] + "..."


def draw_commit(commit: Dict, color: str = "yellow", show_stats: bool = False,
                stats: Optional[Dict] = None) -> str:
    """Draw a single commit in the timeline."""
    parts = []

    # Commit hash
    parts.append(colorize(TIMELINE_CHARS["commit"], color))
    parts.append(colorize(commit["short_hash"], color))

    # Date
    parts.append(dim(format_date(commit["date"])))

    # Author
    parts.append(colorize(commit["author"], "cyan"))

    # Message
    message = truncate(commit["message"], 60)
    parts.append(message)

    # Stats if available
    if show_stats and stats:
        ins = colorize(f"+{stats['insertions']}", "green")
        dels = colorize(f"-{stats['deletions']}", "red")
        parts.append(f"({ins} {dels})")

    # Refs
    if commit.get("refs"):
        refs = commit["refs"]
        # Highlight branches and tags
        refs = refs.replace("HEAD -> ", "")
        parts.append(colorize(f"[{refs}]", "magenta"))

    return "  ".join(parts)


def draw_timeline_graph(commits: List[Dict], branches: List[Dict],
                        show_stats: bool = False, cwd: str = ".") -> str:
    """Draw an ASCII timeline graph."""
    lines = []

    # Header
    lines.append("")
    lines.append(bold("  Git Timeline"))
    lines.append(dim("  " + "─" * 70))
    lines.append("")

    # Assign colors to authors
    authors = list(set(c["author"] for c in commits))
    author_colors = {}
    for i, author in enumerate(authors):
        author_colors[author] = BRANCH_COLORS[i % len(BRANCH_COLORS)]

    # Draw commits
    for i, commit in enumerate(commits):
        color = author_colors.get(commit["author"], "yellow")

        # Graph connector
        if i == 0:
            connector = colorize("  ●", color)
        else:
            connector = colorize("  │", "dim") + "\n" + colorize("  ●", color)

        # Build line
        parts = [colorize("  ●", color)]
        parts.append(colorize(commit["short_hash"], color))
        parts.append(dim(format_date(commit["date"])))
        parts.append(colorize(commit["author"], "cyan"))
        parts.append(truncate(commit["message"], 50))

        if show_stats:
            stats = get_stats(cwd, commit["hash"])
            if stats["insertions"] or stats["deletions"]:
                ins = colorize(f"+{stats['insertions']}", "green")
                dels = colorize(f"-{stats['deletions']}", "red")
                parts.append(f"({ins} {dels})")

        if commit.get("refs"):
            refs = commit["refs"].replace("HEAD -> ", "")
            parts.append(colorize(f"[{refs}]", "magenta"))

        lines.append("  ".join(parts))

    lines.append("")
    lines.append(dim("  " + "─" * 70))

    return "\n".join(lines)


def draw_activity_heatmap(commits: List[Dict], days: int = 365) -> str:
    """Draw a contribution activity heatmap."""
    lines = []
    lines.append("")
    lines.append(bold("  Activity Heatmap (Last Year)"))
    lines.append("")

    # Count commits per day
    now = datetime.now()
    daily_counts = defaultdict(int)
    for commit in commits:
        day_key = commit["date"].strftime("%Y-%m-%d")
        daily_counts[day_key] += 1

    # Generate heatmap
    intensity_chars = " ░▒▓█"
    max_count = max(daily_counts.values()) if daily_counts else 1

    # Draw week by week (7 rows for days, columns for weeks)
    day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    # Start from the beginning of the week, days ago
    start_date = now - timedelta(days=days)
    start_date = start_date - timedelta(days=start_date.weekday())

    lines.append("      ", end="")

    # Month labels
    months_shown = set()
    current = start_date
    week_col = 0
    month_positions = []
    while current <= now:
        month_name = current.strftime("%b")
        if month_name not in months_shown:
            month_positions.append((week_col, month_name))
            months_shown.add(month_name)
        if current.weekday() == 6:  # Sunday
            week_col += 1
        current += timedelta(days=1)

    month_line = "      "
    last_pos = 0
    for pos, name in month_positions:
        spaces = pos - last_pos
        month_line += " " * max(0, spaces * 2 - len(month_line) + 6) + name
        last_pos = pos + len(name)
    lines.append(month_line)

    # Draw each day of week
    for day_idx in range(7):
        line = f"  {day_names[day_idx]:>3} "
        current = start_date + timedelta(days=day_idx)
        while current <= now:
            day_key = current.strftime("%Y-%m-%d")
            count = daily_counts.get(day_key, 0)
            if count == 0:
                char = "·"
                color = "dim"
            elif count <= max_count * 0.25:
                char = "░"
                color = "green"
            elif count <= max_count * 0.5:
                char = "▒"
                color = "green"
            elif count <= max_count * 0.75:
                char = "▓"
                color = "yellow"
            else:
                char = "█"
                color = "green"
            line += colorize(char + " ", color)
            current += timedelta(days=7)
        lines.append(line)

    # Legend
    lines.append("")
    lines.append("       " + dim("Less") + " " + colorize("·", "dim") +
                 colorize(" ░", "green") + colorize(" ▒", "green") +
                 colorize(" ▓", "yellow") + colorize(" █", "green") +
                 " " + dim("More"))

    return "\n".join(lines)


def draw_author_stats(commits: List[Dict]) -> str:
    """Draw author statistics."""
    lines = []
    lines.append("")
    lines.append(bold("  Top Contributors"))
    lines.append(dim("  " + "─" * 50))

    author_stats = defaultdict(lambda: {"commits": 0, "insertions": 0, "deletions": 0})
    for commit in commits:
        author_stats[commit["author"]]["commits"] += 1

    sorted_authors = sorted(
        author_stats.items(),
        key=lambda x: x[1]["commits"],
        reverse=True
    )

    max_commits = sorted_authors[0][1]["commits"] if sorted_authors else 1
    bar_width = 30

    for author, stats in sorted_authors[:10]:
        bar_len = int(bar_width * stats["commits"] / max_commits)
        bar = "█" * bar_len + "░" * (bar_width - bar_len)
        lines.append(f"  {colorize(author, 'cyan'):<20} {bar} {stats['commits']:>4} commits")

    return "\n".join(lines)


def draw_branch_diagram(branches: List[Dict], commits: List[Dict]) -> str:
    """Draw branch information."""
    lines = []
    lines.append("")
    lines.append(bold("  Branches"))
    lines.append(dim("  " + "─" * 50))

    local_branches = [b for b in branches if not b["remote"]]
    remote_branches = [b for b in branches if b["remote"]]

    if local_branches:
        lines.append("")
        lines.append("  " + bold("Local:"))
        for branch in local_branches:
            marker = colorize("*", "green") if branch["current"] else " "
            lines.append(f"    {marker} {colorize(branch['name'], 'yellow')} {dim(branch['hash'][:8])}")

    if remote_branches:
        lines.append("")
        lines.append("  " + bold("Remote:"))
        for branch in remote_branches[:10]:
            lines.append(f"      {colorize(branch['name'], 'cyan')} {dim(branch['hash'][:8])}")

    return "\n".join(lines)


def draw_tag_list(tags: List[Dict]) -> str:
    """Draw tag information."""
    if not tags:
        return ""

    lines = []
    lines.append("")
    lines.append(bold("  Tags"))
    lines.append(dim("  " + "─" * 50))

    for tag in tags[:10]:
        lines.append(f"    {colorize('🏷', 'yellow')} {colorize(tag['name'], 'magenta')}")

    if len(tags) > 10:
        lines.append(dim(f"    ... and {len(tags) - 10} more"))

    return "\n".join(lines)


def generate_html_timeline(commits: List[Dict], repo_info: Dict,
                           branches: List[Dict], tags: List[Dict]) -> str:
    """Generate an HTML timeline visualization."""

    commit_data = []
    for c in commits:
        commit_data.append({
            "hash": c["short_hash"],
            "author": c["author"],
            "date": c["date"].strftime("%Y-%m-%d %H:%M"),
            "message": c["message"],
            "refs": c.get("refs", ""),
        })

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Git Timeline - {repo_info.get('current_branch', 'main')}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0d1117; color: #c9d1d9; padding: 20px; }}
        .container {{ max-width: 900px; margin: 0 auto; }}
        h1 {{ color: #58a6ff; margin-bottom: 20px; font-size: 24px; }}
        .info {{ background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 16px; margin-bottom: 20px; }}
        .info-item {{ display: inline-block; margin-right: 24px; }}
        .info-label {{ color: #8b949e; font-size: 12px; text-transform: uppercase; }}
        .info-value {{ color: #58a6ff; font-size: 18px; font-weight: bold; }}
        .timeline {{ position: relative; padding-left: 40px; }}
        .timeline::before {{ content: ''; position: absolute; left: 15px; top: 0; bottom: 0; width: 2px; background: #30363d; }}
        .commit {{ position: relative; padding: 12px 16px; margin-bottom: 8px; background: #161b22; border: 1px solid #30363d; border-radius: 8px; transition: all 0.2s; }}
        .commit:hover {{ border-color: #58a6ff; transform: translateX(4px); }}
        .commit::before {{ content: ''; position: absolute; left: -33px; top: 20px; width: 12px; height: 12px; background: #58a6ff; border-radius: 50%; border: 2px solid #0d1117; }}
        .commit-hash {{ color: #79c0ff; font-family: monospace; font-size: 13px; }}
        .commit-date {{ color: #8b949e; font-size: 12px; }}
        .commit-author {{ color: #d2a8ff; font-size: 13px; }}
        .commit-message {{ color: #c9d1d9; margin-top: 4px; }}
        .commit-refs {{ display: inline-block; background: #1f6feb33; color: #58a6ff; padding: 2px 8px; border-radius: 12px; font-size: 11px; margin-left: 8px; }}
        .stats {{ display: flex; gap: 8px; margin-top: 8px; }}
        .stat {{ font-size: 12px; font-family: monospace; }}
        .stat-add {{ color: #3fb950; }}
        .stat-del {{ color: #f85149; }}
        footer {{ text-align: center; margin-top: 40px; color: #8b949e; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Git Timeline</h1>
        <div class="info">
            <div class="info-item">
                <div class="info-label">Branch</div>
                <div class="info-value">{repo_info.get('current_branch', 'main')}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Commits</div>
                <div class="info-value">{len(commits)}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Contributors</div>
                <div class="info-value">{len(repo_info.get('contributors', []))}</div>
            </div>
        </div>
        <div class="timeline">
"""

    for commit in commit_data:
        refs_html = ""
        if commit["refs"]:
            refs_html = f'<span class="commit-refs">{commit["refs"]}</span>'

        html += f"""            <div class="commit">
                <span class="commit-hash">{commit['hash']}</span>
                <span class="commit-date">{commit['date']}</span>
                <span class="commit-author">{commit['author']}</span>
                {refs_html}
                <div class="commit-message">{commit['message']}</div>
            </div>
"""

    html += """        </div>
        <footer>Generated by Git Timeline</footer>
    </div>
</body>
</html>"""

    return html


def print_summary(repo_info: Dict, commits: List[Dict]) -> None:
    """Print a summary of the repository."""
    print()
    print(bold("  Repository Summary"))
    print(dim("  " + "─" * 50))
    print(f"  Remote:      {repo_info.get('remote', 'N/A')}")
    print(f"  Branch:      {colorize(repo_info.get('current_branch', 'main'), 'green')}")
    print(f"  Total:       {repo_info.get('total_commits', 0)} commits")
    if repo_info.get('first_commit'):
        print(f"  Since:       {repo_info['first_commit'].strftime('%Y-%m-%d')}")
    print(f"  Contributors:{len(repo_info.get('contributors', []))}")
    print()


def main():
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        prog="git-timeline",
        description="Visualize git history as a beautiful interactive timeline.",
        epilog="Examples:\n"
               "  git-timeline\n"
               "  git-timeline --limit 50\n"
               "  git-timeline --author \"John Doe\"\n"
               "  git-timeline --since \"2024-01-01\"\n"
               "  git-timeline --html timeline.html\n"
               "  git-timeline --json\n",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Path to git repository (default: current directory)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--limit", "-n",
        type=int,
        default=30,
        help="Number of commits to show (default: 30)",
    )
    parser.add_argument(
        "--branch", "-b",
        help="Show specific branch",
    )
    parser.add_argument(
        "--since", "-s",
        help="Show commits since date (e.g., '2024-01-01', '3 months ago')",
    )
    parser.add_argument(
        "--until", "-u",
        help="Show commits until date",
    )
    parser.add_argument(
        "--author", "-a",
        help="Filter by author name",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Show insertions/deletions for each commit",
    )
    parser.add_argument(
        "--heatmap",
        action="store_true",
        help="Show activity heatmap",
    )
    parser.add_argument(
        "--graph",
        action="store_true",
        help="Show graph visualization",
    )
    parser.add_argument(
        "--html",
        metavar="FILE",
        help="Generate HTML timeline file",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Show all views (summary, timeline, heatmap, branches)",
    )

    args = parser.parse_args()

    # Disable colors if requested
    if args.no_color:
        for key in COLORS:
            COLORS[key] = ""

    # Validate path
    target_path = os.path.abspath(args.path)
    if not os.path.isdir(target_path):
        print(f"Error: '{args.path}' is not a directory.", file=sys.stderr)
        sys.exit(1)

    if not is_git_repo(target_path):
        print(f"Error: '{args.path}' is not a git repository.", file=sys.stderr)
        sys.exit(1)

    # Get data
    commits = get_commits(
        target_path,
        limit=args.limit,
        branch=args.branch,
        since=args.since,
        until=args.until,
        author=args.author,
    )

    if not commits:
        print("No commits found.", file=sys.stderr)
        sys.exit(1)

    repo_info = get_repo_info(target_path)
    branches = get_branches(target_path)
    tags = get_tags(target_path)

    # JSON output
    if args.json:
        result = {
            "repo": {
                "remote": repo_info.get("remote"),
                "branch": repo_info.get("current_branch"),
                "total_commits": repo_info.get("total_commits"),
                "contributors": repo_info.get("contributors"),
            },
            "commits": [
                {
                    "hash": c["hash"],
                    "short_hash": c["short_hash"],
                    "author": c["author"],
                    "date": c["date"].isoformat(),
                    "message": c["message"],
                    "refs": c.get("refs", ""),
                }
                for c in commits
            ],
            "branches": branches,
            "tags": tags,
        }
        print(json.dumps(result, indent=2))
        return

    # HTML output
    if args.html:
        html = generate_html_timeline(commits, repo_info, branches, tags)
        html_path = os.path.join(target_path, args.html) if not os.path.isabs(args.html) else args.html
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"✅ HTML timeline generated: {html_path}")
        return

    # Terminal output
    print()
    print(bold("  ╔══════════════════════════════════════╗"))
    print(bold("  ║        📊 Git Timeline               ║"))
    print(bold("  ╚══════════════════════════════════════╝"))

    # Summary
    print_summary(repo_info, commits)

    # Timeline
    print(bold("  Recent Commits"))
    print(dim("  " + "─" * 70))

    authors = list(set(c["author"] for c in commits))
    author_colors = {}
    for i, author in enumerate(authors):
        author_colors[author] = BRANCH_COLORS[i % len(BRANCH_COLORS)]

    for commit in commits:
        color = author_colors.get(commit["author"], "yellow")
        parts = []
        parts.append(colorize(TIMELINE_CHARS["commit"], color))
        parts.append(colorize(commit["short_hash"], color))
        parts.append(dim(format_date(commit["date"])))
        parts.append(colorize(truncate(commit["author"], 15), "cyan"))
        parts.append(truncate(commit["message"], 50))

        if args.stats:
            stats = get_stats(target_path, commit["hash"])
            if stats["insertions"] or stats["deletions"]:
                ins = colorize(f"+{stats['insertions']}", "green")
                dels = colorize(f"-{stats['deletions']}", "red")
                parts.append(f"({ins} {dels})")

        if commit.get("refs"):
            refs = commit["refs"].replace("HEAD -> ", "")
            parts.append(colorize(f"[{refs}]", "magenta"))

        print("  " + "  ".join(parts))

    # Heatmap
    if args.heatmap or args.all:
        print(draw_activity_heatmap(commits))

    # Author stats
    if args.all:
        print(draw_author_stats(commits))

    # Branches
    if args.all:
        print(draw_branch_diagram(branches, commits))

    # Tags
    if args.all:
        print(draw_tag_list(tags))

    # Footer
    print()
    print(dim("  " + "─" * 70))
    print(dim(f"  Showing {len(commits)} of {repo_info.get('total_commits', '?')} commits"))
    if args.author:
        print(dim(f"  Filtered by author: {args.author}"))
    print()


if __name__ == "__main__":
    main()
