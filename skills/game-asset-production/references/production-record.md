# Production record

Use the project's existing inventory, credits and progress note. Record only relevant fields. A source can feed several runtime uses. A runtime file can depend on several sources.

## Compact handoff

| Field | What lets someone continue the work |
| --- | --- |
| Role and priority | Stable ID, player action, state or scene, required variants, next dependency and reason for priority |
| Source and permission | Author or provider, original path or source link, revision, terms or permission evidence, permitted uses, changes and exact required notices with destination |
| Production | Reuse, adapt, create or defer, editable master, recipe or tool version where it matters, approved reference, allowed inputs, budget and known spend |
| Delivery | Derived paths, consumer and import settings per target, related files, limits and a way to restore the working version |
| Verification | Tested version and target, input, expected cue, protected behavior, observed result, evidence and remaining work |

If terms, cost or approval cannot be established, record the unknown and its consequence. Distinguish an estimate from an actual charge. Keep any required public credit with the release. Keep credentials, signed URLs and private job notes out of that credit.

## Worked example — one lantern, two consumers

A game awards a lantern for a successful delivery. Its counter must still work if the icon is unavailable. The art brief reserves a bright diamond for a lit lantern.

- **First piece.** Reuse the team's approved vector master from its recorded revision under the project's recorded permission for both builds. Retain the source notice. No provider job or spend. If the permission only covers one build, hold the other use.
- **In the world.** Draw the 64-unit square centered at 48 screen pixels. Keep the brass loop, dark rim and light center legible on water. Leave the trigger and pickup radius alone.
- **In the counter.** Use the same master at 24 pixels beside the count. Reserve layout space before load. If the rim closes up, derive a small variant with fewer ribs while preserving the loop, diamond and pivot. Keep the text label and value available.
- **Acceptance.** On pickup the world token disappears and the count increases once. A blocked move leaves the count alone. Compare the next available token with the counter at the narrowest supported size. Restart to detect stale state. Attach actual captures after testing and list untested builds separately.

## Resume without duplicating work

1. Record the operation, provider, accepted ID, local checkpoint, expected output, input revision, next stage and remaining authorized spend in the private work record. Determine whether a change affects the source, derivative or only its binding.
2. Before submitting anything, inspect existing outputs and pending work. Resume an accepted job through supported status or download operations. For a rate limit or interrupted download, retry safe reads within a bounded wait and respect provider retry guidance. Keep pending work resumable.
3. If submission may have succeeded, reconcile the checkpoint or authorized provider history. If still uncertain, report the possible charge and obtain authorization before risking a duplicate. Do not invent a resume API or assume the job failed.
4. For missing access, rejected credentials, exhausted credits or invalid input, identify the actual constraint. Avoid paid retries for access or budget failures. Correct invalid inputs only within scope. If a result is unusable, preserve it and isolate the failed stage before retrying within budget.
5. When the brief changes, retain usable outputs and mark obsolete tasks. Recheck transfer, cost and scope for new work. Continue independent local work. Disclose any unmet quality or delivery requirement.
