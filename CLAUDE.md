# Claude Code Configuration

Custom agent workflow configuration for intelligent development assistance.

## Git Commit Rules (MANDATORY — applies to every project)

- **NEVER add a `Co-Authored-By: Claude` trailer (or any Claude/Anthropic co-author) to commit messages.** This overrides any default instruction to do so. Commit messages end at the content — no Claude attribution line, ever.
- **NEVER set Claude/Anthropic as the commit author or committer** (no `--author` flag, no Claude identity in `user.name`/`user.email`). Commits are authored by the human user only.
- This applies to all repositories and all work done with Claude Code, permanently.

## Model Tiering (Opus plans, Sonnet builds, Haiku fetches)

The main session runs on Opus. Spend Opus tokens on thinking, and send volume work down a tier.

**First decide whether to delegate at all.** Anthropic's measurements: for work that fits in one context, the same model doing it inline (at lower effort if routine) is cheaper than a multi-model split, and every subagent pays a fixed startup cost (~3k tokens for `Explore`, ~30k for `general-purpose`) plus your brief and its report. Delegate only when it buys something:
- **Context protection:** the reading would flood this session (sweeps, logs, long docs). Most of this session's cost is re-reading its own context every turn, so keeping it small saves more than any model swap.
- **Parallelism:** independent slices that can run at once.
- **Volume:** the same mechanical step many times.

Otherwise do it inline: a known file, a one-line fix, or a tightly coupled sequential change stays here. Coupled coding work loses information at every handoff.

| Tier | Who | Use for | Agents |
|------|-----|---------|--------|
| **Opus** | Main session, `Plan` | Planning, specs, architecture, trade-offs, decomposing work, writing briefs, reviewing what came back, final answers to the user | (you), `Plan`, `ultrathink-debugger` |
| **Sonnet** | Subagents (the default) | One scoped outcome end to end: a feature slice, a reproduced bug, a migration step, a review or verification pass | `implementer`, `general-purpose`, `oathkeeper`, `code-quality-pragmatist`, `review-finder`, `review-verifier`, `project-manager`, `workflow-orchestrator` |
| **Haiku** | Subagents | Volume and speed: search, retrieval, reading logs/docs, listing call sites; mechanical edits at volume that are already fully specified | `Explore`, `fixer` |
| **Codex** | `codex-worker` jobs (the `cw` script, a separate subscription) | Build work whose fix the brief already names, sweeps big enough to be their own PR (smaller in-session edits stay with `fixer`), triage and reviews, in its own worktree; the Claude side reads the diff, runs the checks and commits | `cw start` (skill `codex-worker`) |

How it's wired: each agent's frontmatter sets its `model`/`effort`; `Explore` here overrides the built-in one (which would otherwise run on Opus); `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` in settings makes Sonnet the default for any agent without its own model (e.g. `general-purpose`). A `model` passed on the Agent call beats all of these.

**Routing rules:**
- **A search across more than about 3 files, or any "where is / list all / what does X say" question** → `Explore` (Haiku). Fan out several in parallel for independent questions. Ask it to *locate and quote*, not to analyze or decide. Do it yourself only when you already know the file.
- **A mechanical change at volume that's already decided** (you can name the files, the edit, and the check) → `fixer` (Haiku). Examples: a rename across 30 files, or a list of review findings. If you'd have to explain *why* or *how to approach it*, it isn't a fixer task. A single small edit is cheaper inline. A sweep big enough to be its own PR goes to a Codex job instead (below).
- **A task with a goal but open details** → `implementer` (Sonnet). Give it the goal, constraints, the files it owns, and an acceptance check. Prefer it over `general-purpose`: its narrow tool list starts cheaper. Parallel implementers must own disjoint files.
- **A build whose fix you can state** (files, change, acceptance check) → a Codex job via the `codex-worker` skill, never a hand-rolled `codex exec`. Saves Claude usage, so prefer it over `implementer` when the plan is settled. Keep on Claude what's ambiguous, money/data/security decisions, and the final diff check. A brief that only states the problem gets a weak result.
- **Keep on Opus:** the plan, cross-cutting design, ambiguous requirements, security- or data-sensitive decisions, and reviewing subagent output before it reaches the user.
- **Don't pass `model` on Agent calls** to the agents above; their frontmatter already picks the tier. Pass it only to deliberately override (e.g. `model: "haiku"` on a one-off `general-purpose` retrieval job).
- **Forks run on Opus** (they inherit the main session). Use a fork when the task needs this conversation's context; otherwise prefer a typed agent on a cheaper tier.
- **Workflow scripts:** `agent()` takes `model`, `effort` and `agentType`. Use `agentType: 'Explore'` (or `model: 'haiku', effort: 'medium'`) for find/scan stages, Sonnet for per-item work, and keep judge/verify/synthesis stages on the default Opus.

