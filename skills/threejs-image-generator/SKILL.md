---
name: threejs-image-generator
description: "Generate or edit images for a Three.js game: concepts, textures, skies, decals, icons, logos, portraits, menu art; not 3D models or runtime VFX."
---

# Three.js Image Generator

The 2D layer for Three.js games: concepts, textures, decals, UI art, and the source images that feed `threejs-3d-generator` for image-to-3D.

Resolve `<this-skill-dir>` from the actual loaded skill file. Resolve sibling skills beside it first, then use the runner's discovered paths. Do not mix installed versions or assume a particular home directory.

## When to use

- Image-to-3D references: characters, creatures, buildings, ships, cars, weapons, props, pickups, terrain modules.
- Texture and material references: terrain, road, rock, sand, metal, sci-fi panels, trim sheets, decals, hazard labels, signs.
- Environment plates: skies, backdrops, city horizons, nebulas, menu backgrounds, parallax layers.
- UI art: logos, faction marks, icons, item cards, ability badges, cockpit decals, GUI panels, title art.
- Editing an existing image: style variants, cleanup, palette alignment, concept refinement.

For premium graphics work with generation in scope, generate the high-value 2D surfaces rather than defaulting to hand-coded CSS and flat colors. Respect explicitly procedural art and external-service restrictions. Choose assets from the game's design, not a fixed quota of logos, skies, or icons.

## Select the image route

When the task does not require Gemini, prefer a suitable authorized host-native image generation/editing tool if it meets the asset requirements and its actual output can be saved or transferred into the game project. Preserve the prompt patterns and inspect the resulting file, alpha, size, and integration; do not assume Gemini-only controls or capabilities. A generated preview without accessible project bytes is not an integrated runtime asset. If Gemini is required, retain the original commands and use them only when the helper, network, credentials, and approved scope are available. Do not switch a provider-specific request silently.

## API key (Gemini route)

Use a securely configured `GEMINI_API_KEY` in the active environment. The CLI supports `--api-key`, but never pass actual secrets in agent command arguments. External generation and input-image transfer require the appropriate authorization.

```bash
uv run <this-skill-dir>/scripts/generate_image.py probe             # GEMINI_API_KEY=SET|MISSING
uv run <this-skill-dir>/scripts/generate_image.py probe --validate  # verifies key + model access (no image credits)
```

A MISSING probe result describes only the active environment. If neither an authorized Gemini route nor a suitable host-native tool is available, report that limitation and continue with appropriate procedural or existing licensed assets if permitted. Do not invent generated files or ask for a key in chat.

## Models and Aspect Ratios

> **Preview retirement:** `gemini-3-pro-image-preview` and `gemini-3.1-flash-image-preview` were shut down on June 25, 2026. Use the stable GA models below.

| Model (`--model`) | Best for | Resolutions (`--resolution`) |
| --- | --- | --- |
| `gemini-nano-banana-3` *(default — Nano Banana 3)* | Seamless photorealistic PBR textures, pixel-aligned normal/roughness/AO/height maps (`--thinking-level high`), native RGBA alpha cutouts (`--transparent`), hero concepts, skies, 8K upscale (`--task upscale`), crisp typography | `512px`, `1K`, `2K` *(default)*, `4K`, `8K`, or custom `WxH` |
| `gemini-nano-banana-2.1` | Fast previous-gen Nano Banana alternative | `512px`, `1K`, `2K`, `4K` |
| `gemini-3-pro-image` | Legacy Pro image generation/editing | `1K`, `2K`, `4K` |
| `gemini-3.1-flash-image` | Fast low-cost batch variations and wide banners/trim sheets (`1:4`, `4:1`, `1:8`, `8:1`) | `512px`, `1K`, `2K`, `4K` |
| `gemini-3.1-flash-lite-image` | Rapid draft icons and concept exploration | `512px`, `1K`, `2K` |

Recommended `--aspect-ratio` by asset role: `1:1` for textures, PBR maps, decals, icons, and single-prop 3D inputs · `3:4` for full-body T-pose character sheets · `16:9` or `21:9` for skies, horizon plates, and menu backgrounds · `4:1` for trim sheets and HUD banners (custom `WxH` pixel `--resolution` cannot be combined with `--aspect-ratio`).

## Commands

Run from the game project so output lands in it:

```bash
# Default uses gemini-nano-banana-3 (2K):
uv run <this-skill-dir>/scripts/generate_image.py \
  --prompt "your image description" --filename assets/concepts/output.png \
  --aspect-ratio 1:1 --resolution 2K

# Native transparent RGBA PNG cutout (foliage clusters, icons, decals, HUD badges):
uv run <this-skill-dir>/scripts/generate_image.py \
  --transparent --aspect-ratio 1:1 --resolution 2K \
  --prompt "lush Japanese autumn maple branch cluster with serrated crimson leaves on dark twigs, macro photography" \
  --filename assets/textures/maple_cluster.png

# Pixel-aligned PBR tangent-space normal map from an existing albedo texture:
uv run <this-skill-dir>/scripts/generate_image.py \
  --input-image assets/textures/stone_albedo.png \
  --thinking-level high --resolution 2K \
  --prompt "Convert this exact texture into a pixel-aligned OpenGL tangent-space RGB normal map (+X red right, +Y green up, +Z blue out, flat neutral #8080FF). Match every stone edge, crack, bevel, and grain pore strictly 1:1 with zero layout shift." \
  --filename assets/textures/stone_normal.png

# Pixel-aligned grayscale PBR roughness / ambient occlusion map:
uv run <this-skill-dir>/scripts/generate_image.py \
  --input-image assets/textures/stone_albedo.png \
  --thinking-level high --resolution 2K \
  --prompt "Convert this exact texture into a pixel-aligned linear grayscale PBR roughness map (dark = wet/glossy puddles, bright = rough dry stone and moss). Match every stone, puddle, and mortar seam strictly 1:1 with zero layout shift." \
  --filename assets/textures/stone_roughness.png

# Wide panoramic sky/horizon plate:
uv run <this-skill-dir>/scripts/generate_image.py \
  --aspect-ratio 21:9 --resolution 4K \
  --prompt "wide moonlit mountain shrine valley backdrop plate, readable horizon, no foreground subject" \
  --filename assets/textures/sky-backdrop.png

# Upscale an approved texture or splash plate (up to 4K/8K):
uv run <this-skill-dir>/scripts/generate_image.py \
  --input-image assets/textures/hero.png --task upscale --resolution 4K \
  --prompt "Preserve exact details while crispening fine micro-texture and grain." \
  --filename assets/textures/hero_4k.png
```

