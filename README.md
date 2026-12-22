# turbo-flow

<p align="center"><img src="assets/banner.svg" alt="turbo-flow — animated banner" width="100%"></p>

<p align="center"><img src="assets/hero-pipeline.svg" alt="turbo-flow — a developer tool: the live pipeline where a builder's change travels past free deterministic checks, a reviewer from a different model family gates it, the verdict flips REVISE → APPROVED, and only a human merges" width="100%"></p>

<p align="center"><sub>the whole kit in one picture: <a href="assets/turbo-flow-infographic.svg">full feature map</a> · <a href="assets/what-turbo-flow-can-do.svg">what it can do right now</a></sub></p>

> **Code review with Turbo Flow**
> [The kit](rig-lite/) uses Bash and Python 3 to record reviews and read earlier results. To request a model review, sign in to the command line tool for your reviewer.

> For a local branch, Turbo Flow runs the configured checks before asking a model from another family to review the changes. For a pull request, the reviewer reads the diff. The gate records the verdict and leaves the merge decision to you.

Marcus Patman built [Turbo Flow](https://www.turboflow.online/) at [Adventure Wave Labs](https://www.adventurewavelabs.space/). Earlier releases set up Claude Code and Ruflo. As the models improved, we removed the orchestration tools and kept the review scripts. Read [why we simplified Turbo Flow](https://www.turboflow.online/why-turbo-flow-became-turbo-rig/) or browse the [version history](https://www.turboflow.online/versions/).

![category](https://img.shields.io/badge/category-developer%20tool-blue?style=flat-square) ![v5](https://img.shields.io/badge/version-5.5.1-blue?style=flat-square) ![gate](https://img.shields.io/badge/gate-fail--closed-4a9d63?style=flat-square) ![tests](https://img.shields.io/badge/self--tests-ALL__PASS-e0a63c?style=flat-square) ![week](https://img.shields.io/badge/audited_week-868_verdicts_%C2%B7_79%25_REVISE-c25550?style=flat-square)

[See the release PR rig-lite blocked](https://www.turboflow.online/rig-lite/#blocked-pr) for the first review verdict, the version-check fix, and the approval on the revised commit.

[Set up the open-source cross-model review gate](https://www.turboflow.online/rig-lite/) for AI coding agents, or jump to the [Claude Code setup](https://www.turboflow.online/rig-lite/#claude-code).

## Holiday Edition · 5.5.0

Leave a note before you log off. When you come back, check whether the latest review still covers the commit on GitHub.

```bash
tf doctor                         # check tools, Git identity and project setup
tf demo                           # try a failing test and a fix offline
tf spec 42                        # draft specs/issue-42.md from GitHub issue 42
tf handoff --next "Test checkout with an empty cart"
tf status --pr 52                 # compare local reviews with the PR head
tf wrapped --year 2026 --share    # print aggregate counts locally
```

Use Bash, Git and Python 3.8+. The demo runs the real gate with a simulated reviewer in a temporary repository. Use `--auto` to skip the pause. Doctor checks CLI availability without testing logins. Sign in to GitHub CLI for issue drafts, PR history and the optional PR section of a handoff. Drafts never overwrite files. Review the issue text and fill in Verification before building.

Handoff prints Markdown. It compares against the last known upstream without fetching. Review your notes before sharing. The digest and PR status use local reviews identified by repository, PR number and commit. Older records without a commit cannot confirm approval. GitHub checks and human merge decisions remain separate.

`tf wrapped` defaults to the current UTC year across your local gate log. Repeat reviews count identifiable PRs with multiple logged attempts that year. Dates reflect observed activity. `--share` omits exact dates and prints aggregates without sending anything.

## Bring your own harness

Turbo Flow bundles no agent and no orchestrator. It names harnesses by **role**, and works with any tool that reads `AGENTS.md` and can run bash:

| Role | Who | How the kit uses it |
|---|---|---|
| **Builder** | ZCode (GLM), Claude Code, Codex, Gemini, Grok | `gate.sh --builder <cli>` knows the family; anyone can build |
| **Reviewer** | Claude Code or Codex CLI — never the builder's family | the gate auto-detects and refuses same-family review |
| **Orchestration** (optional) | Ruflo, as a Claude Code mod | bring it if you want swarms — the kit doesn't care |

**ZCode builds · Claude Code reviews (Ruflo mod installed when you want orchestration) · Codex backs up the review.** That loop runs in production on this repo today: every PR since rig-lite landed (v5.0) was built by one family, reviewed by another, merged by a human.

## 🎬 The demos — the boot and the daily driver

### The boot (recorded in a fresh Codespace)

![harness boot demo](demo/harness-boot-demo.gif)

A fresh Codespace from `main` (unauthenticated): the first shell triggers the boot (no menu), **Claude Code + Codex + Ruflo install visibly**, then tmux fires with all 5 windows — each landing **inside** its harness.

### The daily driver — `tf` (one command for everything)

![tf demo](demo/tf-demo.gif)

Recorded on the same Codespace: `tf help` shows every subcommand, `tf status` gives the at-a-glance view (repo, gate verdict counts, tree health), `tf gate` fails closed without `--builder`, `tf tokens` shows the live dashboard, and `tf test` runs the full suite. The `tf` command is installed automatically in Codespaces and by `init-repo.sh` anywhere else.

## The gate survived 17 rounds of review

`rig-lite/gate.sh` was itself reviewed by a model family that didn't write it — and got **REVISE'd seventeen times** before earning APPROVED (counted from the gate's own JSONL log). The findings are exactly the class the gate exists to catch: a prompt-injection hole that let a diff approve itself, a fail-open path that skipped review entirely, a quoting bug that swallowed failing tests, a silent-reviewer misdiagnosis. Every fix became a self-test. **Builder ≠ reviewer isn't a slogan in this repo — it's the reason this script is trustworthy.** Since v5.4 the gate also enforces this discipline on itself: a PR past `GATE_ROUND_CAP` (default 3) rounds refuses round N+1 — exit `4`, the continue/park fork handed to the human — instead of quietly burning another round.

## What the kit includes

| file | what it gives you |
|---|---|
| [`tf`](rig-lite/tf) | **one command for everything** — `tf gate`, `tf test`, `tf status`, `tf wt`, `tf secrets`, `tf tokens`, `tf digest`, `tf init`, `tf protect`, `tf completion`, `tf doctor`, `tf demo`, `tf spec`, `tf handoff`, `tf wrapped`. Installed by `init-repo.sh` and by the Codespace boot. |
| [`gate.sh`](rig-lite/gate.sh) | a cross-model review gate — deterministic checks first (they're free), then a reviewer from a **different model family** must return a parseable `APPROVED` / `REVISE`. Fail-closed; never merges. `--pr <n>` gates a GitHub PR and posts the verdict as a comment; `--sweep` gates every open PR that has no verdict yet; `-C <repo>` gates another checkout. Every verdict lands in a local JSONL log the digest joins (comment fetch needs gh ≥ 2.48 for `--slurp`; older gh sweeps WARN and re-gate — the safe direction). Verdicts are **pinned to the head they gated** (`gated-head:` in the comment, commit status on that exact SHA) — new commits make the PR ungated again and `--sweep` re-gates it instead of trusting a stale approval. The reviewer may only block for defects **this diff introduces** (the PRE-EXISTING rule — identical-in-base defects are non-blocking notes). Rounds are **capped** (`GATE_ROUND_CAP`, default 3): past the cap the gate exits `4` and the continue / park / restructure fork goes to a human, not to another auto-round (`GATE_FORCE=1` overrides consciously). And on round 2+ the reviewer receives the prior round's findings as scrubbed DATA — addressed items stop coming back. |
| [`protect.sh`](rig-lite/protect.sh) | makes the gate a GitHub rule, not a promise: one command turns on branch protection with the gate's verdict as a **required status check** (`gate-verdict`, set by `gate.sh` on the exact SHA it reviewed), so `main` can't take an un-gated PR even by accident. It does **not** make merging human-only: `--require-review` demands an approving *review* (an account permission, not proof of who typed it), and any account with merge rights can still merge an approved PR — keeping merges human-only is an access-control decision (whose accounts hold merge rights) that protection can't make for you. `--dry-run` / `--status` to look before touching. Its companion workflow [`gate-check.yml`](.github/workflows/gate-check.yml) re-checks on every push and, once the gate posts APPROVED, flips the PR's own check green by itself — fork PRs get the exact one-click re-run instead, because GitHub won't link their runs to the PR. |
| [`wt.sh`](rig-lite/wt.sh) | an isolated worktree per parallel writer: `wt <name>` creates `.worktrees/<name>` + branch, `--clean` tidies up after merge. |
| [`init-repo.sh`](rig-lite/init-repo.sh) | one-command onboarding for any repo: a thin `AGENTS.md` (constitution pointer + project cheat-sheet) and the `CLAUDE.md → AGENTS.md` symlink. Never clobbers existing files. |
| [`specs/`](rig-lite/specs/) | the spec + UAT contract templates: plan before build, verify behavior against the deployed app. |
| [`digest.sh`](rig-lite/digest.sh) | one command, one file: repo health for your whole fleet — merge queue joined with gate verdicts, merged PRs, dirty/behind working copies, site liveness, stale codespaces, repo-hygiene gaps. |
| [`automations/`](rig-lite/automations/README.md) | the background tier as a portable prompt pack: 9 scheduled tasks (morning digest, security scan, memory consolidation, weekly retro, repo-hygiene pass, site sentinel, gate canary, portability canary, nightly sweep) plus two ways to schedule them. |
| [`secret.sh`](rig-lite/secret.sh) | encrypted-at-rest secrets, backend auto-detected (macOS Keychain → libsecret → age → loudly-warned chmod-600 plaintext). `set/get/rm/list` — listing shows names, never values; values never appear in `ps`. |
| [`memory.md`](rig-lite/memory.md) + [`memory/`](rig-lite/memory/) | the git-versioned memory pattern: index, decisions, gotchas, project index, inbox — agents forget, git doesn't. |
| [`tokens.py`](rig-lite/tokens.py) | live token-burn dashboard across **zcode + claude + codex + gate** — reads each CLI's local usage data read-only; `--watch` live view, `--json`, TZ-pinned fixture self-test covering every adapter (including malformed-shape rows). The first open-core drop from Turbo Rig. On macOS the default run also reads the Claude OAuth token from the Keychain and calls Anthropic's usage endpoint for plan bars — `--no-quota` skips both. |
| [`hooks/pre-commit`](rig-lite/hooks/pre-commit) | deletion guard: staged deletions print loudly instead of silently vanishing. Warn-only, fail-open. |
| [`constitution.md`](rig-lite/constitution.md) | the laws — builder ≠ reviewer, agents never merge, worktrees for parallel writers, secrets encrypted, state on disk. |
| [`self-test.sh`](rig-lite/self-test.sh) | the kit's own fail-closed test suite (hundreds of checks); says so when shellcheck-gated coverage is skipped. |

## Installation

Try this checkout with `bash rig-lite/tf demo`. The 5.5.1 maintenance release switches npm publishing to GitHub Actions trusted publishing. The curl installer selects the last checksum-verified release, which may lag npm.

The installer uses `curl`, `tar` and either `sha256sum` or `shasum`. To review pull requests on GitHub, sign in to GitHub CLI with access to the repository.

```bash
# one-liner (stages ./rig-lite from a pinned, checksum-verified release):
curl -fsSL https://raw.githubusercontent.com/marcuspat/turbo-flow/main/rig-lite/install.sh | bash

# or from npm — same kit, no clone (pin the version; same posture as the sha-pinned tarball):
npx turbo-flow@5.5.1 help
npm i -g turbo-flow@5.5.1                        # installs `turbo-flow` — same subcommands as tf

# from any repo you want to govern:
bash /path/to/turbo-flow/rig-lite/init-repo.sh   # writes AGENTS.md + installs tf, never clobbers
export PATH="$HOME/.local/bin:$PATH"              # tf lives here (init warns if not on PATH)
tf test                                            # prove the kit
tf gate --builder <your-cli>                       # gate your first change
tf status                                          # everything at a glance
```

No Codespace? Fine — it's bash. Want the 30-second container tour anyway? Open this repo in a Codespace; `postCreate` runs the self-test and installs `tf` on PATH automatically. That's the whole install surface.

## Your first five minutes in the rig

In a Codespace (or after running `bash workspace.sh`), you're inside a 5-window tmux session. Here's what to do:

### 1. Log in (once per box — the only manual step)

```
Ctrl+B 0    → jump to the claude window, type /login (browser OAuth)
Ctrl+B 4    → jump to the shell, type codex login (browser); then Ctrl+B 2
```

After that, every window opens ready for work, forever on this box.

### 2. Look around

| Keys | What you see |
|---|---|
| `Ctrl+B 0` | **claude** — reviewer when window 1 is claude-glm; otherwise use codex (window 2) to review |
| `Ctrl+B 1` | **builder** — claude-glm if wired, else claude with ruflo plugins loaded |
| `Ctrl+B 2` | **codex** — your OpenAI lane (ruflo reachable via MCP) |
| `Ctrl+B 3` | **tokens** — live burn across all three harnesses, always updating |
| `Ctrl+B 4` | **shell** — free bash for git, builds, anything |
| `Ctrl+B d` | detach (come back any time — the session survives) |

### 3. Gate your first change

The `tf` command is installed automatically in Codespaces (and by `init-repo.sh` anywhere else). In the shell window (`Ctrl+B 4`), from any branch you or an agent built:

```bash
# prove the kit works:
tf test

# gate a branch — the builder names itself (--builder is required):
tf gate --builder claude    # if claude wrote it → a non-Anthropic reviewer checks it
tf gate --builder glm       # if claude-glm wrote it → claude reviews (cross-family)

# gate a GitHub PR (verdict posted as a comment on the PR):
tf gate --pr 7 --builder codex    # codex wrote it → claude reviews

# everything at a glance:
tf status
```

The gate exits `0` (approved) or `1` (revise — fix and re-run). **It never merges; you do.**

Full command list: `tf help`

### 4. Your daily loop

```bash
tf wt my-feature             # isolated worktree for parallel work
# ... build in window 1, ask a DIFFERENT family (window 0 or 2) to read the diff ...
tf gate --builder <who-wrote-it>  # gate before the PR (defaults to --base main)
# ... push, open the PR, gate it ...
tf digest                         # fleet health: merge queue × verdicts × site liveness
```

Detached and want back in? In a Codespace, every new terminal auto-attaches. Locally: run `bash workspace.sh` again.

## Harnesses — installed by the boot, menu on demand

The kit ships no harness, and the boot no longer asks: a fresh Codespace **auto-installs the default pair (Claude Code + Codex + the Ruflo wiring)** on the first shell, visibly, then drops you straight into the tmux rig. The interactive menu is still there on demand — [`setup-harness.sh`](setup-harness.sh) — for GLM, all-of-the-above, or skip:

| choice | what you get |
|---|---|
| **Claude Code** | Anthropic login · Ruflo installed as plugins (`marketplace add ruvnet/ruflo` + console/mods) |
| **Codex** | OpenAI login · Ruflo wired through **MCP** (`~/.codex/config.toml`) |
| **GLM** | Claude Code on your **GLM Coding Plan** key (docs.z.ai, Anthropic-protocol endpoint) via a dedicated `claude-glm` launcher — plain `claude` stays your Anthropic reviewer, so builder ≠ reviewer survives by construction |

When the install finishes, you land **inside a 5-window tmux rig**: `claude` (the Anthropic reviewer) · the **builder window** — `claude-glm` when you chose the GLM path (a genuine cross-family pair with window 1), otherwise plain `claude` honestly labeled same-family (wire it later: `./setup-harness.sh --glm`), with the ruflo plugins pre-loaded (the slash commands were executed at install time — verify any time with `/plugin`) · `codex` · the **tokens dashboard** live (`rig-lite/tokens.py --watch`) · a free shell. Detach any time; the session survives (every new terminal auto-attaches to the same rig — that's the design). `TF_NO_TMUX=1` is a total opt-out: no boot install, no auto-attach. Keys are read hidden and stored with `600` permissions, and everything installs user-space (nvm + npm global prefix). The GLM path is fail-closed: a missing or incomplete `glm.env` makes `claude-glm` refuse to run rather than silently fall back to an Anthropic session. One shared surface, stated plainly: Ruflo plugins installed via the Claude/GLM paths load in **both** `claude` and `claude-glm` (they're tooling, not model — the reviewer's model stays Anthropic, so builder ≠ reviewer holds). `--claude` / `--codex` / `--glm` flags run it non-interactively.

## Where the v4 environment went

Turbo Flow v4 packaged and wired a Claude Code + Ruflo environment. Ruflo grew its own onboarding (`npx ruflo@latest init wizard`, plugin marketplace, built-in memory and console), which retired the reason a wrapper repo existed. The v4 install chain lives on in the `v1.0.1 → v4.0` tags; the v5 line is governance-first and orchestration-agnostic.

## Try the Turbo Rig public beta

[Turbo Rig](https://www.turbo-rig.com) lets you work in isolated copies of the repository and request a review before merging.

- **Deep dive** → [turbo-rig-deep-dive.vercel.app](https://turbo-rig-deep-dive.vercel.app) · **3D scene** → [turbo-rig-deep-dive-3d.vercel.app](https://turbo-rig-deep-dive-3d.vercel.app)

If you run into trouble, open an issue here with the command you ran and what happened.

## What the September audit measured

Five repositories recorded 141 merged pull requests from September 14 to 21, 2026. Turbo Rig reserves the merge decision for a person. The [audit](https://www.turbo-rig.com/evidence/2026-09-14) counted merges without verifying who performed each one.

From September 16 to 21, the gate recorded 844 model reviews and 24 automated checks. Of 868 verdicts, 687 requested changes (79.1%). A pull request could receive several verdicts. The log lists 104 distinct worktree names. It does not show how many ran at once.

## About Adventure Wave Labs

At **Adventure Wave Labs** we build Turbo Flow and Turbo Rig. Version 4 of Turbo Flow used [Ruflo](https://github.com/ruvnet/ruflo) to coordinate agents.

## Ecosystem

Built with and powers these tools — star the ones you use:

| Repo | What it does |
|------|-------------|
| [**codescope**](https://github.com/adventurewave-labs/codescope) | Single-binary code-intelligence engine for AI agents — no cloud, no DB, no Python |
| [**secret-scan**](https://github.com/adventurewave-labs/secret-scan) | Rust secret scanner — obfuscation detection, up to ~1,200 files/sec measured |
| [**Sentinel**](https://github.com/marcuspat/Sentinel) | Deny-by-default agentic sysadmin: Investigate → Plan → Approve → Act in Rust |
| [**netrain**](https://github.com/marcuspat/netrain) | Matrix-style network monitor in Rust |
| [**gate-run**](https://github.com/adventurewave-labs/gate-run) | Rust edge tools for gated flows — **gate-run** wraps gate.sh's exit contract so the push runs inside the verdict (a pipe can never ship a REVISE); **strand** finds commits stranded by early merges — merge-commit and squash aware |

Orchestration, when you want it: [Ruflo](https://github.com/ruvnet/ruflo) as a Claude Code mod.

## Stay Connected

If Turbo Flow ships value for you, follow [@marcuspat](https://github.com/marcuspat) on GitHub — agentic tooling, Rust crates, and open-source infra drop regularly.

[![Follow @marcuspat](https://img.shields.io/github/followers/marcuspat?label=Follow%20%40marcuspat&style=social)](https://github.com/marcuspat)

## License

MIT — Copyright (c) 2025-2026 Adventure Wave Labs
