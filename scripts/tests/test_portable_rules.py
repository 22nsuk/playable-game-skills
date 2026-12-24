"""An independent Python port checks that the documented rules reproduce the Relay recording."""

import json
import math
from pathlib import Path
import struct
import unittest


GAME = Path(__file__).resolve().parents[2] / "skills/threejs-gameplay-systems/assets/threejs-vite-game"


def float32(value):
    return struct.unpack("f", struct.pack("f", float(value)))[0]


def replay(data, inputs, f):
    def length(x, z):
        return f(math.sqrt(f(f(x * x) + f(z * z))))

    dt = f(1 / data["stepsPerSecond"])
    share = f(1 - f(math.exp(f(-data["acceleration"] * dt))))
    arena = data["arena"]
    bounds = [f(arena[k] - arena["margin"]) for k in ("halfWidth", "halfDepth")]
    radius = f(data["playerRadius"] + data["relayRadius"])
    relays = data["relays"]
    collected = [False] * len(relays)
    state = dict(step=0, elapsedSteps=0, x=0., z=0., vx=0., vz=0., score=0, complete=False)
    states, events = [], []

    for count, mx, mz, dash in inputs:
        mx, mz = f(mx), f(mz)
        scale = max(1, length(mx, mz))
        for _ in range(count):
            state["step"] += 1
            if not state["complete"]:
                state["elapsedSteps"] += 1
            for axis, move, bound in zip("xz", (mx, mz), bounds):
                target = f(f(move / scale) * data["speed"])
                if dash:
                    target = f(target * data["dashMultiplier"])
                v = state["v" + axis]
                state["v" + axis] = f(v + f(f(target - v) * share))
                position = f(state[axis] + f(state["v" + axis] * dt))
                state[axis] = max(-bound, min(bound, position))

            for i, relay in enumerate(relays):
                distance = length(f(state["x"] - relay["x"]), f(state["z"] - relay["z"]))
                if not collected[i] and distance <= radius:
                    collected[i] = True
                    state["score"] += 1
                    events.append(dict(step=state["step"], type="collected", index=i))
            if not state["complete"] and all(collected):
                state["complete"] = True
                events.append(dict(step=state["step"], type="completed"))
            states.append({**state, "collected": collected.copy()})
    return states, events


class PortableRulesTests(unittest.TestCase):
    def test_relay_recording(self):
        recording = json.loads((GAME / "replays/relay-run.json").read_bytes())
        expected = recording["expected"]
        for f, tolerance in ((float, 1e-6), (float32, 1e-5)):
            with self.subTest(precision=f.__name__):
                data = json.loads((GAME / "src/data/relay.json").read_bytes(), parse_float=f, parse_int=f)
                self.assertEqual(data["stepsPerSecond"], recording["stepsPerSecond"])
                states, events = replay(data, recording["inputs"], f)
                self.assertEqual(events, expected["events"])
                for checkpoint in expected["checkpoints"]:
                    self.check_state(states[checkpoint["step"] - 1], checkpoint, tolerance)
                self.assertEqual(states[-1].keys(), expected["final"].keys())
                self.check_state(states[-1], expected["final"], tolerance)

    def check_state(self, actual, expected, tolerance):
        for key, value in expected.items():
            label = f"step {expected['step']}, {key}"
            if key in ("x", "z", "vx", "vz"):
                self.assertAlmostEqual(actual[key], value, delta=tolerance, msg=label)
            else:
                self.assertEqual(actual[key], value, label)
