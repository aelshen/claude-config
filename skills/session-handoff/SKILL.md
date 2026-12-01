---
name: session-handoff
description: "Write or update a handoff record so the next session (or person) can resume without re-deriving what you already know. Use when context is filling, when a chunk of work closes, before switching projects, or when asked to hand off. Triggers on: hand off, handoff, write up where we are, context is full, wrapping up, before I lose this session, catch up the next session, what's the state."
---

# Session handoff

A handoff is not a summary of what happened. It is the smallest set of facts that
stops the next session repeating your mistakes. Write for a competent stranger who
has the code and the git history and none of your memory, and who will otherwise
re-litigate decisions you already settled.

## Where it goes

Durability first, because a handoff that dies with the machine is worse than none:
someone trusted it.

1. If the repository has a working-notes directory that is tracked, put it there.
2. Otherwise `HANDOFF.md` at the repository root.
3. Only outside the repository if the work spans several repositories, and then say
   in each repository's README where it lives.

**Check the file is not ignored before you write to it.** Run
`git check-ignore -v <path>` and `git status --short <path>`. Scratch directories,
`.superpowers/`, anything under a `data/` rule, and most dotfolders are
ignored, and a handoff nobody can pull is a handoff nobody reads. If the right home
is ignored and you cannot change that, write the durable summary somewhere tracked
and leave the working notes where they are, with a pointer.

## What to write

Append a dated section. Never rewrite history: a superseded entry with a line saying
it was superseded is more useful than a clean file, because it tells the reader which
way the thinking moved.

Seven things, in this order. Skip a heading only when it has nothing in it.

**State.** What is done, what is in flight, what is untouched. Name branches and
commit hashes, because a hash survives a description. Say whether everything is
pushed and clean. Mark every piece of unfinished work **RUNNING** (a process, job or
build is working on it now: name it and how to check it) or **QUEUED** (nothing is
working on it). Never let planned work read as if it were under way: an owner who
reads "verb builds next" as "verb builds going" loses a day (arabayya, 2026-12-01).

**Board.** What the board review below found and what you changed: cards moved,
issues closed or opened, comments posted. One line if it was already in step.

**Decisions and why.** The reasoning, not the outcome. "We reverted X because it
measured worse on every axis and the measurement that settled it was Y" stops the
next session rebuilding X. An outcome without its reason gets reversed by the next
person with a good idea.

**Numbers, and which are stale.** Any figure you quote, with what produced it and
when. If a change has invalidated earlier figures, say so explicitly and in the same
place they appear. The most expensive failure in a long project is a number that
outlived the code that made it.

**Traps.** Environment facts that cost you time and are invisible in the code: a
service that must be stopped before a rebuild, a lock, a plan limit, an ignore
marker that does not exclude what its name implies, a process that must never be
killed by port. Each one is time the next session does not lose.

**Open and deferred.** What is unresolved, what was deliberately not done.
"Deliberately not done" prevents someone helpfully doing it.

**Next.** The first concrete action, specific enough to start without deciding
anything. Not "continue the migration" but "run X, expect Y, then Z".

## Before you write

Do not describe state you have not checked this turn. Verify, then write.

```bash
git -C <repo> log --oneline -3
git -C <repo> status --short
git -C <repo> rev-list --left-right --count @{u}...HEAD   # ahead/behind
```

Check any service the work depends on is actually up, and say so with the command
you ran. "The API is running" ages badly; "`curl -s -o /dev/null -w '%{http_code}'
localhost:8000/health` returned 200 at 14:20" does not.

## Review the ticket board (required)

A handoff that leaves the board stale hands the next session a wrong picture: cards
"In progress" that nobody is working on, issues finished but open, work with no issue
at all. After a handoff these are rarely tidied, so do it every time, before writing,
in any repo with `.github/board.env` (the `project-tracking` skill has the commands;
a repo without one skips this section).

1. `scripts/board.sh sync`, then `sync --apply` for the drift it finds.
2. Every card **In progress**: is something running on it, or a branch with commits?
   A branch (or another session's worktree) means someone owns it: leave the card.
   Move it back to Ready only when you know the work stopped (you stopped it, or the
   branch was deleted or merged), and say so.
3. Every card **In review**: is its PR open? After a merge, the issue goes to Done and
   is closed only if its acceptance is all met and no other PR for it (`Refs #N`) is
   still to come; otherwise back to In progress or Ready. A PR closed unmerged sends
   the card back.
4. Every issue you **touched this session**: right column, acceptance boxes ticked for
   what is done, and a short comment with the state (what landed, what is left, the
   PR or commit). Close an issue only when all its acceptance is met and no other PR
   for it (`Refs #N`, multi-PR work) is still open.
5. Work you did that has **no issue** and needed one: open it (a retro `type:chore`
   for ops), so the next session can find it. Work the tracking standard exempts
   (`no-issue`: handoff notes, dependency bumps) stays without.
6. Every ticket whose work your **Next** section starts: open, on the board, with a
   priority, in Ready, or In progress if something runs on it or its branch exists.
   A ticket Next only reviews or merges stays In review.
7. Follow-ups you noticed: filed as Backlog issues with a priority, not only listed in
   the handoff.

Record the result under **Board**. Pace the calls (`gh` shares one hourly quota across
sessions): one `sync`, then single moves, never a loop. If GitHub is unavailable or the
quota is spent, write the handoff anyway from verified local state and list under
**Board** what is still to check or move: the review never blocks saving the notes.

## Make the next session find it

Writing the handoff is half the job. Nothing reads it automatically, and a handoff
with no pointer is a file nobody opens.

Two places load by themselves and both are keyed to the working directory, which is
also how the next session knows *which* handoff is theirs:

- **Project memory.** `~/.claude/projects/<slug>/memory/MEMORY.md` is loaded at
  session start for sessions launched in that directory. Add or update a one-line
  entry pointing at the handoff's path. This is the most reliable mechanism and the
  cheapest to maintain.
- **`CLAUDE.md` in the repository**, if one exists, which is loaded as project
  instructions. A single line naming the handoff is enough.

Add the pointer in the same turn you write the handoff. If neither mechanism is
available, say so to the user and tell them the path, so the knowledge at least
lives with a person rather than nowhere.

## Resuming from one

When a session opens on work you did not do, or the user asks where things stand,
read the handoff before acting. Then treat it as evidence rather than truth: it was
accurate when written and the repository has moved since. Re-run the state checks
above and, in a repo with `.github/board.env`, `scripts/board.sh sync` (a dry run),
and reconcile. When the user only asked
where things stand, report the drift rather than fixing it; tidy the board when you
take up the work. Where the document and the repository disagree, the repository
wins and the document needs a correction, which is itself the first useful thing you
can do in that session.

## Quality bar

Before finishing, read it as the stranger. If any sentence would make them ask "says
who?", add the evidence or cut the sentence. Two specific failures to check for:

- **Asserted verification.** "Tests pass" without the command and the counts. If you
  did not run it this turn, say when it was last run.
- **A claim you inherited.** If a figure came from someone else's report and you did
  not check it, attribute it. Handoffs are where unverified claims become facts.

Then say, in one line to the user, where you wrote it and what the next session
should do first.

## When not to use this

A handoff is for work that outlives the session. Do not write one for a task that
finished cleanly with nothing outstanding, and do not use it as a progress report
for someone watching you work. If everything is done, pushed, and there is no next
action, say that in the conversation instead.
