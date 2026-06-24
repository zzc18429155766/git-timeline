"""Git Timeline CLI - Visualize git history as an interactive timeline"""
import subprocess
import sys
import click
from datetime import datetime, timedelta
from collections import defaultdict


# ANSI colors
COLORS = {
    'red': '\033[91m',
    'green': '\033[92m',
    'yellow': '\033[93m',
    'blue': '\033[94m',
    'magenta': '\033[95m',
    'cyan': '\033[96m',
    'bold': '\033[1m',
    'dim': '\033[2m',
    'reset': '\033[0m',
}

AUTHOR_COLORS = ['blue', 'green', 'yellow', 'magenta', 'cyan', 'red']


def colorize(text, color):
    return f"{COLORS.get(color, '')}{text}{COLORS['reset']}"


def get_git_log(days=30, author=None, branch=None):
    """Get git log data."""
    since = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    cmd = ['git', 'log', f'--since={since}', '--format=%H|%ai|%an|%s']
    if author:
        cmd.append(f'--author={author}')
    if branch:
        cmd.append(branch)
    try:
        output = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        return []
    
    commits = []
    for line in output.strip().split('\n'):
        if not line.strip():
            continue
        parts = line.split('|', 3)
        if len(parts) >= 4:
            commits.append({
                'hash': parts[0],
                'date': parts[1],
                'author': parts[2],
                'message': parts[3],
            })
    return commits


def get_tags():
    """Get git tags."""
    try:
        output = subprocess.check_output(['git', 'tag', '--sort=-creatordate'], text=True, stderr=subprocess.DEVNULL)
        return output.strip().split('\n') if output.strip() else []
    except subprocess.CalledProcessError:
        return []


def get_commit_stats(since_date=None):
    """Get commit statistics."""
    cmd = ['git', 'log', '--format=%an', '--shortstat']
    if since_date:
        cmd.append(f'--since={since_date}')
    try:
        output = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        return {}
    
    author_stats = defaultdict(lambda: {'commits': 0, 'insertions': 0, 'deletions': 0})
    current_author = None
    for line in output.split('\n'):
        line = line.strip()
        if line and '|' not in line and current_author is None:
            current_author = line
            author_stats[current_author]['commits'] += 1
        elif 'file' in line and 'changed' in line:
            parts = line.split(',')
            for part in parts:
                part = part.strip()
                if 'insertion' in part:
                    author_stats[current_author]['insertions'] += int(part.split()[0])
                elif 'deletion' in part:
                    author_stats[current_author]['deletions'] += int(part.split()[0])
            current_author = None
        elif not line:
            current_author = None
    
    return dict(author_stats)


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """⏳ Git Timeline - Visualize your git history"""
    pass


@cli.command()
@click.option('--days', '-d', default=30, help='Number of days to show')
@click.option('--author', '-a', help='Filter by author')
@click.option('--branch', '-b', help='Filter by branch')
def show(days, author, branch):
    """Show git timeline for recent commits."""
    commits = get_git_log(days, author, branch)
    
    if not commits:
        click.echo("No commits found in the specified period.")
        return
    
    click.echo(f"\n{colorize('📊 Git Timeline', 'bold')} (last {days} days)")
    click.echo("━" * 50)
    
    # Group by date
    by_date = defaultdict(list)
    for commit in commits:
        date_str = commit['date'][:10]
        by_date[date_str].append(commit)
    
    # Track unique authors for coloring
    authors = list(set(c['author'] for c in commits))
    author_colors = {a: AUTHOR_COLORS[i % len(AUTHOR_COLORS)] for i, a in enumerate(authors)}
    
    for date_str in sorted(by_date.keys(), reverse=True):
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d')
            day_name = date_obj.strftime('%b %d (%a)')
        except ValueError:
            day_name = date_str
        
        click.echo(f"\n{colorize(day_name, 'bold')}")
        
        for commit in by_date[date_str]:
            time_str = commit['date'][11:16]
            author = commit['author']
            msg = commit['message'][:50]
            color = author_colors.get(author, 'blue')
            click.echo(f"  ⬤ {colorize(time_str, 'dim')}  {msg}  ({colorize(author, color)})")
    
    click.echo(f"\n{'━' * 50}")
    click.echo(f"Total: {colorize(str(len(commits)), 'bold')} commits by {colorize(str(len(authors)), 'bold')} authors\n")