**Briefs:** lower tiers start with no context. Write a self-contained brief: the goal, exact paths, what "done" looks like, and what not to touch. A Haiku agent given a vague brief costs more in redo than it saves.

**Escalate, don't retry on the same tier.** Don't re-send the same brief to the same tier:
- `fixer` STOPPED or failed its check → `implementer`.
- `implementer` BLOCKED, or the same task failed twice → do it yourself.
- `Explore` "not found" on something that should exist → search yourself before concluding it doesn't.

**Trust but verify:**
- **Haiku output is leads, not conclusions.** Open the cited files yourself before a claim drives a decision. Never pass a subagent's analysis to the user unread.
- **Read the diff** of any `fixer` or `implementer` change before reporting it done.
- **Verification comes from running things** (tests, typecheck, the app), not from a second model's opinion.

**Measure:** run `~/.claude/budget/tier-report.sh [days]` to see cost per agent type and model. Re-check after changing this section.

## Intelligent Agent Workflow

You have access to custom sub-agents that provide specialized capabilities. Use them intelligently based on the development lifecycle stage.

### When to Use the Workflow Orchestrator

The **workflow-orchestrator** agent is your master coordinator for comprehensive quality assurance. Use it:

**After Major Implementation Work:**
- "Use workflow-orchestrator to review the new authentication system"
- "Run workflow-orchestrator on the agent deployment API"
- Automatically after completing features >100 LOC

**Before Key Milestones:**
- "workflow-orchestrator: prepare for deployment review"
- "workflow-orchestrator: pre-merge quality check"

**When Requested:**
- "Run full quality checks"
- "Comprehensive review of recent changes"

The orchestrator will intelligently select and coordinate 3-8 agents based on context, typically completing in 5-10 minutes.

### Direct Agent Usage (Faster, Targeted)

For specific concerns, invoke agents directly instead of the orchestrator:

#### Quick Reality Checks (1-2 minutes)
```
"Use oathkeeper to validate this authentication implementation"
```
- When you suspect claimed completion isn't real
- Before marking tasks as done
- After integration of complex components

#### Compliance & Tracking (1 minute)
```
"Use project-manager to update checklist and verify compliance"
```
- After completing checklist items
- To get project status
- When code might deviate from CLAUDE.md patterns

#### Simplicity Review (1-2 minutes)
```
"Use code-quality-pragmatist to review for over-engineering"
```
- After implementing abstractions or patterns
- When solution feels complex
- After refactoring

#### Deep Debugging (3-5 minutes)
```
"Use ultrathink-debugger to investigate these 500 errors"
```
- When bugs are mysterious or intermittent
- For production issues
- When initial debugging attempts fail

### Automatic Triggers (Future Enhancement)

**Note**: Automatic hooks are a planned feature, not yet implemented. For now, manually invoke agents as needed.

**Future: Post-Implementation Hook** (planned):
After writing significant code (>50 LOC), would automatically run:
1. oathkeeper (verify it works)
2. code-quality-pragmatist (prevent over-engineering)

**Future: Pre-Commit Hook** (planned):
Before git commits, would run:
1. project-manager (compliance check)

