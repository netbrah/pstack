#!/usr/bin/env python3
"""Tests for pstack's native Hermes Agent plugin (__init__.py + plugin.yaml)."""

from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
HERMES_AGENT_ROOT = Path.home() / ".hermes" / "hermes-agent"
if HERMES_AGENT_ROOT.is_dir() and str(HERMES_AGENT_ROOT) not in sys.path:
    sys.path.insert(0, str(HERMES_AGENT_ROOT))

from hermes_sdk import session, turn  # noqa: E402
from hermes_sdk.hooks import Compacted, SessionClosing, SessionReset, TurnInput  # noqa: E402
from hermes_sdk.testing import FakeServices, TestHost  # noqa: E402


def _load_pstack_module():
    spec = importlib.util.spec_from_file_location(
        "pstack_hermes_test_pkg",
        REPO_ROOT / "__init__.py",
        submodule_search_locations=[str(REPO_ROOT)],
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _load_disclosure_module():
    spec = importlib.util.spec_from_file_location(
        "pstack_skill_disclosure",
        REPO_ROOT / "mirror-assets" / "skill-disclosure.py",
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _turn_event(
    *,
    session_id: str | None = "sess-1",
    is_first_turn: bool = True,
    parent_session_id: str | None = None,
    user_message: str = "fix the bug",
    conversation_history: list | None = None,
) -> TurnInput:
    return TurnInput(
        session_id=session_id,
        user_message=user_message,
        conversation_history=list(conversation_history or []),
        is_first_turn=is_first_turn,
        parent_session_id=parent_session_id,
        model="test-model",
        platform="cli",
    )


def _clean_env(fake_home: str, extra: dict[str, str] | None = None) -> dict[str, str]:
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("OMB_")
        and k not in {"PSTACK_DISABLE_SESSION_HOOK", "ANTIGRAVITY_APP_DATA_DIR", "CODEX_HOME", "CLAUDE_CONFIG_DIR", "HERMES_HOME", "OMP_HOME"}
    }
    env["HOME"] = fake_home
    env["PSTACK_DISABLE_SESSION_HOOK"] = ""
    if extra:
        env.update(extra)
    return env


class TestPstackHermesPlugin(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_pstack_module()
        cls.disclosure = _load_disclosure_module()

    def test_registers_progressive_disclosure_skills_plus_poteto_mode(self) -> None:
        registered = {item.name for item in self.mod.plugin.extensions if hasattr(item, "path")}
        expected = set(self.disclosure.MODEL_INVOCABLE) | {"poteto-mode"}
        self.assertEqual(registered, expected)
        self.assertFalse(any(name.startswith("principle-") for name in registered))

    def test_first_turn_injects_once_and_skips_second_turn(self) -> None:
        with tempfile.TemporaryDirectory() as fake_home:
            with mock.patch.dict(os.environ, _clean_env(fake_home), clear=True):
                with TestHost(self.mod.plugin, services=FakeServices()) as host:
                    first = host.fire_hook(turn.before_start, _turn_event(session_id="sess-1", is_first_turn=True))
                    self.assertEqual(len(first), 1)
                    self.assertIsInstance(first[0], dict)
                    text = first[0]["context"]
                    self.assertIn("pstack is active in poteto-mode.", text)
                    self.assertIn("docs/harness/hermes.md", text)
                    self.assertIn("skills/poteto-mode/worker.md", text)
                    self.assertLess(len(text), 1000)

                    second = host.fire_hook(
                        turn.before_start,
                        _turn_event(
                            session_id="sess-1",
                            is_first_turn=False,
                            conversation_history=[{"role": "user", "content": "fix the bug"}],
                        ),
                    )
                    self.assertEqual(second, [None])

    def test_skips_resumed_session_and_subagent(self) -> None:
        with tempfile.TemporaryDirectory() as fake_home:
            with mock.patch.dict(os.environ, _clean_env(fake_home), clear=True):
                with TestHost(self.mod.plugin, services=FakeServices()) as host:
                    resumed = host.fire_hook(
                        turn.before_start,
                        _turn_event(
                            session_id="sess-resumed",
                            is_first_turn=False,
                            conversation_history=[{"role": "user", "content": "earlier"}],
                        ),
                    )
                    self.assertEqual(resumed, [None])

                    subagent = host.fire_hook(
                        turn.before_start,
                        _turn_event(
                            session_id="sess-child",
                            parent_session_id="sess-parent",
                            is_first_turn=True,
                        ),
                    )
                    self.assertEqual(subagent, [None])

    def test_reinjects_once_after_compaction_and_resets_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as fake_home:
            with mock.patch.dict(os.environ, _clean_env(fake_home), clear=True):
                with TestHost(self.mod.plugin, services=FakeServices()) as host:
                    first = host.fire_hook(turn.before_start, _turn_event(session_id="sess-c1", is_first_turn=True))
                    self.assertIsInstance(first[0], dict)

                    host.fire_hook(
                        session.compacted,
                        Compacted(session_id="sess-c2", old_session_id="sess-c1"),
                    )

                    after_compact = host.fire_hook(
                        turn.before_start,
                        _turn_event(
                            session_id="sess-c2",
                            is_first_turn=False,
                            conversation_history=[{"role": "user", "content": "summary"}],
                        ),
                    )
                    self.assertIsInstance(after_compact[0], dict)
                    self.assertIn("docs/harness/hermes.md", after_compact[0]["context"])

                    after_again = host.fire_hook(
                        turn.before_start,
                        _turn_event(
                            session_id="sess-c2",
                            is_first_turn=False,
                            conversation_history=[{"role": "user", "content": "summary"}],
                        ),
                    )
                    self.assertEqual(after_again, [None])

                    host.fire_hook(session.reset, SessionReset(session_id="sess-c2", old_session_id="sess-c2"))
                    host.fire_hook(session.close, SessionClosing(session_id="sess-c2"))

    def test_opt_outs_env_sentinel_and_setting(self) -> None:
        with tempfile.TemporaryDirectory() as fake_home:
            ev = _turn_event(session_id="sess-opt", is_first_turn=True)
            for val in ("1", "true", " TRUE "):
                with mock.patch.dict(os.environ, _clean_env(fake_home, {"PSTACK_DISABLE_SESSION_HOOK": val}), clear=True):
                    with TestHost(self.mod.plugin, services=FakeServices()) as host:
                        self.assertEqual(host.fire_hook(turn.before_start, ev), [None])

            for val in ("0", "false", " FALSE "):
                with mock.patch.dict(os.environ, _clean_env(fake_home, {"PSTACK_DISABLE_SESSION_HOOK": val}), clear=True):
                    with TestHost(self.mod.plugin, services=FakeServices()) as host:
                        res = host.fire_hook(turn.before_start, ev)
                        self.assertIsInstance(res[0], dict)

            with mock.patch.dict(os.environ, _clean_env(fake_home), clear=True):
                with TestHost(self.mod.plugin, services=FakeServices(settings={"disable_session_hook": True})) as host:
                    self.assertEqual(host.fire_hook(turn.before_start, ev), [None])

            with mock.patch.dict(os.environ, _clean_env(fake_home, {"OMB_DATA_DIR": "/tmp/.openmausbot"}), clear=True):
                with TestHost(self.mod.plugin, services=FakeServices()) as host:
                    self.assertEqual(host.fire_hook(turn.before_start, ev), [None])

            with mock.patch.dict(
                os.environ,
                _clean_env(fake_home, {"OMB_DATA_DIR": "/tmp/.openmausbot", "PSTACK_DISABLE_SESSION_HOOK": "0"}),
                clear=True,
            ):
                with TestHost(self.mod.plugin, services=FakeServices()) as host:
                    res = host.fire_hook(turn.before_start, ev)
                    self.assertIsInstance(res[0], dict)

            sentinel = Path(fake_home) / ".agents" / "pstack-session-hook-off"
            sentinel.parent.mkdir(parents=True, exist_ok=True)
            sentinel.write_text("", encoding="utf-8")
            with mock.patch.dict(os.environ, _clean_env(fake_home), clear=True):
                with TestHost(self.mod.plugin, services=FakeServices()) as host:
                    self.assertEqual(host.fire_hook(turn.before_start, ev), [None])


if __name__ == "__main__":
    unittest.main()