@cli.command()
@click.option('--days', '-d', default=30, help='Number of days to analyze')
@click.option('--author', '-a', help='Filter by author')
def authors(days, author):
    """Show author statistics."""
    since = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    stats = get_commit_stats(since)
    
    if not stats:
        click.echo("No commit data found.")
        return
    
    click.echo(f"\n{colorize('👥 Author Statistics', 'bold')} (last {days} days)")
    click.echo("━" * 50)
    
    for name, data in sorted(stats.items(), key=lambda x: x[1]['commits'], reverse=True):
        if author and author.lower() not in name.lower():
            continue
        click.echo(f"\n  {colorize(name, 'cyan')}")
        click.echo(f"    Commits:     {data['commits']}")
        ins = data['insertions']
        dels = data['deletions']
        click.echo(f"    Insertions:  {colorize('+' + str(ins), 'green')}")
        click.echo(f"    Deletions:   {colorize('-' + str(dels), 'red')}")
    
    click.echo(f"\n{'━' * 50}\n")


@cli.command()
@click.option('--days', '-d', default=30, help='Number of days')
def heatmap(days):
    """Show commit activity heatmap."""
    commits = get_git_log(days)
    
    if not commits:
        click.echo("No commits found.")
        return
    
    # Build heatmap data (hour x day_of_week)
    heatmap_data = defaultdict(lambda: defaultdict(int))
    day_names = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    
    for commit in commits:
        try:
            dt = datetime.strptime(commit['date'][:19], '%Y-%m-%d %H:%M:%S')
            heatmap_data[dt.weekday()][dt.hour] += 1
        except ValueError:
            pass
    
    click.echo(f"\n{colorize('🔥 Commit Heatmap', 'bold')} (last {days} days)")
    click.echo("━" * 60)
    
    # Hour labels
    hours = '     ' + ''.join(f'{h:3d}' for h in range(24))
    click.echo(hours)
    click.echo('    ' + '─' * 72)
    
    for day_idx, day_name in enumerate(day_names):
        row = f' {day_name} │'
        for hour in range(24):
            count = heatmap_data[day_idx][hour]
            if count == 0:
                row += '  ·'
            elif count <= 2:
                row += colorize('  ●', 'green')
            elif count <= 5:
                row += colorize('  ●', 'yellow')
            else:
                row += colorize('  ●', 'red')
        click.echo(row)
    
    click.echo(f"\n  Legend: {colorize('●', 'green')} 1-2  {colorize('●', 'yellow')} 3-5  {colorize('●', 'red')} 6+\n")


@cli.command()
@click.argument('output_file', default='timeline.html')
@click.option('--days', '-d', default=30, help='Number of days')
def export(output_file, days):
    """Export timeline to HTML."""
    commits = get_git_log(days)
    
    if not commits:
        click.echo("No commits found.")
        return
    
    by_date = defaultdict(list)
    for commit in commits:
        date_str = commit['date'][:10]
        by_date[date_str].append(commit)
    
    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Git Timeline</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; background: #1a1a2e; color: #eee; }}
        h1 {{ color: #00d4ff; }}
        .day {{ margin: 20px 0; padding: 15px; background: #16213e; border-radius: 8px; border-left: 3px solid #00d4ff; }}
        .date {{ font-weight: bold; color: #00d4ff; margin-bottom: 10px; }}
        .commit {{ padding: 5px 0; color: #aaa; }}
        .commit .time {{ color: #666; }}
        .commit .msg {{ color: #eee; }}
        .commit .author {{ color: #00d4ff; font-size: 0.9em; }}
    </style>
</head>
<body>
    <h1>📊 Git Timeline</h1>
    <p>Last {days} days • {len(commits)} commits</p>
"""
    
    for date_str in sorted(by_date.keys(), reverse=True):
        html += f'    <div class="day">\n        <div class="date">{date_str}</div>\n'
        for commit in by_date[date_str]:
            time_str = commit['date'][11:16]
            msg = commit['message'].replace('<', '&lt;').replace('>', '&gt;')[:60]
            author = commit['author']
            html += f'        <div class="commit"><span class="time">{time_str}</span> <span class="msg">{msg}</span> <span class="author">({author})</span></div>\n'
        html += '    </div>\n'
    
    html += '</body>\n</html>'
    
    with open(output_file, 'w') as f:
        f.write(html)
    
    click.echo(f"✅ Timeline exported to {output_file}")


def main():
    cli()


if __name__ == '__main__':
    main()