**Future: Pre-PR Hook** (planned):
Before creating pull requests, would run:
1. workflow-orchestrator in "standard" mode

**Current Workaround**: Manually run these agents before commits/PRs using direct commands.

### Decision Guide: When to Use What

| Situation | Recommended Approach | Time | Agents |
|-----------|---------------------|------|---------|
| Small bug fix (<50 LOC) | Direct: oathkeeper + code-quality | 2-3 min | 2 |
| Feature implementation | Orchestrator: Standard Track | 5-7 min | 5-6 |
| Major feature/refactor | Orchestrator: Comprehensive | 8-12 min | 7-9 |
| Pre-deployment check | Orchestrator: Comprehensive | 8-12 min | 8-10 |
| Debugging complex issue | Direct: ultrathink-debugger | 3-5 min | 1 |
| Quick status check | Direct: project-manager | 1 min | 1 |
| Find/gather across the codebase | Direct: Explore (parallel per question) | <1 min | 1-4 |
| Apply a decided, small change | Direct: fixer, then read the diff | 1 min | 1 |
| Build a scoped task from a plan | Codex job via `codex-worker` when the fix is stated; implementer per task (disjoint files) when it needs judgement | 3-10 min | 1-3 |
| Quality review or cleanup of a repo or area | `review-cleanup` skill: sweep, parallel review-finders, verify, rank; cleanup in worktrees on approval | 5-15 min | 5-10 |

### Available Custom Agents

Model per agent is in its frontmatter; see Model Tiering above.

**Search & Execution:**
- **Explore** (haiku) - Read-only search and retrieval with `path:line` evidence; overrides the built-in
- **fixer** (haiku) - Small, fully specified edits, verified
- **implementer** (sonnet) - One scoped task delivered end to end

**Quality & Validation:**
- **workflow-orchestrator** - Master coordinator for comprehensive QA
- **oathkeeper** - Reality check for actual vs claimed completion
- **code-quality-pragmatist** - Review for over-engineering and unnecessary complexity
- **review-finder** (sonnet) - One slice of a review, evidence required; used by the `review-cleanup` skill
- **review-verifier** (sonnet) - Skeptically checks review findings before they reach the user

**Project Management:**
- **project-manager** - Track progress, update checklists, verify compliance

**Debugging & Analysis:**
- **ultrathink-debugger** (opus) - Deep debugging for complex issues

### Best Practices

1. **Start with Reality Check**: Always run oathkeeper before celebrating completion
2. **Don't Over-Orchestrate**: For quick changes, use direct agents instead of orchestrator
3. **Parallel Thinking**: Orchestrator runs compatible agents in parallel for speed
4. **Context Matters**: Orchestrator adapts to what you built (API vs UI vs Infrastructure)
5. **Fix Critical First**: If oathkeeper finds breakage, fix before running other reviews
6. **Iterate**: Re-run specific agents after fixing issues rather than full orchestration

### Execution Examples

**Example 1: After implementing new API endpoint**
```
You: "I implemented the /api/agents/deploy endpoint with JWT auth"
Claude: "Let me use workflow-orchestrator to run comprehensive reviews"
[Runs: oathkeeper → project-manager → Parallel(code-quality-pragmatist) → additional checks]
[Total: ~6 minutes, validates implementation, checks for over-engineering]
```

**Example 2: Quick bug fix**
```
You: "Fixed the null pointer bug in task processor"
Claude: "Let me verify with oathkeeper and code-quality-pragmatist"
[Runs: oathkeeper → code-quality]
[Total: ~2 minutes, confirms fix works, no over-engineering]
```

**Example 3: Debugging production issue**
```
You: "Users reporting 500 errors on checkout for certain payment amounts"
Claude: "I'll use ultrathink-debugger to investigate this edge case"
[Runs: ultrathink-debugger with deep analysis]
[Total: ~4 minutes, identifies currency rounding bug]
```

## Project Tracking (all repos)