*Note: Native `image_config.background` / `image_config.task` fields are enabled on Vertex AI; on Gemini Developer API (`v1beta`), `generate_image.py` automatically retries with prompt-guided transparency if `v1beta` rejects those fields. For strict alpha cutouts on `v1beta`, pairing Nano Banana 3 with a uniform solid `#FFFFFF` or `#00FF00` studio key prompt yields razor-clean downstream alpha mattes.*

Resolution: `512px` / `1K` for quick concepts, icons, and drafts · `2K` *(default)* for production references, image-to-3D, seamless PBR textures, PBR normal/roughness/AO maps, foliage cutouts, UI panels · `4K` / `8K` for hero splash art, master panoramas, and upscaled sky plates.

## Prompt patterns

Image-to-3D reference:
> Create a clean 3D-generation reference image of [asset]. Centered single object, full object visible, plain light background, readable silhouette, clear material zones, game-ready [genre/style], no motion blur, no cropped parts, no text.

Riggable character or creature:
> Create a full-body [T-pose / A-pose / side-view creature] reference for 3D rigging: [details]. Symmetric stance, visible hands/feet/limbs, plain background, readable costume and anatomy layers, no weapon fused to hands.

Texture or material (albedo + matched PBR maps):
> Albedo: Create a seamless tileable game PBR albedo texture for [surface]. Orthographic flat top-down view, even diffuse overcast lighting, clear material variation, no perspective, no baked strong directional shadows, [style details].
> Normal map (`--input-image albedo.png --thinking-level high`): Generate a pixel-aligned OpenGL tangent-space RGB normal map (+X red right, +Y green up, +Z blue out, flat neutral #8080FF) for this exact texture. Keep every feature strictly aligned 1:1 with zero warping or cropping.
> Roughness / AO map (`--input-image albedo.png --thinking-level high`): Generate a pixel-aligned grayscale PBR [roughness|ambient occlusion] map for this exact texture ([dark = wet/glossy, bright = rough matte | dark = deep crevices, white = exposed surfaces]). Strictly 1:1 aligned.

Transparent botanical / cutout sprite (`--transparent` PNG):
> Create a photorealistic isolated studio cutout of [foliage cluster / prop / decal] on a native transparent background. Generous clear margin around all edges, crisp fine silhouettes, even diffuse lighting, no drop shadow, no cropping, no text.

Logo, icon, or UI art:
> Create a crisp game UI [logo/icon/badge/panel] for [faction/item/ability]. Transparent-friendly silhouette, high contrast at small size, [genre styling], no tiny unreadable text.

Sky or background:
> Create a wide game background plate of [environment]. Layered depth, readable horizon, [time/weather/style], suitable behind a real-time Three.js scene, no foreground subject.

Character or story illustration:
> Create a [wide/portrait] game illustration of [moment]. [Number] characters matching the reference: [distinctive features per character]. Framed from [chest up / waist up / full body], separate readable poses, [hands outside the frame / behind the object / clearly gripping the object]. Important faces and props inside the middle 80% of the frame, no text, no border.

## Integration

Save concepts and image-to-3D sources under `assets/concepts/`; textures, decals, icons, and GUI sources under `assets/textures/`, `assets/decals/`, or `assets/ui/`. Hand image-to-3D sources to `threejs-3d-generator` by path.

Convert PNGs to runtime formats deliberately: PNG where alpha matters (UI, icons, decals), JPG/WebP/KTX2 for larger opaque textures where the pipeline supports it. The API is a tooling step — never called from game code.

Inspect each image at full size before using it or spending on image-to-3D and dependent variants. Confirm the actual dimensions, then apply the image review in `game-asset-production/references/media-checks.md`, especially for people, hands and lettering. Check how runtime images look in the game, not just that the file was written. Preserve useful existing images when the user changes requirements, and update the project note instead of regenerating everything.

## Recovery

For coordinated games use `threejs-game-director/references/asset-recovery.md`. Missing credentials or exhausted credits permit an honest local alternative; a transient error does not. Distinguish invalid input and authentication from service failures. Do not blindly retry an uncertain paid generation: preserve existing files and reconcile the provider result first. This command has no Tripo-style task resume interface. Continue independent game work while only the dependent image work is blocked.

## Report

Prompt and purpose, output path, resolution, whether it was used directly, edited further, or handed to `threejs-3d-generator`, and any remaining work such as compression, UV assignment, alpha cleanup, or atlas packing.
