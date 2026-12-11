# Packaging

What pstack ships for installs, which harness reads each file, and how the pieces stay consistent. Read [the blueprint](./README.md) first for the words.

Checked on 2026-12-11 with Claude Code 2.1.341, Codex CLI 0.177.1, Grok Build 1.0.106, and `skills` CLI 1.10.1. The install and load checks used throwaway home directories.

## Shared formats

| Format | What it defines | How pstack uses it | Source |
| --- | --- | --- | --- |
| Agent Skills | The `SKILL.md` format and the layout of a skill folder. | Every skill. | [agentskills/agentskills](https://github.com/agentskills/agentskills) |
| Agent Plugins 1.0.0 | A portable plugin: a root `plugin.json`, skills in `skills/`, MCP servers in `mcp.json`. | The root `plugin.json`. | [agentplugins/agent-plugins-spec](https://github.com/agentplugins/agent-plugins-spec) |
| `skills` CLI | A tool that copies skill folders into the harness that you pick. | The standalone install. | [vercel-labs/skills](https://github.com/vercel-labs/skills) |
| AGENTS.md | A file of always-on instructions for coding agents. | pstack ships none. The adapters map Cursor's rules to it. | [agentsmd/agents.md](https://github.com/agentsmd/agents.md) |
| MCP | Tool servers. | pstack ships none. | [modelcontextprotocol/modelcontextprotocol](https://github.com/modelcontextprotocol/modelcontextprotocol) |

The Agent Plugins specification settles some things and leaves the rest to each harness (docs, at commit `a22c493`):

- The root `plugin.json` is the one portable manifest. It needs `$schema` and `name`. It can carry `version`, `description`, `author`, `homepage`, `repository`, `license`, and `keywords`.
- Version 1.0.0 standardizes two component types, skills and MCP servers. Commands, hooks, subagent definitions, rules, and LSP servers are outside it, because they differ too much between harnesses. A 1.1.0 draft adds hooks.
- Provider-only data goes under `extensions`, keyed by a reverse-domain namespace such as `com.openai`, or in a top-level folder with that name. A harness ignores a namespace that it does not implement.
- The specification says nothing about marketplaces. Each harness has its own catalog file.
- Its steering committee lists people from Amazon, Cursor, Google DeepMind, Microsoft, OpenAI, and Vercel. Anthropic and xAI are not on that list.

So two parts of pstack are portable, the root `plugin.json` and `skills/`. Everything else in this page is per harness.

## Files in this repository

"Upstream" means that Cursor owns the file and a sync brings its changes. "Mirror" means that this repository owns it. See [`MIRROR.md`](../../MIRROR.md).

| File | Owner | Read by | Purpose |
| --- | --- | --- | --- |
| `plugin.json` | Upstream | Codex (ran). Grok Build (ran). Antigravity (repo). | The portable manifest: name, version, description. |
| `.cursor-plugin/plugin.json` | Upstream | Cursor (docs). A last fallback for Codex (source) and Grok Build (ran). | Cursor's manifest. It also names `skills/`, `agents/`, the logo, and a category. |
| `.claude-plugin/plugin.json` | Mirror | Claude Code (ran). A fallback for Codex (source) and Grok Build (ran). | Claude's manifest. A copy of the root manifest. |
| `.claude-plugin/marketplace.json` | Mirror | Claude Code (ran). Codex (ran). Grok Build reads it and rejects the entry (ran). | The marketplace `pstack`, with one plugin `pstack` at `./`. |
| `skills/<name>/SKILL.md` | Upstream, with mirror edits | Every harness. | The skills. |
| `skills/<name>/agents/openai.yaml` | Mirror, generated | Codex (ran). | Marks a skill explicit-only for Codex. `mirror-assets/codex-policy.py` writes it. |
| `agents/poteto-agent.md`, `agents/comment-sicko.md` | Upstream, with one mirror fix | Cursor (docs). Claude Code (ran). Grok Build (ran). Antigravity loads `comment-sicko` only (repo). Codex ignores both (ran). | Subagent definitions. |
| `skills/no-comments/references/comment-sicko.md` | Mirror, a copy | Any harness that does not register the subagent. | The same prompt, where a standalone install can reach it. |
| `docs/harness/claude-code.md` | Upstream | Agents in Claude Code. | Cursor's adapter. |
| `docs/harness/claude-cowork.md`, `codex.md`, `antigravity.md` | Mirror | Agents in that harness. | This mirror's adapters. |
| `automations/` | Upstream | Cursor only. | Cursor Automations. |
| `assets/logo.png` | Upstream | Cursor's manifest. | The plugin logo. |
| `docs/platforms/` | Mirror | Maintainers. | These pages. |

## Which manifest each harness reads

| Harness | Manifest, in the order it looks | Basis |
| --- | --- | --- |
| Cursor | `.cursor-plugin/plugin.json`. | docs |
| Claude Code | `.claude-plugin/plugin.json`. It took the version from this file and not from the root manifest. | ran |
| Codex | The root `plugin.json` when it declares an Agent Plugins schema. Otherwise `.codex-plugin/plugin.json`, `.claude-plugin/plugin.json`, then `.cursor-plugin/plugin.json`. | source |
| Antigravity | The root `plugin.json`, or `.antigravity-plugin/plugin.json`. | repo |
| Grok Build | The root `plugin.json`, then `.grok-plugin/plugin.json`, `.claude-plugin/plugin.json`, then `.cursor-plugin/plugin.json`. A manifest is optional. | ran, docs |

## Which marketplace file each harness reads

| Harness | Marketplace file, in the order it looks | Basis |
| --- | --- | --- |
| Cursor | `.cursor-plugin/marketplace.json` in `cursor/plugins`. This mirror ships none. | docs |
| Claude Code | `.claude-plugin/marketplace.json`. | ran |
| Codex | `.agents/plugins/marketplace.json`, `.agents/plugins/api_marketplace.json`, `.claude-plugin/marketplace.json`, then `.cursor-plugin/marketplace.json`. OpenAI's guide calls the Claude file "legacy-compatible". | source, docs |
| Grok Build | `.grok-plugin/marketplace.json`, then the `.claude-plugin/` equivalent. | docs, ran |
| Antigravity | None. It installs a plugin from a URL. | repo |

## One entry for three harnesses

One file, `.claude-plugin/marketplace.json`, already serves Claude Code and Codex. Grok Build reads the file too, but it rejects the entry, because the plugin sits at the marketplace root.

| Source in the entry | Claude Code | Codex | Grok Build |
| --- | --- | --- | --- |
| `"./"`, which pstack ships | Installs (ran). | Installs (ran). | Rejected with "marketplace path is empty" (ran). |
| `{"source": "url", "url": "https://github.com/netbrah/pstack.git"}` | Installs (ran). | Installs (ran). | Installs (ran). |
| A subfolder that holds a copy of the plugin, such as `"./plugins/pstack"` | Not run. | Not run. | Installs (ran). |

Grok Build rejected every spelling of the root that was tried: `./`, `.`, `./.`, and the object form `{"type": "local", "path": "./"}` (ran). It also rejected a repository that has manifests and no marketplace file (ran).

The URL source was tested in a scratch folder and is not committed. It has four costs:

- The entry names one repository. A fork that keeps the file installs from `netbrah/pstack` until it edits the URL.
- A marketplace that someone adds from a local checkout installs GitHub's copy, not the checkout.
- Each install clones the repository a second time.
- The tested entry pins no commit. A Grok Build deployment that requires pinned commits refuses such an entry (docs).

The providers' own marketplaces use both forms (docs). OpenAI's lists 62 of its 65 plugins from a subfolder, and Cursor's lists every plugin that way. Anthropic's lists 161 of its 316 plugins by URL. xAI's lists 33 of its 37 by URL, each pinned to a commit with `sha`.

For pstack, the subfolder form means a generated copy of the plugin, as Cursor makes for Claude Code. See [Cursor](./cursor.md#how-cursor-ships-pstack-to-claude-code).

Two other routes leave the file alone. A Grok-only marketplace file at `.grok-plugin/marketplace.json` with the URL source also installed (ran). A direct install needs no marketplace at all: `grok plugin install netbrah/pstack --trust` (ran).

## Identity

Keep these three values fixed. Every install command and every user's configuration holds them.

| Value | Where it is set | Who depends on it |
| --- | --- | --- |
| Plugin name `pstack` | `name` in each manifest and in the marketplace entry. | Every harness. Anthropic calls the name an immutable slug, because a rename breaks installs (docs). OpenAI uses it as the plugin identifier and the skill namespace (docs). |
| Marketplace name `pstack` | `name` in `.claude-plugin/marketplace.json`. | The plugin id `pstack@pstack` in Claude Code and Codex. |
| Version | `version` in the root `plugin.json`, which Cursor bumps. | Codex and Grok Build read it there (ran). Claude Code reads the copy in `.claude-plugin/plugin.json` (ran), so `MIRROR.md` keeps the two equal. |

The skill prefix follows from the plugin name: `/pstack:<name>` in Claude Code and Antigravity, and `$pstack:<name>` in Codex. Grok Build shows `/<name>`, and `/pstack:<name>` when a name is ambiguous (docs).

## Where an install lands

Claude Code, Codex, and Grok Build each copy the whole repository, so `docs/harness/` is on disk beside the skills (ran). The Harness section of poteto-mode relies on that, because it points to an adapter by a relative path.

| Harness | Folder | Basis |
| --- | --- | --- |
| Claude Code | `~/.claude/plugins/cache/pstack/pstack/<version>/` | ran |
| Codex | `~/.codex/plugins/cache/pstack/pstack/<version>/` | ran |
| Grok Build | `~/.grok/installed-plugins/pstack-<hash>/` | ran |
| Antigravity | `~/.gemini/config/plugins/`, or `.agents/plugins/` in one workspace. | repo |

## How an install picks up a change

| Harness | Update | Basis |
| --- | --- | --- |
| Claude Code | `claude plugin marketplace update pstack`, then `claude plugin update pstack@pstack`. The update installs new files only when `version` in `.claude-plugin/plugin.json` differs from the installed version. A new commit with the same version changed nothing in the installed copy. | ran |
| Codex | `codex plugin marketplace upgrade pstack`. It refreshed the installed files between two commits with the same `version`. | ran |
| Grok Build | `grok plugin update pstack`. Plugins also update at session start unless a policy turns that off. | docs |
| Antigravity | Not collected. | |

So a change that only this mirror makes, such as a new adapter, reaches a Codex install on its next upgrade. It reaches a Claude Code install only after the next version change, and Cursor sets the version. The Anthropic page has [an option for that](./anthropic.md#a-mirror-revision-in-the-version).

Two more facts about Claude Code. Auto-update is off for a third-party marketplace unless the user turns it on (repo). A marketplace that a user adds from a local folder is read in place, so an edit there applies at the next session with no update (ran).

## Standalone skills

The `skills` CLI copies skill folders and nothing else. A standalone install has no `docs/` folder, so it has no adapter, and no `agents/` folder.

| Harness | `--agent` | Project folder | User folder | Basis |
| --- | --- | --- | --- | --- |
| Claude Code | `claude-code` | `.claude/skills/` | `~/.claude/skills/` | docs |
| Codex | `codex` | `.agents/skills/` | `~/.agents/skills/` | ran |
| Cursor | `cursor` | `.agents/skills/` | `~/.cursor/skills/` | docs |
| Antigravity | `antigravity` | `.agents/skills/` | `~/.gemini/config/skills/` | docs |
| Grok Build | `grok` | `.grok/skills/` | `~/.grok/skills/` | ran for the project folder |
| OpenCode | `opencode` | `.agents/skills/` | `~/.config/opencode/skills/` | docs |
| Pi | `pi` | `.agents/skills/` | `~/.agents/skills/` | docs |

The `docs` rows come from [`docs/agents.md` in vercel-labs/skills](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) at commit `d6a9216`. One row disagrees with this repository: the Harness section of poteto-mode names `.pi/skills/` and `~/.pi/agent/skills/` for Pi. Nobody has checked which folders Pi reads.
