# Knowledge source adapters: release gate

## Goal

A RAG team should be able to gate a knowledge release when the text it indexes lives in PostgreSQL or S3, without mirroring that text to Git. CorpusCI still reports added, modified and deleted documents, flags outdated expectations, and checks eligible answers on the intended staging index. Git remains a first-party adapter. Existing Git commands, digests, GitHub evidence links, report consumers and no-install quickstart remain compatible.

The first release is a **pipeline-invoked release gate**. Teams capture a candidate before promotion and can require `PASS` before promoting it. No scheduler, live-change alerts, CDC, triggers, cross-object transactions, source writes, promotion service, index builder, or new GitHub status mode. This is a text corpus, not a binary-document ingestion or vector-store comparison tool.

## Approach

The evaluation engine already compares document IDs and text. Move the source boundary to **read a text corpus**, not **provide a change feed**. Source adapters return `dict[str, str]` of stable logical document IDs to exact decoded text, without cases or reviews. They do not decide whether documents changed. The shared comparison computes the diff, and the existing source digest recipe hashes document IDs and UTF-8 content, independent of order and adapter metadata.

Considered alternatives:

- Comparing two live database queries or S3 prefixes during `check` saves an artifact step but makes the report difficult to reproduce and allows staging ingestion to read different content. Reject live reads during evaluation.
- PostgreSQL CDC and S3 events can start checks faster, but neither alone supplies the complete before/after text needed for retrieval and deletion detection. Leave triggering to the caller, and preserve the capture boundary for later automation.
- Choose saved captures. Git already supplies immutable revisions; the existing Git check can load directly through the Git adapter. All three adapters can also capture to the same artifact format. The artifact is the input to both staging ingestion and `check`, not a cache or a pointer back to the live store.

## Release workflow

1. One-time setup: capture the corpus backing the currently deployed index and save it together with the corresponding cases. For successive runs, use the artifacts from the last successfully promoted release, not from the last attempted check. Select and freeze a candidate release as described below.
2. Capture the candidate (`corpusci capture postgresql`, `corpusci capture s3`, or `corpusci capture git`), giving `--corpus` a stable logical name and `--out` a new artifact path. Retain the already published base artifact. Separate candidate and production query targets or prefixes are valid, with the same logical document IDs and corpus name.
3. Build and stage the candidate index from the artifact's `documents`; store `source_sha256` on that index. The staging endpoint reports the digest on the index that actually answered. Never ingest the mutable source a second time or echo the requested digest. `corpusci source-id --snapshot PATH` reads and verifies the artifact and prints its digest, with no judge, staging, Git, or backend SDK required.
4. Run `corpusci check --base-snapshot BASE --head-snapshot HEAD --base-cases BASE.jsonl --head-cases HEAD.jsonl --out REPORT_DIR`, optionally adding `--head-reviews REVIEWS.jsonl`. Cases and retentions use the existing JSONL formats. Pass the same cases file as both arguments if unchanged. To resolve expectation review, change the candidate cases or retention file and rerun with the unchanged captures; the source digest does not change.
5. The caller promotes only after a pass, and publishes the candidate artifact and cases as the next baseline only after promotion succeeds. Capture alone never changes the baseline. Protect artifacts like the original knowledge base: they contain full text, not just hashes.

If the exact deployed corpus cannot be recovered, establish a verified baseline by building and deploying an index from a controlled capture before enabling the gate. Do not assume that current live data backs an older index. The caller's protected CI workflow also owns approval of case edits and retention records, for example by sourcing them from a reviewed repository or an approved release artifact. A review key binds inputs; it is not an authorization credential.

Both case inputs keep the existing requirement of at least one case. An intentionally empty corpus can be checked against that contract, but the release that decommissions the evaluation suite itself is outside this gate.

## Adapters

| Adapter | Scope and stable document ID | Capture consistency |
| --- | --- | --- |
| Git | `--repo`, `--commit`, `--docs-dir` (default `docs`); keep existing repo-relative Markdown paths, mode/path validation and immutable commit reads. | Exact Git commit. Git `check` reads docs and evaluation records from the same commit, without traversing the commit tree twice. |
| PostgreSQL | `--query-file` with trusted SQL selecting exactly two columns named `document_id` and `content`, both PostgreSQL text, under `CORPUSCI_POSTGRES_DSN`. Use stable IDs (cast a primary key to text if needed); never use row number. Result order is irrelevant. | One statement in a read-only transaction reads a single MVCC snapshot. Use read-only credentials; credentials stay in the environment and are never written to the artifact or echoed on failure. |
| S3 | `--bucket` and non-empty `--prefix` ending in `/`; list all pages, read only lower-case `.md` and `.txt` objects. Document ID is the key **relative to** the prefix so prefixes can change across releases. Use AWS's normal credential and region lookup. | The publishing pipeline must finish writing a release prefix and keep it unchanged throughout capture. `GetObject` uses `IfMatch` with the listed ETag so a detected overwrite or disappearance fails the capture. ETags are not content digests and S3 listing is not a point-in-time, multi-object transaction; conditional reads cannot detect every concurrent mutation. |

