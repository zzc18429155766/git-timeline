[![PyPI version](https://badge.fury.io/py/git-timeline.svg)](https://pypi.org/project/git-timeline/)
[![Downloads](https://static.pepy.tech/badge/git-timeline)](https://pepy.tech/project/git-timeline)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

# 📊 Git Timeline — Visualize Git History as a Beautiful Timeline

**Git Timeline** is a powerful **git visualization tool** that transforms your **git commit history** into stunning, easy-to-read **timelines**. See your project's evolution at a glance with **colorful terminal output**, **activity heatmaps**, **contributor statistics**, and **interactive HTML reports**.

Perfect for **code reviews**, **project retrospectives**, **onboarding new developers**, and understanding **repository history** at a glance.

---

## ✨ Features

- **📅 Visual Timeline** — Beautiful ASCII art timeline of git commits
- **🎨 Color-Coded Authors** — Each contributor gets a unique color
- **📊 Activity Heatmap** — GitHub-style contribution heatmap in your terminal
- **👥 Contributor Stats** — See who's contributing the most
- **🔀 Branch Visualization** — View branch information and current state
- **🏷️ Tag Display** — See version tags and releases
- **📈 Commit Statistics** — View insertions and deletions per commit
- **🔍 Filtering** — Filter by author, date range, branch, or commit count
- **📄 HTML Export** — Generate interactive HTML timeline reports
- **📋 JSON Export** — Machine-readable output for CI/CD and tooling
- **⚡ Fast & Lightweight** — Zero dependencies, pure Python
- **🎯 Git Native** — Uses git commands directly for accurate data

---

## 🚀 Installation

### Via pip (recommended)

```bash
pip install git-timeline
```

### From source

```bash
git clone https://github.com/zzc18429155766/git-timeline.git
cd git-timeline
pip install .
```

### Via pipx (isolated environment)

```bash
pipx install git-timeline
```

---

## 📖 Usage

### Basic Usage

View the timeline for the current repository:

```bash
git-timeline
```

View timeline for a specific repository:

```bash
git-timeline /path/to/repo
```

### Example Output

```
  ╔══════════════════════════════════════╗
  ║        📊 Git Timeline               ║
  ╚══════════════════════════════════════╝

  Repository Summary
  ──────────────────────────────────────────────────
  Remote:      https://github.com/user/repo.git
  Branch:      main
  Total:       1,247 commits
  Since:       2021-03-15
  Contributors: 12

  Recent Commits
  ──────────────────────────────────────────────────────────────────────
  ●  a1b2c3d  2h ago    John Doe    Fix login bug (#142)         [main]
  ●  e4f5g6h  5h ago    Jane Smith  Add user dashboard feature
  ●  i7j8k9l  1d ago    Bob Wilson  Update dependencies
  ●  m0n1o2p  2d ago    John Doe    Refactor auth module
  ●  q3r4s5t  3d ago    Alice Brown Initial API documentation
```

### Show More Commits

```bash
# Show last 100 commits
git-timeline --limit 100

# Show last 50 commits
git-timeline -n 50
```

### Filter by Author

```bash
git-timeline --author "John Doe"
git-timeline -a "John"
```

### Filter by Date

```bash
# Commits since a specific date
git-timeline --since "2024-01-01"

# Commits in the last month
git-timeline --since "1 month ago"

# Commits in a date range
git-timeline --since "2024-01-01" --until "2024-06-30"
```

### Show Commit Statistics

```bash
# Show insertions/deletions for each commit
git-timeline --stats
```

### Activity Heatmap

```bash
# Show contribution activity heatmap
git-timeline --heatmap
```

### Show Everything

```bash
# Show all views: timeline, heatmap, contributors, branches, tags
git-timeline --all
```

### Generate HTML Report

```bash
# Generate an interactive HTML timeline
git-timeline --html timeline.html

# Open in browser (macOS)
open timeline.html

# Open in browser (Linux)
xdg-open timeline.html
```

### JSON Output

```bash
# Export as JSON for processing
git-timeline --json

# Pipe to jq for filtering
git-timeline --json | jq '.commits[] | select(.author == "John Doe")'
```

### Specific Branch

```bash
git-timeline --branch develop
git-timeline -b feature/new-ui
```

### Combine Options

```bash
# Show last 200 commits by a specific author with stats
git-timeline -n 200 --author "John" --stats

# Generate HTML report for last year
git-timeline --since "2024-01-01" --limit 500 --html report.html

# Show all views without color (for piping)
git-timeline --all --no-color
```

---

## 🎯 Use Cases

- **Code Reviews** — Understand the history of changes before reviewing
- **Project Retrospectives** — Visualize team activity over time
- **New Developer Onboarding** — Help newcomers understand project evolution
- **Release Notes** — Generate commit summaries for changelogs
- **Team Stand-ups** — Show recent progress visually
- **CI/CD Reports** — Export JSON data for automated reporting
- **Portfolio Presentations** — Generate beautiful HTML reports
- **Git Archaeology** — Trace the history of specific features

---

## 📊 Terminal Output

### Timeline View

The main timeline shows commits with:
- Color-coded commit hashes
- Relative timestamps (2h ago, yesterday, 3d ago)
- Author names in distinct colors
- Commit messages (truncated for readability)
- Branch/tag references

### Activity Heatmap

A GitHub-style heatmap showing daily commit activity:
- `·` = No commits (dim)
- `░` = Low activity (light green)
- `▒` = Medium activity (green)
- `▓` = High activity (yellow)
- `█` = Peak activity (bright green)

### Contributor Statistics

Bar chart visualization showing:
- Commit count per author
- Visual comparison of contributions
- Top 10 contributors

---

## 🔧 How It Works

1. **Git Native** — Uses `git log`, `git branch`, `git tag` commands
2. **Efficient Parsing** — Optimized commit log parsing
3. **Smart Formatting** — Terminal-aware output formatting
4. **ANSI Colors** — Rich terminal colors with fallback support

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

## 🙏 Support

If you find this tool useful, please consider:

- ⭐ Starring the repository on GitHub
- 🐛 Reporting bugs and suggesting features
- 📢 Sharing with your developer community

---

**Pro version available at https://zzcwhisper4.gumroad.com**