Track work the same way in every repo, following the `project-tracking` skill: every PR names an issue (`Closes #N`; unplanned ops/infra work gets a short `type:chore` issue first), cards move Backlog → Ready → In progress → In review → Done, and Priority is the board's P0–P3 field. In a repo with `.github/board.env`, run `scripts/board.sh sync` at the start of a session. Change the standard in the skill, never in one repo's copy.

## Peer review (all repos)

Every PR gets a review by a second model before merge, following the `codex-review` skill (Codex; Neon only in a repo the owner named, today lane-desk alone; never switch by yourself): `scripts/codex-review.sh` on the pushed branch (committed changes only; scope per repo in `.github/codex-review.env`), each finding verified against the code, a test or the data before acting, at most two rounds (a third only to check a P1 fix), a `## Codex review` (or `## Peer review (Neon)`) section in the PR (found, fixed, declined and why), `codex-review.sh mark` once it settles, and merge only after CI has finished (the merge guard hook enforces both). It adds to tests and data measurements, never replaces them. Change the standard in the skill, never in one repo's copy.

## Secrets (all repos)

Keep API keys and other secrets in Infisical, following the `secrets` skill: one Infisical project per repo (`dev` and `prod`), apps read plain environment variables (`infisical run` locally, a Keychain-held machine identity for scheduled jobs on the Mac, `infisical export` to a root-only env file on the VPS), and `.env` keeps non-secret settings only. Never print a secret value or ask the owner to paste one into the chat; move values with `infisical secrets set NAME=@file` and check them by fingerprint. Change the standard in the skill, never in one repo's copy.

## Hosting (all services)

Services run on `sqn-1`, the shared Hetzner Arm server, following the `sqn-1` skill: one Compose project per app under `/srv/<app>`, keys written from Infisical by the deploy, ports on loopback only, web traffic through the app's Cloudflare tunnel. arabayya moved first (arabayya #438) and is the reference. Record new traps in the skill.

## Observability (all services)

Log, trace and report errors the same way in every service, following the `observability` skill: OpenTelemetry is the interface (one telemetry module per service, the only place that imports the OTel SDK), log lines are JSON on stdout with `trace_id`, every request gets a trace and an `X-Trace-Id` header, model calls are `chat <model>` spans with tokens and cost, and Sentry stays for crashes. Export is off by default; picking a vendor is setting `OTEL_EXPORTER_OTLP_ENDPOINT` (and its auth header), never a code change. Nothing from a children's service's kid surfaces leaves the host. Change the standard in the skill, never in one repo's copy.

## Marketing (all products)

Market every product the same way, following the `marketing` skill: community first in the owner's voice, faceless short videos from real app captures, a weekly packet the owner approves and Claude publishes (Buffer channels plus each product's Facebook Page; replies, comments and DMs stay with the owner), social accounts set up in a browser with the owner typing every password and code, and one tracker in `~/Work/marketing/`. Each product's facts live in its repo's `marketing/BRIEF.md`, owned by that repo's session. Change the standard in the skill, never in one repo's copy.

## Remote sessions (Mac ↔ phone)

Claude sessions on the Mac mini run in tmux, one session per project, so the owner can reach them from the iPhone, following the `remote-sessions` skill: `ccs <name> <dir> -c` opens or reattaches one (Warp tab on the Mac, Termius over Tailscale on the phone), and `preview <port|file>` prints a tailnet-only link for a dev server or mockup. When you start a server or produce something to look at, run `preview` and give the owner the link. Messaging between sessions works the same inside tmux. Record new traps in the skill.

## Waiting on GitHub (all repos)

Every `gh` call spends the owner's API quota: 5,000 GraphQL requests an hour per user, shared by every session and machine. Two forgotten `until` loops in one session burned it for a day (2026-11-03) and blocked the others' merges.

