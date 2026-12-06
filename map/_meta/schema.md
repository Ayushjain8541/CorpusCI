# System map schema — card metadata and evidence

Use kebab-case filenames. The map has two card types. Copy a [template](../_templates/) when adding one.

| Field | Use |
| --- | --- |
| `type` | `object` for a durable interface or artifact; `process` for a movement that actually runs. |
| `cluster` | Object shelf: `evaluation`, `delivery`, or `validation`. |
| `universe` | `live` for an in-use contract, `leftover` for retained but superseded material, `ghost` for named but unwired work. Historical benchmark results are live as evidence, not runtime features. |
| `status` | `verified` or `stale`. A card is verified only at its recorded revision and with a source citation. |
| `verified_at`, `verified_revision` | ISO date and Git revision of the source used to verify the card. |
| `entity` | Object's primary owning path relative to the card. |
| `consumes`, `produces` | Process edges to object cards, relative to the process card. |
| `description` | One line for the generated object index. |

Cite source by relative link with a line range for code. Keep effects first-order: name test or consumer routes under **Hits**, and rule out a nearby but unrelated contract under **Does not hit**. Record an external consumer on the card it points into when the owner identifies one; the internal graph cannot discover those consumers.
