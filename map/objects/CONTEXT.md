# Objects — durable contracts and evidence

## Inputs

- Working: the affected object selected from [Change-impact routes](../effects/CONTEXT.md).
- Reference (every change): `../_meta/schema.md` and `../_templates/object.md`.

## Process

1. Open only the affected card and its owning source. Check direct readers and writers, not transitive effects.
2. Update its evidence and regenerate the shelf index with the command in the [map contract](../CONTEXT.md).

## Outputs

Source-cited cards in the [evaluation](evaluation/_index.md), [delivery](delivery/_index.md), or [validation](validation/_index.md) shelf.

## Check

For each updated card, follow **See** to its source and verify one **Hits** and one **Does not hit** claim. Stop on a mismatch; the [map check](../CONTEXT.md#check) records the verdict.
