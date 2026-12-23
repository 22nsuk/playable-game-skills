---
name: threejs-audio-generator
description: "Make Three.js game audio with ElevenLabs and wire its playback; not images, models or VFX. Use to generate, clean or convert sound effects, music and voices and to integrate them with Web Audio."
---

# Three.js Audio Generator

Game-ready audio for Three.js projects: SFX, music, voice work, cleanup, and runtime integration. Provider: ElevenLabs.

Resolve `<this-skill-dir>` from the actual loaded skill file. Resolve sibling skills beside it first, then use the runner's discovered paths. Do not mix installed versions or assume a particular home directory.

## Reference

`references/audio-workflows.md` — the audio matrix, prompt patterns, generation, music, and voice strategy, Web Audio manager shape, and runtime failure modes. Read it before planning a game's audio, generating a batch, wiring runtime playback, or converting voices.

## When to use

SFX (jumps, hits, weapons, explosions, pickups, collisions, UI clicks) · music (menu and gameplay loops, boss themes, intensity layers, win/lose stingers) · ambience (wind, rain, city bed, engine hum, room tone, arena beds) · voice (announcer barks, boss lines, tutorial prompts, menu narration) · voice conversion from a scratch performance when timing and acting matter · cleanup and isolation before conversion or final use · Web Audio integration with loading, looping, manifests, volume groups, pause/resume, and gesture unlock.

Audio is not cosmetic for a premium game. Build an audio matrix from the events the game actually has; do not add dialogue, weapons, music, or ambience layers just to fill categories. Respect explicit silent, procedural-audio, accessibility, and external-service constraints. A narrow sound fix does not need a new soundtrack.

## API key

Use a securely configured `ELEVENLABS_API_KEY` in the active execution environment. The CLI supports `--api-key`, but never pass actual secrets in agent command arguments. Obtain appropriate authorization before paid generation, external source-audio transfer, or voice processing.

```bash
python3 <this-skill-dir>/scripts/threejs_audio_asset.py probe   # ELEVENLABS_API_KEY=SET|MISSING
```

A MISSING probe result describes only the active environment. If the runtime, network, or secure credential mechanism is unavailable, report the route as unavailable or unverified; use appropriate existing licensed or locally synthesized audio when permitted. Do not fabricate generated audio or ask for a key in chat.

If an authorized key is present but generation fails, `--validate` calls `GET /user` to check access. Report only the validation status; do not expose account identifiers. A valid key can still be blocked by credit or plan limits, which surface as an `HTTP 4xx` from a real generation attempt — report that as a plan blocker rather than a missing key.

## Commands

Run from the game project directory:

```bash
python3 <this-skill-dir>/scripts/threejs_audio_asset.py sfx \
  --prompt "tight futuristic boost pickup, bright transient, short sparkling tail, arcade racing game" \
  --duration 1.2 --prompt-influence 0.65 --out assets/audio/sfx/boost-pickup.mp3

python3 <this-skill-dir>/scripts/threejs_audio_asset.py sfx \
  --prompt "seamless cyber resort ambience, distant surf, soft neon transformer hum, gentle crowd bed" \
  --duration 12 --loop --prompt-influence 0.45 --out assets/audio/ambience/cyber-resort-loop.mp3

python3 <this-skill-dir>/scripts/threejs_audio_asset.py music \
  --prompt "driving synthwave race loop, 128 BPM, punchy analog bass, bright arpeggios, steady energy with no intro or fade-out, designed to loop" \
  --duration 60 --instrumental --out assets/audio/music/race-loop.mp3

python3 <this-skill-dir>/scripts/threejs_audio_asset.py tts \
  --text "Perfect shot." --voice-id JBFqnCBsd6RMkjVDRZzb --out assets/audio/voice/perfect-shot.mp3

python3 <this-skill-dir>/scripts/threejs_audio_asset.py isolate \
  --input assets/audio/source/noisy-boss-line.wav --out assets/audio/voice/boss-line-clean.mp3

python3 <this-skill-dir>/scripts/threejs_audio_asset.py voice-change \
  --input assets/audio/source/scratch-boss-line.wav --voice-id JBFqnCBsd6RMkjVDRZzb \
  --remove-background-noise --out assets/audio/voice/boss-line-final.mp3
```

## Defaults

- **SFX (`eleven_text_to_sound_v3`):** `mp3_44100_128`, `0.1–30s` (typically `0.5–2.5s`), prompt influence `0.55–0.8`. (`eleven_text_to_sound_v2` retires March 1, 2027.)
- **UI:** `0.15–0.8s`, high prompt influence, transients kept clear.
- **Ambience:** `8–30s` with `--loop`, prompt influence `0.3–0.55`.
- **Music (`music_v2_5`):** explicit `music_v2_5` default (or `music_v2`; `music_v1` retires January 31, 2027). Supports `--prompt` (`--duration 3–600s`, `--instrumental`) or `--plan FILE` with chunk/section `composition_plan` JSON (`--seed` applies to plan mode). Higher-tier plans can request `--output-format mp3_48000_192`. See `references/audio-workflows.md` → Music Strategy for chunk-based seamless loops.
- **Voice (`eleven_v4`):** expressive flagship across 90+ languages with inline audio tags (`[whispers]`, `[laughs]`, `[shouts]`) — do not pass `--style` with `eleven_v4`/`eleven_v4_turbo` (use inline tags, or `--model-id eleven_multilingual_v2` if you need the legacy style slider). Use `voice-change` (`eleven_multilingual_sts_v2`; omit deprecated `--optimize-streaming-latency`) when scratch acting timing matters, and `isolate` noisy speech first. Run `models` (`GET /v1/models`) to inspect plan-available IDs.
- **Runtime:** generate into the game project and load through Web Audio. For multi-phase spells/abilities authored with `threejs-aaa-vfx-builder`, align discrete SFX cues (anticipation, release, impact, tail) to VFX timeline beats rather than fixed `setTimeout` guesses. Follow the project's asset/version-control policy; do not commit or publish unless asked. No API keys in browser code.

## Recovery and Coordination

For coordinated games use `threejs-game-director/references/asset-recovery.md`. Preserve outputs and the audio trigger mapping before retrying work. Distinguish missing credentials, permissions, exhausted credits, invalid input, and transient service failures. Reconcile an uncertain paid request before resubmitting; these one-shot commands do not implement Tripo task resume. Keep independent gameplay work moving and provide a local/synthesized fallback with honest limitations when genuinely blocked.

Listen to a representative effect or line before generating a batch. Test it through its real game event, then give the lead paths and local playback findings for one consolidated QA pass.

## Report

Generated and processed file paths, the prompts, composition plans, text, source files, voice IDs, durations, loop flags and loop points and formats behind them, the runtime trigger mapping and audio groups, and any remaining gaps or plan limits.
