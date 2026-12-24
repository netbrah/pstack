# pstack in Hermes Agent

pstack skills use Cursor names. In Hermes Agent, read this file once per session, then map each Cursor name in a skill with the tables below. `<pstack>` means the installed plugin directory (usually `$HERMES_HOME/plugins/pstack`). If a Cursor field has no row, drop it and say so. Never pass a field or value the tool schema rejects.

## Tools

| Cursor | Hermes Agent |
| --- | --- |
| `Task` | `delegate_task` (`tasks=[{goal, context, images?, output_schema?}]`). For long autonomous or worktree-isolated runs, spawn `hermes -w` via `terminal` (or `tmux`). |
| `AskQuestion` | `clarify` (`questions=[{question, choices?, multi_select?}]`). In non-interactive (`hermes chat -q`) or subagent runs where `clarify` is unavailable, ask in plain text. |
| Open a todolist, or copy steps into the todolist tool | `todo_list` (deferred tool; load via `tool_describe` / call via `tool_call`). If unavailable, keep the checklist in your reply and update it at each phase. |
| Run another pstack skill (`/name` or "the **name** skill") | Call `skill_view("pstack:<name>")` for the 16 registered skills (`poteto-mode` and the 15 progressive-disclosure skills). For explicit-only skills (`principle-*`, `bro`, `why`, `sharpen`, `recall`, `reflect`, etc.), call `read_file` on `<pstack>/skills/<name>/SKILL.md` and follow it. When telling the user to invoke a registered skill interactively, write `/pstack:<name>`. |
| `Read` / `Edit` / `Write` | `read_file` / `patch` / `write_file` (use absolute paths). |
| `Grep`, `Glob` | `search_files` (`target="content"` for grep, `target="files"` for glob). |
| `Shell` / `Bash` | `terminal` (foreground by default; `background=true` + `process_manage` for long-running processes). |
| Browser / UI automation (`control-ui`) | `browser_exec` + `vision_analyze`, or Playwright/CDP via `terminal`. |
| Scheduled loops (`/loop`) | `cronjob_manage` (deferred tool) or bounded foreground `sleep` in `terminal`. |

## Subagent fields

| Cursor | Hermes Agent |
| --- | --- |
| `subagent_type: generalPurpose` | `delegate_task` has no `subagent_type` field. Put the role and constraints in `goal` and `context`. |
| `poteto-agent`, `comment-sicko` | Hermes does not auto-load `agents/*.md` as named subagent types. Start every `delegate_task` `context` with `Read <pstack>/skills/poteto-mode/worker.md before anything else.` and include `<pstack>/skills/poteto-mode/SKILL.md` (for `poteto-agent` roles) or `<pstack>/agents/comment-sicko.md` (for `comment-sicko` roles). |
| `readonly: true` | State explicitly in `context`: "Read-only investigation; do not modify files or run mutating commands." Verify `git status` afterward. |
| `readonly: false` | Default `delegate_task` child inherits the parent's filesystem and terminal tools (minus `delegate_task`, `clarify`, `memory`, `cronjob`). |
| `environment: "cloud"` | `delegate_task` shares the working tree; for parallel code edits or isolated branches, create a git worktree (`git worktree add`) or launch `hermes -w` via `terminal`. |
| `environment: "local"` | Default `delegate_task` behavior. |
| `cloud_base_branch: <b>` | Create the worktree from `<b>` or instruct the worker to check out `<b>` first. |
| `run_in_background: true` | `delegate_task` runs multiple `tasks` in parallel automatically (and in background on interactive sessions). Never poll child transcripts; let results re-enter between turns. |
| `resume` | Prefer a fresh `delegate_task` with the prior report and directives. Use `delegate_task(action="continue", subagent_id=..., message=...)` only when keeping live child state is cheaper than rebuilding it. |
| `file_attachments` | Put text file paths in `context` and image paths/URLs in `images`. |

## Models

