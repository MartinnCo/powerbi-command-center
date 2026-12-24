# Working with Claude: project playbook

A general method for running any project (dashboard, website, app, data pipeline, document set)
with Claude chat and Claude Code together. It is distilled from a finished Power BI project
(E-Commerce & Smart Logistics Command Center) but contains nothing specific to Power BI except the
examples. Copy this file into a new repo as `docs/WORKING-WITH-CLAUDE.md`, or give it to Claude at
the start of a project and say: *"Set up this project following WORKING-WITH-CLAUDE.md."*

---

## 1. Two Claudes, one repo

| | Claude chat (claude.ai, phone or desktop app) | Claude Code (terminal, IDE or desktop app on your PC) |
|---|---|---|
| Best for | Interviews, decisions, briefs, plans, reviewing screenshots, writing docs, research | Editing files, running scripts and tests, Git, tools that need your machine (Power BI Desktop, a dev server, a database) |
| Sees | What you paste or upload, project files, memory | The repo folder and your machine |
| Works from your phone | Yes | No (unless remote control is set up) |

**The repo is the shared memory.** Chat sessions end and context is lost; files stay. So:
- Every decision made in chat ends up in a file (`docs/brief.md`, `docs/decisions.md`, the plan).
- Claude Code reads those files before doing anything (`CLAUDE.md` tells it to).
- When you switch from chat to Code (or to another machine), nothing needs to be re-explained:
  "Read CLAUDE.md and docs/, then continue from the current stage."

A typical day: plan on the phone in chat (brief, plan, review screenshots) → sit at the PC and let
Claude Code build and run → send screenshots back to chat for review → Claude Code patches → commit.

---

## 2. The harness: Instructions, Files, Tools

Claude does good work when three things are explicit.

| Part | What it is | Where |
|---|---|---|
| **Instructions** | Role, rules, conventions, safety, how to talk to you | `CLAUDE.md` (rules) + `docs/brief.md` (what the project must achieve) |
| **Files** | The sources of truth Claude builds from | the plan (`docs/*-plan.json` or `docs/plan.md`), data dictionary, existing code |
| **Tools** | Commands that build, check and preview | `scripts/` (build, validate, check), `tools/` (open, capture, deploy), MCP servers |

If any of the three is missing, Claude guesses. The harness removes the guessing.

---

## 3. Standard file organisation

```
<project>/
├── README.md                 Front page: what, why, screenshots, quick start, links
├── CLAUDE.md                 Instructions for Claude (read first, every session)
├── LICENSE
├── .gitignore                Local, generated and secret files
├── docs/
│   ├── brief.md              Purpose, audience, questions/goals, scope, acceptance
│   ├── <thing>-plan.json     Machine-readable plan (pages, sections, components, fields)
│   ├── architecture.md       How it is built, data flow, decisions, validation results, limits
│   ├── user-guide.md         How to open, use, maintain, troubleshoot
│   ├── decisions.md          Dated log of decisions and why (one line each)
│   ├── <domain>.md           Domain dictionary (measures, API endpoints, content model…)
│   ├── setup.md              Tool versions and setup steps on this machine
│   ├── commands.md           Every script/command: what it does, options, example
│   └── images/               Screenshots used by README and docs
├── scripts/                  Build / generate / validate (run by you or Claude)
├── tools/                    Helpers: open, capture screenshots, deploy, lock files
├── templates/                Reusable pieces for future projects + how-to
├── data/ or content/         Inputs (generated or real; never secrets)
└── src/ or powerbi/ or site/ The product itself
```

Folder names can change per project; the roles stay.

### What each document contains

