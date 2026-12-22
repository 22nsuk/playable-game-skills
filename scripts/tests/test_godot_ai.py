"""Check editor selection and read-only tool calls without an MCP installation."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, call


PROBE = Path(__file__).resolve().parents[2] / "skills/godot4-gdscript/scripts/probe_editor.py"
SPEC = importlib.util.spec_from_file_location("probe_editor", PROBE)
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class EditorTests(unittest.IsolatedAsyncioTestCase):
    def test_documented_input_sequence_uses_grouped_tool_schema(self):
        guide = PROBE.parents[1] / "references/godot-ai.md"
        example = guide.read_text(encoding="utf-8").split("### Sunskip example")[1]
        args = json.loads(example.split("```json")[1].split("```")[0])
        self.assertEqual(set(args), {"op", "session_id", "params"})
        self.assertEqual(args["op"], "input_sequence")
        self.assertEqual(set(args["params"]), {"steps", "settle_frames"})

    def setUp(self):
        self.project = PROBE.parents[1] / "assets/realtime-2d"
        self.session = dict(project_path=str(self.project), session_id="demo@1", editor_pid=52)
        self.other = dict(project_path=str(self.project.parent / "realtime-3d"),
                          session_id="demo@2", is_active=True)

    async def test_probe_pins_reads_and_keeps_capture_separate_from_liveness(self):
        state = dict(current_scene="res://main.tscn", godot_version="4.7", readiness="playing",
                     game_status={"status": "live"}, game_capture_ready=False)
        client = AsyncMock()
        client.call_tool.side_effect = [
            SimpleNamespace(structured_content={"sessions": [self.other, self.session]}),
            SimpleNamespace(structured_content=state),
        ]
        result = await probe.inspect_editor(client, self.project, None)
        self.assertEqual(client.call_tool.await_args_list, [
            call("session_manage", {"op": "list"}),
            call("editor_state", {"session_id": "demo@1"}),
        ])
        self.assertEqual(result["game_status"], "live")
        self.assertFalse(result["game_capture_ready"])

    def test_session_id_cannot_override_project_or_match_by_prefix(self):
        sessions = [self.other, self.session, dict(self.session, session_id="demo@3")]
        for pin in (None, "demo", "demo@2", "stale"):
            with self.subTest(pin=pin), self.assertRaises(ValueError):
                probe.select_session(sessions, self.project, pin)
        self.assertEqual(probe.select_session(sessions, self.project, "demo@1"), self.session)
        with self.assertRaises(ValueError):
            probe.select_session([self.other], self.project, None)
