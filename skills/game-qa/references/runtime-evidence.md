# Runtime evidence

Choose the requested game, engine version, revision (including local changes), build and runtime before collecting evidence. Keep one row per claim and environment. Retain the actual launch steps, test log, observations and artifact paths. Redact secrets and personal data. Keep captures local unless sharing is authorized.

## What a run covers

| Runtime | Record and exercise | Limits |
| --- | --- | --- |
| web | Exact final URL, build served, browser version, viewport and input mode. Check runtime, network and page errors through the last interaction. Verify rendered output and responsive controls. | A mobile viewport or touch emulation covers that configuration. A WebView page alone leaves native navigation, lifecycle and device integration open. |
| desktop | OS, executable or editor, scene and build identity. Launch the intended player, drive keyboard, controller or mouse, check focus changes, resizing and exit logs. | Record editor runs as development. Test the exported executable separately for release. |
| simulator | Virtual OS and profile, app version and package, launch method, input mapping, background/resume and logs. Include emulators here. | Record any simulated sensors or controls. Real hardware behavior and performance remain unverified. |
| device | Hardware and OS, installed package/version, real input, safe areas, interruption, resume and device logs. Measure performance on the requested hardware. | A connected device or successful install alone does not establish interactive play. |
| headless | Engine/test version, command, exit status, assertions, seed and state trace when relevant. Check server or rule transitions, rejection and recovery. | A non-rendering process covers only the assertions it ran. A headless browser that actually renders the game belongs under web. |

Use the project's supported launch and capture tools. Confirm that the expected game is running and ready for input. Starting a process, loading an editor scene and receiving an initial frame are distinct milestones. Avoid tools that save over user changes. Keep separate release and development evidence. For a server-backed build exercise the packaged services too.

## Measure on a shared machine

Other programs often use the same computer. Measure when the work reaches that step. Waiting for a quiet moment is never a requirement, and neither other people's programs nor an uncertain reading should hold up independent work.

- **Serve one decision.** Before starting, name the decision, the scenarios that can settle it and the stopping point. Stop when it is settled. More scenes need a new decision.
- **Compare in alternation.** Run old, new, new, old with the same scene, settings and tool. Reversing the second pair keeps a steadily growing load from looking like a slower build. If both versions change together, the machine changed. A gap that points the same way in both orders suggests a real difference, unless the recorded load rose and fell with it.
- **Run independent simulations together.** Some headless simulations never read the clock, so machine load cannot change their result. An AI that thinks for a set number of milliseconds does not qualify. First confirm that one part gives the same result alone and beside others. Then split the work by seed, level or version across the free cores instead of queuing it. Alternation is for measurements that depend on speed.
- **Take turns with your own load.** Do not run a timing or rendered test on top of your own simulations or builds. Hold the machine only while a run is going. While its owner edits or reads results, other work can use it. An independent review needs little of it and goes on throughout. Record other obvious load beside the result without stopping it.
- **Close uncertain results.** If a second round still disagrees, report the range as inconclusive, name the scene and the comparison that would settle it, then continue. Recheck only that scene the next time the build is measured anyway.
- **Limit the claim.** A comparison supports "no slower than before here". A frame-rate promise for a particular device needs that device. Mark it NOT RUN when unavailable.

Interpret automated failures before changing the game or the limit.

- **Timeout.** Find the stage that stalled. Run that case once by itself and keep both results. Then compare the limit with the normal duration of the stage it covers, not of the whole route. If that stage is no slower than before but usually needs most of the limit, the wait is too tight. Set it from the measured duration with room for a busy machine, and fix it before counting how often it fails. This corrects the test without weakening it, because the expected result stays the same. Fix it the first time it is found. If test edits are outside your task, report the measured duration and the limit so that the owner can fix it before the next long run. Extend the limit when the stage it covers really became longer, and say so. Keep a limit that is itself a requirement. A test that never loaded gives no verdict on the game.
- **Exit status.** Record the status of the check itself. A pipe, filter or wrapper can report success after the check failed. Read its final verdict too.
- **Instrument.** Use a case that must fail and one that must pass. A disabled feature that still reports activity invalidates the measurement, even when the headline number looks plausible.

## Optional structured handoff

Create a fresh UTF-8 plan such as `artifacts/qa.json` before running. Keep blocked cases in the plan. Give every pass a new `runId`, especially after changes. Use a distinct check ID per viewport, behavior and target. Both IDs start with a lowercase letter or digit and contain up to 64 lowercase letters, digits, hyphens or underscores. Both become directory names, so exclude the [Windows device names](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file) `con`, `prn`, `aux`, `nul`, `com1` through `com9` and `lpt1` through `lpt9` on every platform. Use a commit plus a working-tree label, build number or content identifier for `revision`.

