import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const PLUGIN_ROOT = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  "..",
);

const ENABLE_ENV_VALUES = new Set(["0", "false"]);
const DISABLE_ENV_VALUES = new Set(["1", "true"]);
const MANAGED_BOT_ENV_KEYS = [
  "OMB_DATA_DIR",
  "OMB_DESKTOP_PARENT",
  "OMB_ENGINE_TAG",
  "OMB_APP_VERSION",
  "OMB_BOT_ID",
  "OMB_THREAD_ID",
  "OMB_HARNESS_URL",
];
const MANAGED_BOT_PATH_ENV_KEYS = [
  "ANTIGRAVITY_APP_DATA_DIR",
  "CODEX_HOME",
  "CLAUDE_CONFIG_DIR",
  "HERMES_HOME",
  "OMP_HOME",
];
const MANAGED_BOT_PATH_SEGMENT = /(?:^|\/)\.openmausbot(?:\/|$)/i;

function isManagedBotRuntime(env: NodeJS.ProcessEnv, pluginRoot: string): boolean {
  if (MANAGED_BOT_ENV_KEYS.some((key) => Boolean((env[key] ?? "").trim()))) {
    return true;
  }
  const candidates = [
    pluginRoot,
    ...MANAGED_BOT_PATH_ENV_KEYS.map((key) => env[key]),
  ];
  return candidates.some((candidate) =>
    MANAGED_BOT_PATH_SEGMENT.test(String(candidate ?? "").replaceAll("\\", "/")),
  );
}

function isDisabled(env: NodeJS.ProcessEnv): boolean {
  const value = (env.PSTACK_DISABLE_SESSION_HOOK ?? "").trim().toLowerCase();
  if (DISABLE_ENV_VALUES.has(value)) {
    return true;
  }
  if (
    fs.existsSync(
      path.join(os.homedir(), ".agents", "pstack-session-hook-off"),
    )
  ) {
    return true;
  }
  if (ENABLE_ENV_VALUES.has(value)) {
    return false;
  }
  return isManagedBotRuntime(env, PLUGIN_ROOT);
}

function buildMessage(pluginRoot: string): string {
  const workerPath = path.join(pluginRoot, "skills/poteto-mode/worker.md");
  return [
    "pstack is active in poteto-mode.",
    `Plugin root: ${pluginRoot}`,
    "If you are a spawned worker, teammate, or workflow agent (`Read .../worker.md` or assigned slice), follow your brief and skip this note.",
    "Otherwise, stay single-agent on casual prompts and follow the adapter before spawning agents, workflows, or swarms.",
    "Before your first tool call (reading/editing files, commands, planning, review, or agents), read under Plugin root (skip if full text is in context or disabled):",
    "1. skills/poteto-mode/SKILL.md",
    "2. docs/harness/omp.md",
    `Start subagent prompts with: Read ${workerPath} before anything else.`,
  ].join("\n");
}

export default function pstackSessionStart(pi: {
  on: (event: string, handler: (...args: unknown[]) => unknown) => void;
}): void {
  let injected = false;

  pi.on("session_clear", () => {
    injected = false;
  });

  pi.on("session_switch", () => {
    injected = false;
  });

  pi.on("before_agent_start", () => {
    if (injected || isDisabled(process.env)) {
      return;
    }
    injected = true;
    return {
      message: {
        customType: "pstack-poteto-mode",
        content: buildMessage(PLUGIN_ROOT),
        display: false,
      },
    };
  });
}