| File | Must answer | Written in stage |
|---|---|---|
| `brief.md` | Who is it for? What must they be able to do or answer? What is out of scope? How do we know it is done? | Discover |
| `CLAUDE.md` | Role, language rules, project context, conventions, verification rules, safety, workflow, tools table | Setup (then kept current) |
| plan | Every page / section / component with id, type, position or order, content or fields, options | Design |
| `architecture.md` | Overview diagram, layers and their source of truth, how the build works, validation results, known limits, how Claude was used | Build → Release |
| `<domain>.md` | Every rule or formula (measures, endpoints, content types) with definition and how it was checked | Build |
| `user-guide.md` | Requirements, open, navigate, read each part, common tasks, troubleshooting | Docs |
| `decisions.md` | `YYYY-MM-DD: decision, reason, who decided` | Every stage |
| `README.md` | Title, one paragraph, screenshot, highlights, key numbers, stack, layout, quick start, docs links, licence | Release |

### CLAUDE.md skeleton

```markdown
# Project: <name>

You are <role(s)>.
- Chat with the user in <language>. Deliverables are in <language>.
- The user is <level>; give one action per step and say exactly where to click or what to type.

## Context
- What it is, where it runs, main folders, source of truth for each layer.

## Harness
- Instructions: this file, docs/brief.md
- Files: docs/<plan>, docs/<domain>.md, README data/benchmarks
- Tools:
  | Step | Command | Status |
  |---|---|---|
  | Build | `...` | working / untested / to build |
  | Check | `...` | |
  | Preview | `...` | |

## Workflow
Stages in order (see below). Stop for the user's confirmation at the end of each stage.

## Conventions
Naming, formats, style tokens, units, currency, code style.

## Verification rules
- Read before you write; never guess names.
- Label claims [VERIFIED] (checked this session) or [MISSING/ASSUMED].
- Missing access or files: stop and write a BLOCKER_REPORT. Never report simulated success.

## Safety
- Commit before AI changes to important folders. Never write files a running app has open.
- No secrets, personal paths or user names in the repo.
```

### Static, template or generated

Knowing which files are which tells you what to copy to the next project.

| Type | Examples | Rule |
|---|---|---|
| **Static** | build/check scripts, tools, `.gitignore`, `LICENSE`, the rules sections of `CLAUDE.md`, `templates/README.md` | Copy to the next project almost unchanged |
| **Template** | `brief.md`, plan, `README.md`, `architecture.md`, `user-guide.md`, `CLAUDE.md` Context and Conventions, theme / style tokens | Keep the headings, rewrite the content |
| **Generated** | data, build output, exported scripts, benchmark numbers, screenshots | Never edit by hand; regenerate from the source |

---

## 4. Stages and gates

Every project runs through the same stages. Each stage ends with a short summary (with
`[VERIFIED]` / `[MISSING/ASSUMED]` labels) and **waits for your "OK"** before the next one.

| # | Stage | Output | Typical place |
|---|---|---|---|
| 0 | Setup | Tools checked, repo created, `CLAUDE.md`, `.gitignore`, `docs/setup.md` | Code |
| 1 | Discover | `docs/brief.md` from an interview | Chat |
| 2 | Inputs | Data / content / assets connected or generated, with checks | Code |
| 3 | Design | The plan + style (theme, tokens), optionally from a sample screenshot | Chat, then Code checks it |
| 4 | Build | The product, produced from the plan by scripts where possible | Code |
| 5 | QA | Screenshots reviewed against plan and brief; up to 3 patch rounds | Chat reviews, Code patches |
| 6 | Docs | README, architecture, user guide, domain doc, templates | Chat drafts, Code writes |
| 7 | Release | Privacy scan, clean commit, push, deploy, verify the public copy | Code |

**Plan before build.** The plan file is the contract. Change the plan, then rebuild; do not hand-edit
generated output unless the script cannot do it yet (then extend the script).

**Interview in small groups.** Three to five questions at a time, then write the answers down.

**QA from screenshots.** Send full screenshots; Claude compares against the plan in three groups
(layout, content/data, format) and lists only deviations.

---

## 5. Working habits that paid off

