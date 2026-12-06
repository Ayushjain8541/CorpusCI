# Processes — follow a check from input to output

## Inputs

- Working: choose the entry point affected by the change, [local evaluation](evaluate-change.md) or [GitHub dispatch](publish-pr-result.md).
- Reference (every change): `../_meta/schema.md` and `../_templates/process.md`.

## Process

1. Trace the selected movement in order. Follow only the linked input, output, and directly affected consumer.
2. When it changes, update its card and adjust the [impact routing](../effects/CONTEXT.md) if the entry point or owner changed.

## Outputs

Cited movement cards with links to the objects they consume and produce.

## Check

Trace the named entry point to the claimed output and follow the consumer to its test or workflow. Stop on a mismatch; the [map check](../CONTEXT.md#check) records the verdict.
