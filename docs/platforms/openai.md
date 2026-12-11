# OpenAI: Codex and ChatGPT

Read [the blueprint](./README.md) first for the words and the basis labels.

Checked on 2026-12-11 with Codex CLI 0.177.1 in a throwaway `CODEX_HOME`, and with openai/codex read at commits `17d448d` and `68a2a73`. No signed-in session was available, so no line here covers a live model turn.

## Surfaces

| Surface | Harness | How pstack arrives | State | Basis |
| --- | --- | --- | --- | --- |
| Codex CLI | Codex | The `pstack` marketplace, or the `skills` CLI. | Installs. All 60 skills load. | ran |
| ChatGPT desktop app, in Codex and in Work | Codex | The same marketplace. It shows as a source in the Plugins Directory. | Not run. | docs |
| Codex IDE extension | Codex | The `skills` CLI only. The extension does not load plugins. | Not run. | docs |
| Codex Cloud, and ChatGPT on the web and on mobile | Codex | Plugins from the public directory or from the workspace only. A plugin that is installed on one computer does not reach them. | Out of reach today. | docs |

In Codex a user types a skill as `$pstack:<name>`. In ChatGPT Work a user types `@` and picks it (docs).

## Install, update, remove

| Step | Command | Basis |
| --- | --- | --- |
| Add the marketplace | `codex plugin marketplace add netbrah/pstack` | ran |
| Install | `codex plugin add pstack@pstack` | ran |
| Update | `codex plugin marketplace upgrade pstack` | ran |
| Remove | `codex plugin remove pstack@pstack` | ran |
| Standalone skills | `npx skills add netbrah/pstack` | ran, from a local checkout |

The plugin lands in `~/.codex/plugins/cache/pstack/pstack/<version>/`, and the version folder was `0.15.51` (ran). OpenAI's guide says that a local plugin lands in a folder named `local`, so read the folder name from disk.

## What Codex reads and loads

