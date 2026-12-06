# CorpusCI system map — maintenance contract

One job: locate the owners and first-order consumers of a change. This is a system map, not a second product spec or a pipeline for running CorpusCI.

## Inputs

- Working (this change): the requested behavior and the affected card selected via `effects/CONTEXT.md`.
- Reference (every change): `_meta/schema.md`. Follow source links from the selected cards; load only the cited ranges or functions.

Do not load the entire benchmark data, results, or map. Only open those inputs when the selected route requires them.

## Process

1. Follow the route, check the owning source, then inspect the named consumers. Keep current code separate from historical plans and research hypotheses.
2. When a mapped contract changes, recheck the affected cards, update their citations and verified revisions, and regenerate their indexes. From the repository root:

   ```sh
   python3 -I map/_tools/index.py map/objects/evaluation map/objects/delivery map/objects/validation
   ```

3. Add a card only for a durable object or a process that actually runs, using the corresponding file in [`_templates/`](_templates/). Prefer updating an existing route over adding another tier.

## Outputs

Updated cards, generated indexes, and impact routes in this tree. A card's frontmatter says what source revision was verified; the map is not a record of current gate results.

## Check

Run `python3 -I map/_tools/links.py` from the repository root, then cold-walk one changed route from the repository entry to its source and test. Stop if a path, citation, or impact claim does not check out. Record the walk verdict in `check.md`.

## Deliberate exceptions

- The shelves are not numbered: changes route by contract, not by a fixed execution order. The steps inside each process card carry any real sequencing.
- Existing sources, tests, workflows, and results stay at their established paths. In particular, map Markdown stays outside `docs/`, the CLI's default corpus root. The existing reports and Git history carry run state; the map does not add a parallel run-output tree.