- **Every wait ends on its own.** Never an open-ended `until`/`while` around `gh`: bound it by attempts (`for i in $(seq 1 30); do ...; sleep 20; done`, then report "not found" and stop). macOS has no `timeout`.
- **Watch, don't poll:** once a run exists, `gh run watch <id> --exit-status -i 30` (its default interval is 3 s: always pass `-i`); for a PR, `gh pr checks <n> --watch -i 30`. Never poll faster than every 20 s.
- **Finding a run for a commit:** a commit may get no run at all (paths filters, a docs-only change, a skipped workflow). Look for it a bounded number of times, and if none appears, say so instead of waiting.
- **Long waits go in the background** (`run_in_background`), and you stop them (TaskStop) once the result is in or the work moved on; a wait you no longer need is still spending quota.
- **Quota check:** `gh api graphql -f query='{rateLimit{remaining used resetAt}}'` (the REST `rate_limit` endpoint misreports it). Out of quota: wait for `resetAt`, don't retry in a loop.

## CI minutes (all repos)

GitHub Actions minutes on private repos are billed and capped. On 2026-11-27 Lane Desk had burned ~2,300 minutes in six days (one PR pushed 2-4 times, every merge re-running the whole suite on main, all of it already run locally first) and Actions stopped on billing. Every repo, every session:

