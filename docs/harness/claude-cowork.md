# pstack in Claude Cowork and claude.ai

A pstack plugin installed from claude.ai runs in three places. Each one runs Claude Code inside, so read the [Claude Code adapter](./claude-code.md) first. This file lists only what differs.

| Where | What applies |
| --- | --- |
| Claude Code in a terminal, and the Code tab of the desktop app | The Claude Code adapter, as written. |
| A cloud session at claude.ai/code | The Claude Code adapter. The machine is new each session, so treat the model rule as in Cowork below. |
| Cowork | The Claude Code adapter, then the tables below. |
| Chat | Plugins do not run in Chat. Tell the user to switch to Cowork or Code. |

The Cowork rows were read from the desktop app's code in November 2026. They are inferred, not tested in a live session. When a row disagrees with the tools the session lists, trust the session and say so.

You are in Cowork when the session has no `Bash` tool and has `mcp__workspace__bash` instead, or when the working directory is not a project folder.

## Tools

| Claude Code | Cowork |
| --- | --- |
| `Agent` | `Agent`, which the session may list as `Task`. Use the name the session lists. A session with neither has no subagents, so do each delegated step yourself, one after another. |
| Subagents run in the background by default | Background subagents are blocked. Never pass `run_in_background`. To run workers in parallel, put the `Agent` calls in one message and wait for all of them. |
| `Bash` | `mcp__workspace__bash`. It runs in a Linux VM, not on the user's computer. |
| `WebFetch` | The fetch tool under `mcp__workspace__`, when the session lists one. |
| `TodoWrite` | `TaskCreate` and `TaskUpdate` when the session has no `TodoWrite`. With neither, keep the list in your reply. |
| `Workflow`, `Monitor` | Absent. Skip with the line below. |
| `/pstack:<name>` | The same. Cowork shows plugin commands as skills. |

## Shell and files

- The session does not start in the user's folder. The folders the user selected are attached directories. Use absolute paths in file tools.
- The shell sees those folders at a different path, under `/sessions/<name>/mnt/`. Run `ls` there before you pass a path from a file tool to the shell.
- The VM reaches only the domains allowed in Settings, under Capabilities. `gh`, `git push`, and package installs can fail for that reason. When one fails, skip the step with the line below and name the domain the user needs to allow.
- `isolation: "worktree"` needs a git repository. Try it with one worker before you fan out. If it fails, run the workers one at a time in the user's folder.
- A plugin's files are read-only. Never write into `<pstack>`.

## Models and setup-pstack

Cowork does not read `~/.claude`. So `~/.claude/rules/pstack-models.md` never loads, and a file written there is gone when the session ends.

- Skip `setup-pstack` with the line below.
- For each role, take the skill's default slug and map it with the Models table in the Claude Code adapter.
- When the `Agent` tool rejects `model` or `effort`, omit the field and say so.

## Paths

| Claude Code | Cowork |
| --- | --- |
| `.claude/skills/`, `~/.claude/skills/` | Cowork loads skills from the claude.ai account, not from these folders. When a step writes a new skill, write it into the user's folder and tell the user to upload it in Customize. |
| `CLAUDE.md`, `AGENTS.md` | Read them from the user's folder yourself. Do not assume the session loaded them. |
| Transcripts in `~/.claude/projects/<slug>/` | In the shell, look for `$HOME/mnt/.claude/projects/*/*.jsonl`. If none exist, say that transcripts are unavailable and go on. |

## Skipped steps

Use the skip rule from the Claude Code adapter, with this line: `Skipped in Cowork: <step>. <reason>.` Everything that adapter lists as Cursor-only is skipped in Cowork too.
