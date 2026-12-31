"""Native Hermes Agent plugin for pstack.

Registers pstack's progressive-disclosure skills (the 15 model-invocable skills
plus ``poteto-mode`` as ``pstack:<name>``) and a cache-safe SessionStart
context hook via ``hermes_sdk``. Explicit-only leaf skills (including all
``principle-*`` skills) stay out of ``<available_skills>`` and are read on
demand from ``<pluginRoot>/skills/<name>/SKILL.md``.
"""

from __future__ import annotations

import os
import threading
from pathlib import Path

from hermes_sdk import HookContext, Plugin, SetupContext, session, turn
from hermes_sdk.hooks import (
    AddContext,
    Compacted,
    SessionClosing,
    SessionReset,
    TurnInput,
)

_PLUGIN_ROOT = Path(__file__).resolve().parent
_ALWAYS_REGISTER_SKILLS = frozenset({"poteto-mode"})
_DISABLE_ENV_VALUES = frozenset({"1", "true"})
_ENABLE_ENV_VALUES = frozenset({"0", "false"})
_MANAGED_BOT_ENV_KEYS = (
    "OMB_DATA_DIR",
    "OMB_DESKTOP_PARENT",
    "OMB_ENGINE_TAG",
    "OMB_APP_VERSION",
    "OMB_BOT_ID",
    "OMB_THREAD_ID",
    "OMB_HARNESS_URL",
)
_MANAGED_BOT_PATH_ENV_KEYS = (
    "ANTIGRAVITY_APP_DATA_DIR",
    "CODEX_HOME",
    "CLAUDE_CONFIG_DIR",
    "HERMES_HOME",
    "OMP_HOME",
)
_MAX_TRACKED_SESSIONS = 256