| Cursor | Hermes Agent |
| --- | --- |
| Per-call `model` parameter on `Task` | `delegate_task` inherits the active session model unless `delegation.provider` / `delegation.model` are configured in `$HERMES_HOME/config.yaml`. For cross-vendor `arena` or `interrogate` panels, run separate `hermes chat -q -m <model> --provider <provider>` (or `hermes -w`) subprocesses via `terminal`, or report when running single-vendor on the session model. |
| `auto` or `inherit-parent` | Default `delegate_task` behavior. |
| The `pstack-models.mdc` rule, `~/.cursor/rules/pstack-models.mdc` | `~/.agents/pstack-models.md`. Hermes does not auto-load `~/.agents/pstack-models.md`, so pstack skills read it on demand when picking models for spawned `hermes` commands. |

## setup-pstack

Hermes Agent uses `$HERMES_HOME/config.yaml` for its active model (`hermes model`) and delegation defaults (`delegation.model` / `delegation.provider`), and pstack stores per-role model choices in `~/.agents/pstack-models.md`. Follow `setup-pstack` with these adjustments:

- Detect: check the active session model and configured providers (`hermes status` or `hermes config show`). Do not invent slugs you have not confirmed work with your configured provider.
- Write: write `~/.agents/pstack-models.md` with no frontmatter (starting at the first `#` line), overwriting the whole file. Never hand-edit `$HERMES_HOME/config.yaml`.

## Paths

| Cursor | Hermes Agent |
| --- | --- |
| `.cursor/skills/`, `~/.cursor/skills/` | `$HERMES_HOME/skills/` (default `~/.hermes/skills/`). Resolve `$HERMES_HOME` when using profiles (`~/.hermes/profiles/<name>/`). |
| `~/.cursor/plugins/`, `.cursor-plugin/plugin.json` | `$HERMES_HOME/plugins/pstack/`, `plugin.yaml`, `__init__.py` |
| `.cursor/rules/*.mdc`, always-applied rules | `AGENTS.md`, `.hermes.md`, or `CLAUDE.md` in the workspace; persistent cross-session facts in Hermes `memory`. |
| `https://github.com/cursor/plugins/blob/main/pstack/<path>` | `<pstack>/<path>` when that file exists. Read the local copy instead of fetching it. |
| Transcripts in `~/.cursor/projects/<slug>/agent-transcripts/` | `session_search` tool (SQLite + FTS5 over `$HERMES_HOME/state.db`) and `$HERMES_HOME/sessions/*.jsonl`. |

## Session hook and opt-out

`__init__.py` registers a native `hermes_sdk` `turn.before_start` (`pre_llm_call`) hook that injects the work-gated `poteto-mode` notice once on the first turn of a new parent session (and once after `session.compacted`), while skipping resumed sessions and delegated subagents (`event.parent_session_id`). The notice is appended to the turn's user message via `AddContext` so the system prompt cache stays intact.

Disable the session hook with any of:

- `PSTACK_DISABLE_SESSION_HOOK=1` (or `true`)
- Creating `~/.agents/pstack-session-hook-off`
- Setting `disable_session_hook: true` via `hermes plugins config pstack`

## Cursor-only features

Hermes Agent has no Cursor Automations, Bugbot, Cursor cloud agents, or built-in PR tool. When a step needs one, put one line in your reply, `Skipped in Hermes Agent: <step>. <reason>.`, then go on to the next step.

| Cursor | Hermes Agent |
| --- | --- |
| Cursor Automations: routines, `update_state`, `api2.cursor.sh/automations` webhooks, `SendToUser` | Use `cronjob_manage` when the user wants a Hermes scheduled job; otherwise skip with the line. |
| Bugbot | Triage GitHub PR review threads with `gh`. Skip Bugbot-specific steps when the PR has no Bugbot check or comment. |
| Cursor cloud agents | Use a git worktree or `hermes -w` locally. Skip steps requiring the Cursor cloud dashboard. |
| A built-in PR tool | Use `gh pr create` / `gh` CLI (see Hermes `github` skill). That is not a skip, so write no line. |
