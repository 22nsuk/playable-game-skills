#!/usr/bin/env python3
"""Inspect one local Godot AI v4 editor without launching or modifying its game."""

import argparse
import asyncio
import json
from pathlib import Path
import sys


def select_session(sessions, project, session_id):
    matches = []
    for session in sessions:
        path = Path(session["project_path"])
        if path.is_absolute() and path.resolve() == project and (
            session_id is None or session["session_id"] == session_id
        ):
            matches.append(session)
    if not matches:
        raise ValueError("no connected editor matches this local project and session")
    if len(matches) > 1:
        raise ValueError("multiple editors for this project, specify --session-id")
    if not matches[0]["session_id"]:
        raise ValueError("editor has no session ID")
    return matches[0]


async def inspect_editor(client, project, session_id):
    listing = await client.call_tool("session_manage", {"op": "list"})
    session = select_session(listing.structured_content["sessions"], project, session_id)
    target = session["session_id"]
    reply = await client.call_tool("editor_state", {"session_id": target})
    state = reply.structured_content
    return {
        "session_id": target,
        "project_path": str(project),
        "editor_pid": session["editor_pid"],
        "godot_version": state["godot_version"],
        "current_scene": state["current_scene"],
        "readiness": state["readiness"],
        "game_status": state["game_status"]["status"],
        "game_capture_ready": state["game_capture_ready"],
    }


async def probe(args):
    from fastmcp import Client
    from fastmcp.client.transports import StdioTransport

    # Use the matching bridge for authentication. Never read or print credentials.
    command = ["-I", "-m", "godot_ai", "attach", "--disable-telemetry"]
    if args.port is not None:
        command.extend(["--port", str(args.port), "--ws-port", str(args.ws_port)])
    async with Client(StdioTransport(sys.executable, command), timeout=10) as client:
        return await inspect_editor(client, args.project, args.session_id)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="local directory containing project.godot")
    parser.add_argument("--session-id", help="exact editor ID from session_manage list")
    parser.add_argument("--port", type=int, help="Godot AI HTTP port shown in the dock")
    parser.add_argument("--ws-port", type=int, help="matching editor WebSocket port")
    args = parser.parse_args()
    args.project = args.project.expanduser().resolve()
    if not (args.project / "project.godot").is_file():
        parser.error("expected a local directory containing project.godot")
    if (args.port is None) != (args.ws_port is None):
        parser.error("provide both --port and --ws-port or neither")
    if args.port is not None and (args.port == args.ws_port or
                                  not all(1 <= port <= 65535 for port in (args.port, args.ws_port))):
        parser.error("use two distinct ports in the range 1-65535")
    try:
        result = asyncio.run(asyncio.wait_for(probe(args), timeout=25))
    except ImportError:
        parser.error("use a Python environment with the matching Godot AI v4 package")
    except TimeoutError:
        parser.error("editor probe timed out")
    except Exception as error:
        parser.error(f"could not confirm editor: {error}")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
