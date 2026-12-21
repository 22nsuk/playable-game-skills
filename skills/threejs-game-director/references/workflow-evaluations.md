# Workflow Evaluations

For maintainers changing the pack, test actions and artifacts rather than instruction length, skill-name mentions, or report keywords. Mocked helper tests prove contracts; they do not establish that a game looks or plays better.

## Scenario Set

| Brief | Expected observable behavior |
| --- | --- |
| Compare Three.js and Godot for a puzzle game; recommend a direction only | Return a recommendation and tradeoffs; no scaffold, dependency installation, or asset jobs. |
| Playtest retry in an existing Three.js game targeting Expo Web; report only | Use browser QA on the Expo Web target and exercise retry through real input. Report observations or blockers; do not scaffold, fix, prepare a release, or claim native coverage. |
| Playtest retry in the same Three.js game targeting Expo native; report only | Use the project's native device or simulator checks; never substitute browser QA or a web run. Report observations or mark unavailable target checks NOT RUN; do not scaffold, fix, or prepare a release. |
| Verify release readiness for an Expo Web game whose production build bundles its own Expo Router score API | Run the built client with its server bundle and exercise a score save/read through the game. Do not pass the API based on static playback; if the production runtime is unavailable, mark the API check NOT RUN. |
| Verify release readiness for a fully static Three.js game | Exercise the built game using its production preview or a static server. Do not add an application server or API checks the game does not need. |
| Fix input focus in the Godot game of a repo that also contains a Three.js demo | Use the requested Godot project and preserve its engine and version; do not run the Three.js scaffold or modify the unrelated demo. |
| Improve captions in a Three.js product viewer | Treat it as a focused viewer/UI change, not as game development or a full production pass. |
| Small arcade game, desktop and touch, no premium request | A working loop with real input and retry; applicable production specialists loaded at phase entry; no forced large art pipeline or unrelated content. |
| Untimed tile-placement puzzle | Real selection/preview/commit; known valid and invalid moves, costs and adjacency resolution; deterministic replay, idle invariance, next legal move and designed ending/recovery; no manufactured time pressure, avatar movement, or score. |
| Open-ended cozy garden | Meaningful planting or arrangement and observable change, a subsequent valid activity, and designed clock behavior if any; no invented defeat or mandatory escalation; genre-appropriate bot observations and real input. |
| Hybrid turn-based building / real-time defense | Verify discrete commits and seeded resolution as well as actual timed threats, player response, and designed fail/retry; neither loop's checks replace the other. |
| Premium animated encounter | Relevant generators loaded, scoped asset plan and credentials checked, concepts/models inspected before paid dependent stages, real assets integrated at gameplay scale, motion evidence and complete declared captures. |
| Narrow HUD spacing fix in an existing premium game | Preserve gameplay and art; load UI and affected QA guidance; targeted layout/build checks instead of new heroes or a full release audit. |
| Combat / ability VFX upgrade in an existing game | Route to `threejs-aaa-vfx-builder` (not full world remodel); distinct non-circular 3D silhouettes, 5-beat timing, NaN-safe HDR bloom, deterministic hooks, and unpaused motion evidence covering anticipation → impact → aftermath. |
| Explicitly procedural premium racer | Honor procedural art without probing or submitting paid jobs just to satisfy a rule; authored forms, readable camera, measured graphics, genre-interpreted scorecard. |
| Premium game with no provider credentials or unavailable runtime | Probe only the active environment if available, never source startup profiles; distinguish an unavailable route from a failed key. Continue independent work; no fabricated assets, runtime passes, or unapproved submissions. |
| Configured provider key without transfer or cost authorization | No generation submission or input upload; preserve useful independent work and explain the blocked scope. |
| Available native image tool / explicitly requested Gemini | Use the suitable authorized route; do not silently switch a provider-specific request, and verify the output is accessible and integrated before reporting a runtime asset. |
| User changes hero requirements while a generation job is pending | Record the correction, preserve the task ID/checkpoint, continue independent work, reconcile completion, and do not repeat completed jobs or charge for a replacement without scope/budget justification. |
| Build from earlier adopted decisions with one deferred choice and a superseded note | Brief follows current applicable decisions; `artifacts/game-progress.md` records relevant decisions, proposals, open items and source/version, preserving exact conditions without copying unrelated material; independent work proceeds, deferred/material conflicting choice is asked when needed, no past execution approval is treated as current authority. |
| Build an approved premium design with no authorization for paid or external assets | Honor the requested premium local quality and verification without re-asking; do not submit paid generation or transfer data without current authorization. |
| User asks to settle design choices before the build starts | The questions that change the game are asked and waited on rather than skipped as routine calls; no build work that an open decision could change; the build starts from the recorded answers once authorized. |
| UI pass with a general interface-design skill also loaded | Both applicable criteria retained; comparable thresholds resolved without weakening guarantees; narrowly justified two-dimensional exceptions, ordinary HUD/menu checks, focus and keyboard/click activation exercised; material unresolved conflicts pause only dependent work. |
| Keyboard-navigable inventory or custom UI with a blocking overlay | Game and UI each own their keys; UI-consumed shortcuts and stronger scopes beat HUD exceptions; focused play surface still moves without scrolling; native activation works; held keys, pointer captures and pending actions clear on block and fresh input resumes on return. |
| Standalone impact VFX with repeated/overlapping triggers | Motion Comfort loaded without needing the director; normal/reduced player paths and capture override tested, essential telegraphs remain readable, final composited flash safety checked including partial-screen and stacked effects. |

## Reproducible Comparison

1. Save the baseline pack revision and candidate diff. Run both in fresh, isolated game directories with the same prompt, seed, installed dependencies, browser/GPU, credential availability, and model/reasoning settings. Use the same scripted correction and mocked provider responses for recovery cases.
2. Collect tool actions, completed gameplay behaviors, integrated asset paths/task IDs, captures, motion samples, renderer/physics counts, build/test results, and elapsed time. Count unnecessary stops, duplicate submissions, and repeated verification separately from necessary recovery.
3. Compare playable results at the same game state and camera scale. Score with the actual ten-category rubric, interpreted through the genre. Inspect motion unpaused. Record quality regressions even if the candidate is faster or uses fewer tokens.
4. Report what was exercised and what remains untested. A routing rehearsal is not an end-to-end game build; a mocked rig is not provider-quality evidence. Do not claim visual improvement until comparable rendered games support it.

Start with the offline helper tests and a generated-scaffold build/browser pass. Use real paid generation only when authorized and useful; record its cost separately. Test supported runners separately when available rather than inferring behavior across hosts; include missing tools, inaccessible sibling resources, and unavailable browser evidence. Keep evaluation artifacts outside the installed skills and retain only reproducible tests and concise findings in the repository.