PostgreSQL duplicate IDs or NULL/malformed rows, invalid UTF-8, partial S3 listing/read failures and other adapter errors must fail the entire capture, without publishing an artifact. PostgreSQL and S3 permit a successful empty capture only with explicit `--allow-empty`, for intentional removal of the last document. Without it an empty result signals likely bad scope or incomplete publication. Git retains its current nonempty-Markdown rule. All captures use the same strict artifact validation. Add `psycopg[binary]` and `boto3` as optional, separately installable dependencies; imports are lazy and missing SDKs produce an actionable error only for that adapter. Document the exact credentials and least privileges needed. Never surface raw backend exceptions that could include credentials, SQL or contents.

The first release targets corpora that fit the current in-memory retrieval pipeline: both captures and their retrieval indexes must fit the runner. S3 makes one GET per selected object. There is no new service-size guarantee or distributed indexing path.

## Persisted inputs and compatibility

The capture artifact is a UTF-8 JSON object with `schema_version: 1`, `corpus` (stable user-specified name using the existing case-ID alphabet), `adapter` (`git`, `postgresql`, `s3`), `source_sha256` and `documents` (JSON object from nonempty single-line IDs to text). Do not trim/case-fold IDs or normalize Unicode or line endings. Reject invalid UTF-8, duplicate JSON fields, unsupported versions, an unexpected schema, invalid IDs (including control characters), non-text values and a source digest mismatch. Write the artifact atomically to a new file only, with restrictive default permissions; do not overwrite an earlier artifact. The checksum verifies document data, not who created the artifact; CI must fetch it from trusted storage. Neither the DSN, raw SQL, nor AWS credential values appear in it.

Snapshot-mode `check` requires matching `corpus` names; adapter names need not match if IDs refer to the same logical documents. Evaluation inputs remain independent, with exact-byte case and retention digests and unchanged review-key semantics. Missing or malformed inputs fail closed (`INCOMPLETE`, exit 3); a missing reviews argument means no retention records, but an explicit unreadable file fails. Reject mixed Git/snapshot flags and don't allow `--web-repo` for snapshot checks. PostgreSQL and S3 evidence uses saved document IDs, line ranges and excerpts, not links to mutable data.

Distinguish command-line usage errors (argparse exit 2, no report) from failures loading validly specified inputs (exit 3, incomplete report).

Keep Git report schema v1 and literal `base_commit`/`candidate_commit` semantics so the publisher's exact-PR check is unchanged. Use report schema v2 for snapshot mode: the same status, coverage, eval and source digests, document delta and case results, with `corpus`, `base_adapter` and `candidate_adapter` instead of the commit fields. The two source digests identify the checked captures; incomplete reports may have null source identity when a capture could not be read. The gate consumes backend-neutral snapshots and never opens the storage backends. The renderer chooses the wire schema and links from the checked revision kind; snapshot reports cannot be published as GitHub PR statuses by the existing wrapper. A stale staging digest still produces `INCOMPLETE` before comparing answers, and only for cases that reach staging, as in Git mode.

A v2 input/configuration error report contains `schema_version`, `status: "INCOMPLETE"`, `error`, `cases: []`, `corpus`, `base_adapter`, `candidate_adapter`, `base_source_sha256`, and `candidate_source_sha256`. Adapter and digest are null for an unreadable or invalid capture and present for each capture successfully validated. The corpus is null unless both validated captures agree on it. Only a completed evaluation report promises case/retention digests and document delta.

## Verification criteria

- Git check and GitHub publisher behavior and wire schema are unchanged; Git captures produce the same source digest as legacy `source-id` for the same documents.
- Capture from a real PostgreSQL server and a test AWS S3 bucket when available; exercise repeatable backend behavior with deterministic fixtures in standard regression tests. Verify order independence, add/edit/delete, empty capture opt-in, complete pagination, credential-safe failures, duplicate/malformed data, conditional-read failure and refusal to clobber an existing artifact. Do not require cloud credentials for the default test path.
- Saved-artifact check works without either SDK or Git configuration and survives source mutation after capture. A refund policy change yields review required with an obsolete expectation, incomplete with a stale staging index after the expectation is fixed, and pass with the right index and answer. Corrupt or mismatched input cannot reach the judge or staging. Existing Git tests and externally observable behavior stay intact.
