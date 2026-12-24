---
name: game-asset-production
description: "Source, generate, inspect and integrate game art, models and audio; not style critique or tuning. Use for asset lists, illustrations, sprite sheets, textures, rigs, sound files, credits and production handoffs in any engine, together with the tool that makes them."
---

# Game Asset Production

Deliver the asset in the form the game needs. Keep the user's style, engine version, budget, target devices and accepted work. Use the project's tools and the user's language. This workflow can also run independently.

## Match the request

- **Inventory or plan only.** Inspect available sources and consumers as allowed. Return a prioritized list with reuse decisions, missing inputs, dependencies, delivery specs and acceptance checks. Stop before making files, contacting providers or changing the game.
- **Files only.** Produce the requested sources or runtime files and any necessary import instructions and credits. Open the actual output, inspect it at the intended scale or listen to it, and report any untested integration. Leave the project alone.
- **Project work.** Trace the live scene, loader or event that will use the asset. Use the existing implementation and test pass. Keep working IDs, references and behavior stable. For one replacement, keep the record inline. For a set, a port or a resumable job, use the [production record](references/production-record.md) within the existing project notes.

## Work from one playable use

1. **Choose the first piece.** Identify the decision or event it supports, the role it must differ from and the cost of getting it wrong. Prioritize blockers and assets that establish a family. Inspect what is already shipped, editable, pending or approved. Reuse suitable work. Derive quantities from states, variants and encounters.
2. **Define the delivery.** Match the consumer's units, size, orientation, timing, naming, dependencies and performance limits. Record what must stay identical across the family and what can vary. Choose the relevant [media checks](references/media-checks.md) before committing to a format. Keep editable masters separate from derived game files. Follow the project's import and version control conventions.
3. **Choose a permitted source.** Respect required providers, quality criteria and local-only or procedural constraints. Check evidence for the intended modification, distribution and credits, including bundled dependencies. Flag unknown terms and keep affected material out of unauthorized use. Continue with a permitted alternative when it meets the brief. Preserve originals and keep any substitute clearly identified. Inspect unfamiliar packs before importing. Exclude unrelated scripts and plugins, and keep untrusted code out of the working project.
4. **Make and inspect a representative piece.** Use the available specialist or local tools. For external work establish transfer and spending authority separately, including what may leave the project. A key or sample file grants neither. Keep secrets private. Save accepted job IDs and checkpoints immediately. Reconcile an uncertain submission before any replacement. Follow the [recovery steps](references/production-record.md#resume-without-duplicating-work) and the provider's actual capabilities.
5. **Fit before multiplying.** Compare with the accepted reference and adjoining pieces at play scale. Inspect each consequential intermediate before a dependent operation such as rigging. For project work, try the first piece in the active scene before expanding. When the user's taste decides the result, show that piece early and continue independent work. Correct the source or import setting causing the problem, rebuild affected derivatives and finish the requested set. Preserve good variants and pending work when direction changes.
6. **Accept each piece on its own.** Open every generated or edited image at full size and check it against the [image review](references/media-checks.md#illustrations-portraits-and-generated-images). A contact sheet shows whether the set belongs together. It cannot approve a single picture.

## Prove the handoff

- Reopen from a clean import or rebuild in a disposable copy when stale caches could hide missing files. Check the delivered target's paths, case, dependencies and load errors. Keep raw sources, private inputs and provider records out of distributable output unless specifically intended and permitted.
- Trigger the real use and inspect the rendered frame or audible event. Check the next action and one likely failure such as another scale, a repeated trigger, a rejected action, a loop seam or a scene reload. Verify affected budgets on the requested target. Keep mechanics, hit areas, event timing and user settings intact unless a change is requested.
- Distinguish what was produced, imported, observed in play and included in a tested build. Link the relevant files, source and credit records, evidence and pending work. Mark unavailable checks and temporary substitutes explicitly. A successful conversion alone cannot establish player-visible or audible results.

**Next in a larger job.** When an asset adds or changes the timing of an action, load the game-feel skill. Before reporting that it works in play, load the game-qa skill. Do this only when the job continues there, the skill is available and it is not already in view. An inventory or file delivery ends here.