```json
{
  "version": 1,
  "runId": "garden-17",
  "revision": "build-482",
  "checks": [
    {"id":"rules","runtime":"headless","target":"Garden rules suite","build":"development","kind":"logic","expected":"Reject occupied tiles without spending a plank"},
    {"id":"bridge","runtime":"web","target":"Chrome 1280x720 keyboard","build":"release","kind":"play","expected":"Build once and plant on the far bank","url":"http://127.0.0.1:4188/"},
    {"id":"resume","runtime":"device","target":"Android 15 Pixel 8 garden","build":"release","kind":"play","expected":"Resume with the bridge intact"}
  ]
}
```

From the project, check the plan and then check the completed results with the installed skill's Python 3 helper.

```sh
python3 <this-skill-dir>/scripts/check_qa.py artifacts/qa.json --plan-only
python3 <this-skill-dir>/scripts/check_qa.py artifacts/qa.json
```

For each entry, put `result.json` and its own evidence files under `<plan directory>/<runId>/<id>/`. Record the actual run identity and the corresponding check. If the build or environment differs, keep the intended check unverified and record the alternative separately. Example for `artifacts/garden-17/bridge/result.json`:

```json
{
  "runId": "garden-17",
  "revision": "build-482",
  "check": {"id":"bridge","runtime":"web","target":"Chrome 1280x720 keyboard","build":"release","kind":"play","expected":"Build once and plant on the far bank","url":"http://127.0.0.1:4188/"},
  "status": "pass",
  "observed": "Two planks became one. The far bank lit up and accepted a seed.",
  "command": "npm run preview, then manual keyboard play",
  "log": "browser.log",
  "input": "Select crossing, Enter, Right, Enter",
  "capture": "planted.png",
  "verifiedUrl": "http://127.0.0.1:4188/"
}
```

- All results need the matching `runId`, `revision` and entire `check`, a `status` and a nonempty `observed` description. For `fail` give the mismatch and reproduction steps. For `not-run` give the blocker and next step. Keep available diagnostics even on failure.
- A `pass` requires the actual `command` or manual procedure and a separate nonempty `log` file (.txt, .log, .json or .xml). Use filenames within the same check directory. Keep original reports and copy relevant files before a test runner clears them.
- `build` covers build output only. `logic` covers the recorded assertions. Both can run without graphics.
- `play` additionally requires `input` describing the player actions and an active-play PNG or JPEG `capture`. `motion` requires an unpaused WebM or MP4 `capture`. An MP4 container that declares a still-image brand such as AVIF or HEIC does not count. Use both checks when both claims matter. Neither can use the headless runtime.
- Web play and motion require an HTTP(S) `url` in the plan and matching `verifiedUrl` in the result. Use the exact observed URL including query and trailing slash. Check the served build independently.

Both result and baseline comparisons preserve every field inside a check, including custom settings. JSON types and values must match at every level. Object key order may vary. Array order matters. The numbers `1`, `1.0` and `1e0` are equal, while `true` and `"1"` are distinct from each of them. Use finite JSON numbers. The checker rejects `NaN`, `Infinity` and `-Infinity`.

Exit 0 means the requested plan validation or declared evidence check succeeded. Exit 1 indicates failed, unrun, missing or invalid results. Exit 2 indicates an invalid plan or invocation. The helper reads only declared checks. It compares identifiers and fields, checks local files and sniffs media headers. It cannot authenticate provenance, interpret logs, decode media, detect omitted requirements or judge gameplay. Inspect the contents and retain any platform-specific verification requirements. A successful logic or build check never fills a missing play check.

## Preserve coverage between runs

For repeated verification of the same requirements, save the earlier plan intact. Put the build identity in `revision` and keep the target description stable. Give the new attempt a fresh run ID. From the project, check coverage before playing and check the new results afterward.

```sh
python3 <this-skill-dir>/scripts/check_qa.py artifacts/next/qa.json --baseline-plan artifacts/first/qa.json --plan-only
python3 <this-skill-dir>/scripts/check_qa.py artifacts/next/qa.json --baseline-plan artifacts/first/qa.json
```

Each earlier check must remain under its original ID with the same fields. Order may change and new checks are welcome. Only an explicit numeric port on the same `localhost`, `127.0.0.1` or `[::1]` URL may differ between plans. Keep each run's own verified URL exact. A reused run ID, changed check or dropped case is a plan error (exit 2). For an intentional change of scope, document the reason and establish a new baseline.

This option reads only the earlier declarations. Validate the earlier results separately, including any failures or unavailable checks. Replay the same action and a relevant variation. Compare actual inputs, settings, state, cues and continuation before judging an improvement. Matching plans alone cannot establish that these were comparable.