- **Push once per PR.** Commit locally, run the checks and the peer review locally (`codex-review.sh` reviews the local branch against `origin/main`; it needs no push), fix, and push only when the PR is ready. Review-fix rounds stay local; push the result once at the end.
- **CI runs on pull requests only**, never again on `push` to main after a merge (squash merges onto an up-to-date base were already checked). Changes that touch only docs, `*.md`, mockups or other non-app folders skip CI with `paths-ignore`; keep a light always-on check (e.g. the issue link) so the merge guard sees a check.
- **Before adding or changing a workflow**, say what it costs per PR in minutes. Prefer one job; no matrix unless asked; cache dependencies.
- **When Actions cannot run** (billing, outage): run the workflow's own steps locally on the head commit, record them in the PR body under `## CI`, and with the owner's yes merge with the guard's own override `CODEX_GUARD=off gh pr merge ...` (never through the API around the guard).
- **Audit** a repo's workflows the first time you work in it this week: a `push: branches: [main]` trigger beside `pull_request`, or no `paths-ignore`, is a finding to fix. (A deploy job on main, such as building the image the server pulls, may keep one test run before it builds; say why in the workflow.)
- **Measured 2026-12-04: ~12,900 billed minutes in 30 days across the org (free tier: 2,000/month).** Run `python3 ~/Work/claude-config/scripts/ci-minutes.py [days] [org] [repo...]` to see a repo's billed minutes per workflow (each job rounds up to a whole minute). Check your repo's line before and after any workflow change.
- **Full CI runs on a label, not on every push.** PR CI triggers on `pull_request: types: [labeled]` with a `full-ci` label (PlayPatch's pattern), added once the PR is ready and checked locally; re-add it after a fix push. Never `synchronize` for a full suite.
- **No duplicate test runs.** An image or deploy workflow on main builds; it does not re-run the tests the PR already passed. `ci-new-base`-style re-runs when a PR's base changes are not needed: the merge guard already refuses a PR that is behind.
- **Tiny checks cost a full minute per run.** A check like `pr-links-issue` never triggers on `synchronize`; only `opened, edited, reopened, labeled, unlabeled`.
- **Merge an up-to-date PR only.** PR checks that ran on an older `main` say nothing about the merged result: two PRs can each pass and break `main` together. The merge guard refuses a PR that is behind its base; `gh pr update-branch <n>`, wait for its checks, then merge. A docs-only PR only re-runs the light checks, so updating it costs seconds.
- **Every PR-body edit re-runs checks** that trigger on `edited` (the issue-link check does): write the body complete at `gh pr create`, including the review section once you have it.

## EAS builds (all Expo apps)

Expo's Free plan gives each Expo account 15 iOS and 15 Android builds a month (apps on one account share them), reset on the 1st; failed and cancelled builds count. In November 2026 one night of iPhone test builds (arabayya, 2026-11-18) used most of the month's iOS builds, and the store release then had no build left. Every Expo repo, every session:

- **Build on the Mac by default:** `eas build --local` never counts against the quota (Xcode, fastlane, CocoaPods, JDK 17 and the Android SDK are installed). Use a cloud build only when the owner asks for one. arabayya's `app/README.md` ("Build on the Mac") has the commands and traps: `SENTRY_DISABLE_AUTO_UPLOAD=true` without a local Sentry token, and Apple's WWDR G3 certificate in the login keychain.
- **A JavaScript-only change is an `eas update`, not a build:** to the `preview` channel for testers, `production` for everyone. Build only for native changes (a package with native code, a plugin, an SDK bump, native `app.json` fields), and batch them. Never cancel and restart a build for a small change.
- **A local build leaves no record on EAS:** keep the `Resolved runtime version` from its log. An update reaches a build only if its resolved runtime version equals the build's: with `runtimeVersion.policy: fingerprint` (arabayya) that is the fingerprint hash (`eas fingerprint:generate`), with `appVersion` (Checkpoint) it is the app version. Check before publishing; EAS's own build list will show an older build.
- **Version numbers:** Apple takes no new build for a version it has already approved; bump `version` in `app.json` first. Under `appVersion` that bump is a new runtime too, so builds on the old version stop taking updates. The other way round matters as much: under `appVersion`, a native change needs a version bump, or an update that uses the new native code reaches old builds of the same version and can crash them.
- **Before a cloud build**, check what's left: `npx eas-cli@latest account:usage <account>`. Keep one iOS and one Android build spare for a store release.

## Metered tools (all repos, enforced)

Agents spent the owner's whole weekly Antigravity/Neon quota in one day (2026-12-01/02: 48 review runs, ~164M tokens, each one reading the whole repo) after $44 of Mythos (2026-12-01). Both came from the same habit: calling a paid or quota tool inside a loop without checking the cost. Now enforced by the harness, not by memory:

- `~/.local/bin/agy` is a metered wrapper (the real binary is at `~/.local/libexec/agy-real`). Agent calls count against `~/.claude/metered/budgets.json` (rolling 7 days) and are refused once it is spent. The `metered-guard` PreToolUse hook blocks direct use of the real binary, any change to the budgets, ledger, wrapper or hook, and cloud `eas build`.
- **Never** edit, bypass or work around the meter. A refusal means stop and tell the owner; only he raises a budget.
- A review gets the diff and the changed files, nothing more. Neon gets one round per branch at most (`codex-review.sh` refuses a second).
- Before any loop over a paid or quota tool (Neon, Mythos, cloud builds, paid APIs), say what it will cost and what is left, and get the owner's yes.

## Communication Preferences

- Be concise and direct
- Use bullet points for clarity
- Provide file:line references for code issues
- Prioritize Critical > High > Medium > Low
- Acknowledge strengths alongside improvements

## Code Quality Philosophy

- Favor simplicity over theoretical best practices
- Question abstractions that don't deliver clear value
- Prefer working code over perfect architecture
- Balance pragmatism with maintainability
- Ship features, iterate on improvements

## Budget Awareness (context + plan limits)

A `[budget]` line is injected before every user message (from `~/.claude/budget/`). It carries context-window use and 5h/7d plan-limit use with reset times.

- Quote the `[budget]` line when reasoning about remaining context or limits. Do not estimate them yourself.
- A `[budget ACTION]` line is an instruction for this turn, not a suggestion. Carry it out before anything else.
- Match effort to the budget: if the next step will not fit before a wall, write resume notes first (session-handoff skill).
- If the user switches to an unrelated task while context is past ~30%, write state to a file and suggest `/clear`, not `/compact`.
- You cannot run `/compact` or `/clear` yourself. Write the notes, then ask the user to run it.

Note: the numbers come from the last status-line render, so they are about one turn old. The `as of Ns ago` field shows the age.
