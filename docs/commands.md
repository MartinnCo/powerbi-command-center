# Command reference

Every command in this repository, what it does, and an example. Run all of them in **PowerShell**,
from the repository root. Start each session with:

```powershell
cd "C:\path\to\your\repo"
```

Exit code 0 means success. Exit code 1 means a check failed or something is missing; read the
message above it.

## 1. Set up a new machine

| Command | Does | Options |
|---|---|---|
| `powershell -ExecutionPolicy Bypass -File tools\check_env.ps1` | Checks Windows, disk, winget, Git, Python and packages, Node.js, Power BI Desktop, Claude, MCP config. Saves `docs\setup-check.md` (ignored by Git). Asks y/N before each install. | `-CheckOnly` reports without offering installs |
| `pip install pandas numpy cryptography pillow` | Installs the Python packages the scripts need | Add `--user` if you get a permission error |
| `git config --global credential.helper manager` | Lets Git sign in to GitHub through the browser (password login is refused) | Run once per machine |

Example:

```powershell
powershell -ExecutionPolicy Bypass -File tools\check_env.ps1 -CheckOnly
```

## 2. Unlock or lock the kit

| Command | Does | Options |
|---|---|---|
| `python tools\kit_lock.py unlock kit\KICKSTART.md.enc` | Asks the password, writes `kit\KICKSTART.md` (ignored by Git) | none |
| `python tools\kit_lock.py lock kit\KICKSTART.md` | Asks a new password twice (12+ characters), writes `kit\KICKSTART.md.enc` | `--delete-plain` removes the plain file afterwards |

Type the password only into the script prompt. Never paste it into a chat or a file.

## 3. Data

| Command | Does | Options |
|---|---|---|
| `python scripts\generate_data.py` | Writes the 5 simulated CSV files to `data\` | `--seed 42` `--orders 10000` `--customers 1000` `--out .\data` |
| `python scripts\validate_data.py` | Checks keys, foreign keys and business rules in the CSV files | `--data .\data` |

Example: `python scripts\generate_data.py --seed 7 --orders 20000`

## 4. Report build and checks

Close Power BI Desktop before you run `build_report.py`, and commit first.

| Command | Does | Options |
|---|---|---|
| `python scripts\check_layout.py docs\report-plan.json` | Checks the plan: canvas bounds, overlaps, 16 px gaps, field names | `--gap 16` `--data .\data` |
| `python scripts\check_layout.py powerbi\CommandCenter.Report` | Same checks on the built PBIR folder | as above |
| `python scripts\build_report.py` | Builds report pages from the plan and embeds the theme | `--plan` `--out` `--model` `--theme <file>` `--no-theme` |
| `python tools\extract_palette.py shot.png` | Prints the main colours of a screenshot as hex, for a new theme | `--colors 8` |

## 5. Open and capture

| Command | Does | Options |
|---|---|---|
| `.\tools\open_report.ps1` | Opens the .pbip in Power BI Desktop; warns if Desktop is already running | `-Project powerbi\<Name>.pbip` |
| `.\tools\capture.ps1 -Name p1_executive` | Screenshots the main screen to `docs\qa\<name>_<date>.png` after a short delay | `-DelaySeconds 3` |

If PowerShell refuses to run a `.ps1` file, put `powershell -ExecutionPolicy Bypass -File` in front of it.

## 6. Git

| Command | Does |
|---|---|
| `git status` | Lists changed files. Check it before every commit |
| `git add -A` | Stages all changes (ignored files stay out) |
| `git commit -m "message"` | Saves a restore point |
| `git push` | Uploads commits to GitHub |
| `git revert <commit>` | Undoes one commit with a new commit |
| `git update-index --skip-worktree <file>` | Keeps a local edit of a tracked file out of commits (used for `expressions.tmdl` with your real data path) |

## 7. Claude and MCP

| Command | Does |
|---|---|
| `claude --version` | Shows the Claude Code version |
| `claude mcp add powerbi-modeling -- npx -y @microsoft/powerbi-modeling-mcp@latest --start` | Adds the Power BI Modeling MCP to Claude Code |
| `claude mcp list` | Lists the MCP servers Claude Code can use |

For Claude Desktop, add the MCP in Settings > Desktop app > Extensions > Edit Config (see
`kit/KICKSTART.md` Stage 0.6).

## Keeping this file current

When you add a script or a new option, add a row here in the same commit.