class _SessionTracker:
    """Bounded per-activation session state for one-shot SessionStart injection."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._injected: list[str] = []
        self._pending_reinject: set[str] = set()

    def clear(self) -> None:
        with self._lock:
            self._injected.clear()
            self._pending_reinject.clear()

    def consume_should_inject(self, session_id: str | None, *, is_first_turn: bool) -> bool:
        with self._lock:
            if not session_id:
                return is_first_turn
            if session_id in self._pending_reinject:
                self._pending_reinject.discard(session_id)
                self._mark_injected_locked(session_id)
                return True
            if is_first_turn and session_id not in self._injected:
                self._mark_injected_locked(session_id)
                return True
            return False

    def mark_compacted(self, session_id: str | None, old_session_id: str | None) -> None:
        with self._lock:
            if old_session_id:
                self._forget_locked(old_session_id)
            if session_id:
                self._pending_reinject.add(session_id)
                if len(self._pending_reinject) > _MAX_TRACKED_SESSIONS:
                    self._pending_reinject.pop()

    def forget(self, *session_ids: str | None) -> None:
        with self._lock:
            for sid in session_ids:
                if sid:
                    self._forget_locked(sid)

    def _mark_injected_locked(self, session_id: str) -> None:
        if session_id in self._injected:
            self._injected.remove(session_id)
        self._injected.append(session_id)
        if len(self._injected) > _MAX_TRACKED_SESSIONS:
            del self._injected[: len(self._injected) - _MAX_TRACKED_SESSIONS]

    def _forget_locked(self, session_id: str) -> None:
        if session_id in self._injected:
            self._injected.remove(session_id)
        self._pending_reinject.discard(session_id)


def _has_disable_model_invocation(skill_md: Path) -> bool:
    """Return True when SKILL.md YAML frontmatter sets disable-model-invocation: true."""
    try:
        lines = skill_md.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return True
    if not lines or lines[0].rstrip() != "---":
        return False
    for line in lines[1:]:
        stripped = line.strip()
        if stripped == "---":
            return False
        if stripped.startswith("disable-model-invocation:"):
            value = stripped.split(":", 1)[1].strip().strip("'\"").lower()
            return value == "true"
    return False


def _discover_registered_skills(plugin_root: Path) -> list[tuple[str, str]]:
    """Return ``(skill_name, relative_skill_md)`` honoring progressive disclosure."""
    skills_dir = plugin_root / "skills"
    if not skills_dir.is_dir():
        return []
    discovered: list[tuple[str, str]] = []
    for child in sorted(skills_dir.iterdir()):
        skill_md = child / "SKILL.md"
        if not child.is_dir() or not skill_md.is_file():
            continue
        if child.name in _ALWAYS_REGISTER_SKILLS or not _has_disable_model_invocation(skill_md):
            discovered.append((child.name, f"skills/{child.name}/SKILL.md"))
    return discovered


def _is_managed_bot_runtime(plugin_root: Path = _PLUGIN_ROOT) -> bool:
    if any(os.environ.get(key, "").strip() for key in _MANAGED_BOT_ENV_KEYS):
        return True
    candidates = [str(plugin_root), *(os.environ.get(key, "") for key in _MANAGED_BOT_PATH_ENV_KEYS)]
    for candidate in candidates:
        parts = [part.lower() for part in candidate.replace("\\", "/").split("/") if part]
        if ".openmausbot" in parts:
            return True
    return False


def _is_hook_disabled(ctx: HookContext) -> bool:
    """Honor plugin setting, PSTACK_DISABLE_SESSION_HOOK, sentinel file, and managed bot runtimes."""
    if bool(ctx.services.settings.get("disable_session_hook", False)):
        return True
    env_val = os.environ.get("PSTACK_DISABLE_SESSION_HOOK", "").strip().lower()
    if env_val in _DISABLE_ENV_VALUES:
        return True
    try:
        if (Path.home() / ".agents" / "pstack-session-hook-off").exists():
            return True
    except OSError:
        pass
    if env_val in _ENABLE_ENV_VALUES:
        return False
    return _is_managed_bot_runtime()


def build_session_message(plugin_root: Path = _PLUGIN_ROOT) -> str:
    """Build the under-1,000-char work-gated poteto-mode notice for Hermes."""
    worker_path = plugin_root / "skills" / "poteto-mode" / "worker.md"
    return "\n".join(
        [
            "pstack is active in poteto-mode.",
            f"Plugin root: {plugin_root}",
            "If you are a spawned worker, teammate, or workflow agent (`Read .../worker.md` or assigned slice), follow your brief and skip this note.",
            "Otherwise, stay single-agent on casual prompts and follow the adapter before spawning agents, workflows, or swarms.",
            "Before your first tool call (reading/editing files, commands, planning, review, or agents), read under Plugin root (skip if full text is in context or disabled):",
            "1. skills/poteto-mode/SKILL.md",
            "2. docs/harness/hermes.md",
            f"Start subagent prompts with: Read {worker_path} before anything else.",
        ]
    )


plugin = Plugin()
_tracker = _SessionTracker()

for _skill_name, _skill_rel in _discover_registered_skills(_PLUGIN_ROOT):
    plugin.skill(_skill_name, _skill_rel)


@plugin.setup
def _setup(ctx: SetupContext) -> None:
    _tracker.clear()
    ctx.on_cleanup(_tracker.clear)


@plugin.on(turn.before_start)
def _on_turn_before_start(ctx: HookContext, event: TurnInput) -> AddContext | None:
    if _is_hook_disabled(ctx):
        return None
    if event.parent_session_id:
        return None
    if not _tracker.consume_should_inject(event.session_id, is_first_turn=event.is_first_turn):
        return None
    return AddContext(build_session_message(_PLUGIN_ROOT))


@plugin.on(session.compacted)
def _on_session_compacted(ctx: HookContext, event: Compacted) -> None:
    del ctx
    _tracker.mark_compacted(event.session_id, event.old_session_id)


@plugin.on(session.reset)
def _on_session_reset(ctx: HookContext, event: SessionReset) -> None:
    del ctx
    _tracker.forget(event.session_id, event.old_session_id, event.new_session_id)


@plugin.on(session.close)
def _on_session_close(ctx: HookContext, event: SessionClosing) -> None:
    del ctx
    _tracker.forget(event.session_id)