1. **One action per step**, with exact clicks and a `cd "<project folder>"` line on every shell block.
2. **Ask, don't guess.** Read the real files (or the real model, schema, API) before writing code
   against them. Unknown names are asked, not invented.
3. **Labels and blocker reports.** `[VERIFIED]` vs `[MISSING/ASSUMED]` on every claim; a
   `BLOCKER_REPORT` instead of a pretend success.
4. **Validate against known numbers or expected output** (benchmarks, test cases, a reference
   page) before calling something done.
5. **Small commits**, one logical change each, clear messages; commit before any AI edit.
6. **Close the app before scripts write its files** (Power BI Desktop, an IDE with unsaved buffers,
   a running dev server that rewrites files). Re-read files the app may have rewritten.
7. **Parameters, not literals.** Paths, servers, URLs and keys go into one parameter or `.env`;
   the committed copy carries a neutral placeholder.
8. **Privacy scan before publishing.** Search for personal paths, user names, emails, tokens; check
   the pushed copy too. Offer a clean first commit if old history contains private values.
9. **Decision cards for choices that change the goal** (currency, scope, public vs private); just do
   reversible steps and report them.
10. **Measure before optimising.** Use the tool's profiler (Performance analyzer, Lighthouse,
    browser DevTools) and quote numbers.
11. **Write down lessons** in `docs/decisions.md` or a "Lessons" table so the next project starts smarter.
12. **One command reference.** Every script or command the project uses gets a row in
    `docs/commands.md` (command, what it does, options, example), added in the same commit as the script.

---

## 6. Prompts to start and resume

| Moment | Say |
|---|---|
| New project | "Set up this project following docs/WORKING-WITH-CLAUDE.md. Start with Stage 0 and interview me for the brief." |
| Resume on another machine or session | "Read CLAUDE.md, docs/brief.md, docs/decisions.md and the plan. Tell me the current stage and the next step." |
| Hand chat work to Code | "Write today's decisions into docs/decisions.md and update the plan, then list what Claude Code should run." |
| Review | "Here are screenshots of every page. Compare them with the plan and brief; list deviations by layout, content, format." |
| Release | "Run the Stage 7 checklist: privacy scan, clean commit, push, verify the public copy." |

---

## 7. Example: a portfolio website

How the same method maps onto a personal portfolio site.

| Generic | Portfolio website |
|---|---|
| `brief.md` | Who visits (recruiters, clients), what they must learn in 30 seconds, which projects to feature, call to action |
| plan | `docs/site-plan.json`: pages (Home, Projects, Project detail, About, Contact) → sections → components, with content source for each |
| domain doc | `docs/content-model.md`: fields of a project card (title, summary, stack, image, repo link, demo link) |
| style | `styles/tokens.css` or a theme file: colours, fonts, spacing; optionally extracted from a sample screenshot |
| inputs | `content/projects/*.md` (one file per project; the Power BI project becomes one entry with its screenshots and repo link) |
| build / check | `npm run build`, `npm run lint`, a link checker, Lighthouse for performance and accessibility |
| QA | Screenshots at desktop and phone widths, compared with the plan |
| release | Privacy scan, push, deploy (GitHub Pages, Vercel, Netlify…), check the live URL |

Stage 1 questions for a portfolio: target role, 3 to 5 projects to show and the one-line result of
each, tone (formal / friendly), languages, domain name, contact options, analytics yes/no, light/dark.

---

## 8. Checklist for every new repo

- [ ] `CLAUDE.md` with role, language, context, harness table, conventions, verification, safety
- [ ] `docs/brief.md` accepted
- [ ] Plan file exists and passes its check script
- [ ] Build is a script, not a series of manual edits
- [ ] Validation against known values or tests is recorded
- [ ] `README.md`, `architecture.md`, `user-guide.md` filled
- [ ] `.gitignore` covers local, generated and secret files
- [ ] Privacy scan on the working copy and on the published copy
- [ ] Lessons added to `docs/decisions.md`