| Part of pstack | What Codex does with it | Basis |
| --- | --- | --- |
| `.claude-plugin/marketplace.json` | Reads it as the marketplace `pstack`. The entry has no policy, so Codex applies its defaults, `AVAILABLE` and `ON_INSTALL`. | ran |
| Root `plugin.json` | Reads it as the manifest, and takes skills from `./skills`. | ran, source |
| `skills/` | Loads all 60 as `pstack:<name>`. | ran |
| `skills/<name>/agents/openai.yaml` | Keeps the 59 marked skills out of the model's skill list. The user still runs them by name. | ran |
| `disable-model-invocation` in `SKILL.md` | Ignores it. | repo |
| `agents/` | Ignores it. Codex takes subagent types only from its own `agents` folders. See [custom agents](#custom-agents). | ran, docs |
| `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json` | Skips them, because the root manifest wins. | source |
| `docs/`, `README.md` | Copies them with the plugin, so the adapter is on disk. | ran |

## Runtime

The adapter is [`docs/harness/codex.md`](../harness/codex.md). Four facts shape it:

- Codex has two sets of subagent tools. Its bundled model catalog assigns one set to each model. Most current models get the set with `followup_task`, and `gpt-5.6-luna` gets the set with `send_input` (ran).
- A subagent shares its parent's folder, sandbox, and approvals (docs).
- Codex spawns a subagent, and overrides a model or an effort, only when the user, `AGENTS.md`, or a skill asks (ran, docs).
- The sandbox keeps `.git/`, `.agents/`, and `.codex/` read-only inside the workspace (source).

## Done

- [`docs/harness/codex.md`](../harness/codex.md), with a pointer from the Harness section of poteto-mode.
- `skills/<name>/agents/openai.yaml` for each explicit-only skill, written by `mirror-assets/codex-policy.py`.
- The install and update lines in `README.md`.
- No Codex manifest. The marketplace file and the root manifest above already serve Codex.

## Options not taken

This is everything considered so far for a Codex-native pstack. Each option says what it adds, what it costs, and how far anyone tested it.

| Option | Adds | State |
| --- | --- | --- |
| [Native marketplace file](#native-marketplace-file) | A category, a policy, and a title in the Plugins Directory. | Tested in a scratch copy. |
| [Presentation metadata](#presentation-metadata) | A logo, descriptions, a website, and default prompts. | Tested in a scratch copy. |
| [Onboarding skill](#onboarding-skill) | `setup-pstack` as the setup step after install. | Tested in a scratch copy. |
| [Custom agents](#custom-agents) | `poteto-agent` and `comment-sicko` as real subagent types. | The mechanism ran. No files written. |
| [A hook that loads the adapter](#a-hook-that-loads-the-adapter) | The adapter in every session, not only through poteto-mode. | Untested. |
| [A pointer line in every skill](#a-pointer-line-in-every-skill) | The same, by a generated copy of the skills. | Untested. |
| [Skill presentation](#skill-presentation) | A display name and a default prompt for each skill. | Ran on one skill. |
| [An `AGENTS.md` block](#an-agentsmd-block) | A second road to the adapter. | Untested. |
| [Subagent settings](#subagent-settings) | Larger fan-outs, and a default effort. | docs |
| [Effort for default roles](#effort-for-default-roles) | A cheaper default. | A judgment call. |
| [Wider distribution](#wider-distribution) | The public directory, a workspace, other marketplaces. | Not ours, or unknown. |

### Native marketplace file

Codex looks for `.agents/plugins/marketplace.json` before the Claude file (source). OpenAI's guide lists it as the main path and asks each entry for a policy and a category (docs).

```json
{
	"name": "pstack",
	"interface": {
		"displayName": "pstack"
	},
	"plugins": [
		{
			"name": "pstack",
			"source": {
				"source": "local",
				"path": "./"
			},
			"policy": {
				"installation": "AVAILABLE",
				"authentication": "ON_INSTALL"
			},
			"category": "Developer Tools"
		}
	]
}
```

- **Adds.** A marketplace title, and a category from OpenAI's own list. OpenAI's curated marketplace files 27 of its 65 plugins under `Developer Tools` (docs). The policy equals the default that Codex applies today.
- **Costs.** A second marketplace file, whose `name` must stay `pstack`. A top-level `.agents/` folder. Codex then stops reading the Claude file, so a mistake in the new file breaks an install that works today.
- **Tested.** Codex read this file, listed the plugin with the policy, and installed it from `./` (ran).

### Presentation metadata

Codex shows a plugin with the name, description, and author from the root manifest, the category `development` from the Claude marketplace entry, and no logo (ran). OpenAI-only fields fix that. They can live in one of two places:

| Place | For it | Against it |
| --- | --- | --- |
| `extensions.com.openai` in the root `plugin.json` | OpenAI's guide names it as the home for these fields. | The root manifest is Cursor's file, so every sync merges around the block. Claude Code's and Grok Build's validators passed with the block in place (ran). Antigravity is untested. |
| `.codex-plugin/plugin.json` | The mirror owns the file, so no sync touches it. Every plugin folder in OpenAI's curated repository still uses this file as its manifest (docs). | OpenAI's guide calls it a compatibility fallback. |

Codex does not merge the two. When the inline block exists, Codex ignores the file (ran). From the file, Codex takes the `interface`, the apps, and the onboarding skill, and nothing else (source).

```json
{
	"name": "pstack",
	"interface": {
		"displayName": "pstack",
		"shortDescription": "Rigorous agent workflows for less, higher quality code",
		"longDescription": "if you want to go fast, go deep first. pstack helps you write less, but higher quality code. rigorous agent workflows you can parallelize with confidence.",
		"developerName": "Lauren Tan",
		"category": "Developer Tools",
		"capabilities": ["Read", "Write"],
		"websiteURL": "https://github.com/netbrah/pstack",
		"defaultPrompt": [
			"$pstack:poteto-mode fix the failing test and prove the fix",
			"$pstack:how does this module work?"
		],
		"logo": "./assets/logo.png"
	}
}
```

- **Adds.** A display name, two descriptions, the developer, a category, a website, default prompts, and the logo that the repository already has.
- **Costs.** One more copy of the description. The prompts and the capabilities above are placeholders. `capabilities` is free text, and OpenAI's own plugins use `Interactive`, `Read`, and `Write`. Nobody checked whether a default prompt can hold `$pstack:<name>`.
- **Tested.** With this file at `.codex-plugin/plugin.json`, Codex returned every field, and resolved the logo path (ran).

### Onboarding skill

OpenAI's guide lets a plugin name one skill that runs when the user starts setup after install (docs). `setup-pstack` fits.

```json
{
	"extensions": {
		"com.openai": {
			"onboardingSkill": "./skills/setup-pstack/SKILL.md"
		}
	}
}
```

- **Adds.** Setup after install runs `setup-pstack`, which picks the model for each role.
- **Costs.** A new user meets the model questions first. Nothing else is known.
- **Tested.** With this block in `.codex-plugin/plugin.json`, Codex reported `pstack:setup-pstack` as the onboarding skill. A top-level `onboardingSkill` in that file did nothing (ran). The same block works in the root `plugin.json` (ran).

### Custom agents

Codex registers a subagent type from a TOML file in `~/.codex/agents/` or `.codex/agents/`. The file needs `name`, `description`, and `developer_instructions`, and can set `model` and `model_reasoning_effort` (docs). No plugin file does the same.

- **Adds.** `spawn_agent` gains an `agent_type` field that lists the name. A file named `poteto-agent` appeared there (ran). The adapter already passes `agent_type` when the session lists the name.
- **Costs.** The user copies the files, or `setup-pstack` learns to. Each subagent prompt then exists in three places: `agents/`, `skills/no-comments/references/`, and the TOML file. That needs a generator like `mirror-assets/codex-policy.py`.
- **Tested.** Only the mechanism. No TOML file for pstack exists.

### A hook that loads the adapter

Today a skill reaches the adapter only through poteto-mode. A `SessionStart` hook in `hooks/hooks.json` could print one line that tells the model to read the adapter.

- **Adds.** The adapter in every Codex session that has pstack enabled.
- **Costs.** Codex skips a plugin's hooks until the user reviews and trusts them (docs). OpenAI's guide supports hooks only for plugins that are installed by hand in Codex desktop, and a plugin with hooks is not eligible for the public directory (docs). For a root `plugin.json`, Codex takes hooks from the inline `extensions.com.openai` block and not from the `.codex-plugin` file (source). Grok Build also reads `hooks/hooks.json` from a plugin (docs), and Claude Code has plugin hooks too, so the hook must do nothing outside Codex.
- **Tested.** No.

### A pointer line in every skill

Cursor solves the same problem for Claude Code with a generated copy of pstack. Its script adds a line to each skill that uses Cursor names: read the adapter once per session. See [Cursor](./cursor.md).

- **Adds.** Every skill points to its adapter, in every harness that gets a generated copy. A generated copy also moves the plugin out of the marketplace root, and Grok Build's marketplace accepted a plugin there (ran). See [Packaging](./packaging.md#one-entry-for-three-harnesses).
- **Costs.** A generator, a check that fails when the copy is stale, and a second tree of skills in the repository for each harness.
- **Tested.** No.

### Skill presentation

A skill's `agents/openai.yaml` can also hold an `interface` block with `display_name`, `short_description`, `icon_small`, `icon_large`, `brand_color`, and `default_prompt` (source). Its `policy` can also limit a skill to a product with `products` (source).

- **Adds.** A display name and a default prompt for each skill in Codex's skill list.
- **Costs.** `mirror-assets/codex-policy.py` writes those files and marks them "Do not edit". The script must write the new block too, and it needs a source for 60 display names.
- **Tested.** On one skill. Codex returned the interface, and the skill stayed explicit-only (ran).

### An `AGENTS.md` block

A user can add a few lines to `~/.codex/AGENTS.md`: read the Codex adapter before a pstack skill, and pstack skills may spawn subagents.

- **Adds.** A road to the adapter that does not pass through poteto-mode. An explicit grant for the subagents that Codex otherwise refuses to spawn.
- **Costs.** The user does it by hand, or `setup-pstack` offers to.
- **Tested.** No.

### Subagent settings

Codex has its own settings for subagents under `[agents]` in `~/.codex/config.toml` (docs):

- `agents.max_concurrent_threads_per_session` caps how many subagents run at once. A default session stated four agents, the parent included (ran). `swarm` and `arena` batch above the cap, as the adapter says.
- `agents.default_subagent_model` and `agents.default_subagent_reasoning_effort` set one default for every subagent. pstack's settings file sets a model for each role instead.

The option is one sentence for Codex users in `README.md` about the first setting. Nothing else in the repository changes.

### Effort for default roles

With no settings file, the adapter keeps the level of each default slug. A subagent then runs on the session model at `xhigh` for most roles. That matches the Harness section of poteto-mode. It can cost far more than the session's own effort, which defaults to `low` for several models in Codex's catalog (ran). The other choice is to inherit the session's effort. The decision is open.

### Wider distribution

- **The public Plugins Directory.** OpenAI lists public plugins once for ChatGPT and Codex, after a review (docs). That step belongs to pstack's author, not to a mirror.
- **A workspace.** An admin can publish a local plugin to a workspace, or import a marketplace from GitHub (docs). Nobody checked whether that import accepts the Claude-format marketplace file.
- **Another marketplace.** Any marketplace can list pstack with the source `{"source": "url", "url": "https://github.com/netbrah/pstack.git"}`. Codex installed pstack from such an entry (ran).
- **Nothing to do.** MCP servers, apps, plugin templates, and the MCP UI extensions all need an MCP server. pstack has none.

## Open questions

- Does a live turn follow the adapter in both tool sets? It needs a signed-in Codex.
- Does the ChatGPT desktop app show a marketplace that the CLI added? OpenAI's guide implies it.
- Do pstack skills work in ChatGPT Work, where the tools can differ from Codex?
- Which marketplace files does the workspace import accept?

## Sources

| Source | Used for | Opened |
| --- | --- | --- |
| [openai/codex](https://github.com/openai/codex) | Tool schemas, manifest and marketplace discovery, skill metadata, sandbox paths. | Yes, at `17d448d` and `68a2a73`. |
| [openai/plugins](https://github.com/openai/plugins) | OpenAI's curated marketplace and its plugins. | Yes, at `31d70cc`. |
| [Package your plugin](https://developers.openai.com/plugins/build/plugins) | Manifests, marketplaces, the OpenAI extension, onboarding, hooks. | A copy of the page, read on 2026-12-11. |
| [Plugins](https://learn.chatgpt.com/docs/plugins) | Which surface loads plugins. | A copy of the page. |
| [Build plugins](https://learn.chatgpt.com/docs/build-plugins) | The `@` mention in ChatGPT. | A copy of the page. |
| [Plugin Extensions](https://developers.openai.com/plugins/build/extensions) | The MCP UI extensions, which pstack does not use. | A copy of the page. |
| Subagents, on learn.chatgpt.com | Custom agents, `[agents]` settings, when Codex delegates. | A copy of the page. Its address was not recorded. |
| [Submit plugins](https://developers.openai.com/plugins/deploy/submission) | The public directory. | No. "Package your plugin" names it. |
| [Import and sync plugins from GitHub](https://learn.chatgpt.com/docs/enterprise/plugin-management) | The workspace import. | No. "Build plugins" names it. |

The OpenAI sites were not reachable from the machine that ran the checks, so the pages above were read from copies.
