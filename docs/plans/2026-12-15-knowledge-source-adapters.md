# Knowledge Source Adapters Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Gate PostgreSQL and S3 knowledge releases against replayable captures, with Git as an adapter and no break to the Git workflow.

**Architecture:** Git revisions and saved captures both assemble the same neutral `Snapshot`. Source adapters only read a stable-ID document map; the capture writer owns its versioned format and the CLI owns evaluation inputs, provenance and report mode. The existing gate and staging digest semantics remain shared.

**Tech Stack:** Python 3.12+, standard-library argparse and unittest; optional `psycopg[binary]` and `boto3` only for capture.

**Spec:** [Knowledge source adapter design](../specs/2026-12-15-knowledge-source-adapters-design.md)

## Global Constraints

- No scheduler, live-change alerts, CDC, triggers, cross-object transactions, source writes, promotion service, index builder, or new GitHub status mode.
- Existing Git commands, digests, GitHub evidence links, report consumers and no-install quickstart remain compatible.
- Both case inputs keep the existing requirement of at least one case. Exact-byte evaluation and retention digests and the staging digest protocol do not change.
- Do not trim/case-fold IDs or normalize Unicode or line endings. Never surface raw backend exceptions that could include credentials, SQL or contents.
- Keep Git report schema v1 and literal `base_commit`/`candidate_commit` semantics. Use report schema v2 for snapshot mode. Mixed modes are usage errors.
- Verify only scoped tests and directly affected consumers after edits. Use the session's selective `commit` namespace for commits; never stage unrelated changes. Query available language-server references before changing exported symbols.

## Review Focus

- A capture containing edited documents and an old digest is rejected before service calls (Tasks 2 and 5).
- A corrupt base does not erase trustworthy candidate identity in an incomplete report (Task 5).
- A later S3 list page or body fails after earlier successful reads; no partial artifact is usable (Tasks 4 and 5).
- A PostgreSQL query accidentally attempts to write; the account/transaction cannot publish it or leak the statement (Task 3).
- An empty candidate is distinguishable from failed scope and exposes the last document as deleted (Tasks 2 and 5).

## Ownership and dependencies

Task 1 owns the core/legacy migration. Task 2 owns the artifact and its adapter protocol. Tasks 3 and 4 use the protocol without editing the artifact or CLI and can run independently after Task 2. Task 5 integrates all deliverables and owns the public documentation. Each task leaves a testable deliverable; no backend needs the other SDK.

---

### Task 1: Extract Git I/O from the evaluation core

**Files:** Create `corpusci/sources/__init__.py`, `corpusci/sources/git.py`; modify `corpusci/snapshot.py`, `corpusci/gate.py`, `corpusci/report.py`, `corpusci/__main__.py`, `corpusci/github.py`, `corpusci/impact.py`, `pilot/staging.py`; tests `tests/test_snapshot.py`, `tests/test_gate.py`, `tests/test_impact.py`, `tests/test_review.py`; preserve `tests/test_cli.py`, `tests/test_github.py`, `tests/test_pilot_staging.py` coverage.

**Interfaces:** `GitSource(repo: Path, commit: str, docs_dir: str = "docs")` has `name = "git"`, `read_documents() -> dict[str, str]`, and `read_check_input(cases_path: str, reviews_path: str) -> Snapshot`. `build_snapshot(docs: dict[str, str], cases_blob: bytes, cases_label: str, reviews_blob: bytes, reviews_label: str, *, source_sha256: str | None = None) -> Snapshot`. The optional digest is internal and only supplied after artifact verification; do not hash the same corpus twice. `Snapshot` has existing documents, cases, retentions and digests but no commit. `write_report(report: RunReport | RunError, output_dir: Path, revisions: GitRevisions, web_repo: str | None = None) -> None`. `RunError(error: str)`; `GitRevisions(base_commit: str, candidate_commit: str)`.

- [ ] **Adapt the Git snapshot tests to the new Git source interface.** Existing committed-bytes, source digest, symlink, invalid commit, evaluation and optional reviews tests must pass under it. Add `test_reports_legacy_git_revision_fields` to the existing refund walkthrough if needed to pin v1, both commit IDs and immutable evidence URL. Update pure evaluation fixtures to no longer supply commits.
- [ ] **Run the failing source tests.** `python3 -m unittest discover -s tests -p test_snapshot.py`; expected failure references the not-yet-defined Git adapter, not Git setup or fixture validation.
- [ ] **Move Git reads and assemble a neutral snapshot.** Move Git commit validation, tree, blob and docs I/O into `sources/git.py`; update `github.py` to import the Git commit validator there and `pilot/staging.py` to use `GitSource` directly. Reuse a single tree in `GitSource.read_check_input`. Extract byte-based shared evaluation parsing and keep its exact validation and SHA-256. Stop attaching Git fields to `gate.RunReport`; supply `GitRevisions` at the renderer and keep legacy JSON key types and Markdown unchanged. Change only the Git-specific claim in `impact.py`'s module text, not retrieval.
- [ ] **Run Git and evaluator regression files.** `for name in snapshot gate impact review cli github pilot_staging; do python3 -m unittest discover -s tests -p "test_$name.py" || exit; done`; all pass. The refund test covers review, wrong answer and pass, and the GitHub tests cover the commit-specific consumer.
- [ ] **Commit** the core migration with scoped verification evidence.

### Task 2: Define and verify the capture artifact

**Review:** per-task — persisted format and atomic publication

**Files:** Create `corpusci/capture.py`, `tests/test_capture.py`; modify `corpusci/sources/__init__.py`.

**Interfaces:** `SourceAdapter(Protocol)` exposes `name: str` and `read_documents() -> dict[str, str]`. `Capture(corpus: str, adapter: str, source_sha256: str, documents: dict[str, str])`; `capture_source(source: SourceAdapter, *, corpus: str, output: Path, allow_empty: bool = False) -> Capture`; `read_capture(path: Path) -> Capture`; errors become `SnapshotError`.

- [ ] **Write capture contract tests.** `test_exact_digest_independent_of_order` writes Unicode text with CRLF in two insertion orders and checks both readbacks against `source_digest`. `test_rejects_edited_or_ambiguous_artifact` mutates text without the digest and separately injects a duplicate field, unsupported version (including `true`), invalid ID, non-text value and invalid UTF-8; none may load. `test_preserves_existing_artifact` tries a new capture at an occupied output path and asserts the original bytes survive. `test_empty_requires_explicit_capture_opt_in` verifies default rejection and an explicitly saved/read empty map. `test_source_failure_creates_no_artifact` checks the target stays absent.
- [ ] **Run the failing tests.** `python3 -m unittest discover -s tests -p test_capture.py`; expected capture API import failure.
- [ ] **Implement the artifact.** Reuse `load_json`, `CASE_ID` and `source_digest`; enforce the exact spec keys, types and supported versions, strict UTF-8 and single-line IDs. Use temporary-file write and atomic no-clobber publication on the same filesystem (hard link the completed mode-0600 temp file, then unlink the temp file); map I/O errors without dumping payloads. Compute the digest once on capture, recompute on load and return the verified digest for snapshot construction. Check corpus validity and translate source/serialization errors before publishing. No credentials or network locator fields.
- [ ] **Run the artifact tests.** `python3 -m unittest discover -s tests -p test_capture.py`; all pass.
- [ ] **Commit** the artifact and protocol with scoped verification evidence.

### Task 3: Capture a PostgreSQL query

**Review:** per-task — authentication and read-only access

**Files:** Create `corpusci/sources/postgresql.py`, `tests/test_postgresql_source.py`.

**Interfaces:** `PostgreSQLSource(dsn: str, query_file: Path)` has `name = "postgresql"` and `read_documents() -> dict[str, str]`. Consumes `SourceAdapter` and `SnapshotError`; caller obtains `dsn` from `CORPUSCI_POSTGRES_DSN`.

- [ ] **Write adapter behavior tests.** `test_rows_capture_by_stable_ids` captures exact SQL result text in reverse row order and verifies the saved map and digest. `test_refuses_duplicate_null_and_nontext_rows` covers duplicate IDs, NULLs, wrong column names/types and non-text data. `test_query_failure_keeps_credentials_out_of_errors` simulates a backend rejecting a query in a read-only transaction, asserts no SQL/DSN appears in the message and no artifact is published. Verify missing psycopg errors name the installable dependency. Use deterministic cursor/connection fixtures; when a local disposable server is available, also exercise the read-only rejection with the real driver and verify an inserted row did not appear.
- [ ] **Run the failing tests.** `python3 -m unittest discover -s tests -p test_postgresql_source.py`; expected missing adapter failure.
- [ ] **Implement `PostgreSQLSource`.** Read the one trusted UTF-8 SQL file; import psycopg only at capture time. Open a connection with a bounded connect timeout, set it read-only before any statement, and execute the query with single-statement extended execution (`prepare=True`). Check description names and text columns and validate/deduplicate while iterating rows; no extra list of rows. Sanitize expected driver and decode/I/O failures. Close resources using driver context managers. Do not pass parameters from captured data or expose the DSN in object repr/error messages.
- [ ] **Run adapter tests.** `python3 -m unittest discover -s tests -p test_postgresql_source.py`; all pass. If a disposable local PostgreSQL runtime is available, run a controlled read/write fixture against it and record its result separately.
- [ ] **Commit** the PostgreSQL adapter with scoped verification evidence.

### Task 4: Capture a published S3 release prefix

**Review:** per-task — credential boundary and concurrent mutation

**Files:** Create `corpusci/sources/s3.py`, `tests/test_s3_source.py`.

**Interfaces:** `S3Source(bucket: str, prefix: str)` has `name = "s3"` and `read_documents() -> dict[str, str]`. Consumes `SourceAdapter` and `SnapshotError`; client uses boto3's usual credential and region discovery.

- [ ] **Write adapter behavior tests.** `test_reads_all_pages_and_normalizes_release_prefix` covers bodies on multiple pages, exact UTF-8 text, release-relative IDs, files outside the suffix filter, and no dependence on listing or GET order. `test_listing_or_body_failure_does_not_publish_partial_capture` fails after one good object, for both later-page and later-body failures. `test_get_fails_when_listed_etag_no_longer_matches` rejects overwrite/disappearance rather than capturing newer content. Also exercise invalid UTF-8 and an invalid prefix and verify safe errors. Use a deterministic S3 client fixture with opaque ETags and streaming bodies; verify through boto3 `Stubber` as available without AWS credentials.
- [ ] **Run the failing tests.** `python3 -m unittest discover -s tests -p test_s3_source.py`; expected missing adapter failure.
- [ ] **Implement `S3Source`.** Lazily create the client; require explicit slash-terminated prefix. Use `list_objects_v2` paginator and fetch qualifying keys with `get_object(Bucket=..., Key=..., IfMatch=listed_etag)`. Strip exactly the prefix from each selected key; never transform path components, hash metadata as content, or ignore a failed page/body. Fully read and close each body before moving on. Reject duplicate logical IDs and handle boto/client/decode failures with safe text. Do not claim listing is atomic or read external mutable pointers as evidence links.
- [ ] **Run adapter tests.** `python3 -m unittest discover -s tests -p test_s3_source.py`; all pass. Exercise a real AWS bucket only when an explicitly provided test prefix and credentials are available; do not use production data or provision cloud resources as part of the default verification.
- [ ] **Commit** the S3 adapter with scoped verification evidence.

### Task 5: Wire capture, offline checks, and report schemas into the CLI

**Review:** per-task — fail-closed release gating and report contract

**Files:** Modify `corpusci/__main__.py`, `corpusci/report.py`, `README.md`, `map/effects/CONTEXT.md`, `map/objects/evaluation/snapshot.md`, `map/objects/delivery/report.md`, `map/processes/evaluate-change.md`, `tests/test_cli.py`, `tests/test_github.py`.

**Interfaces:** `capture {git,postgresql,s3}` with backend-specific flags in the spec; shared `--corpus` and `--out`, and `--allow-empty` only for PostgreSQL/S3. `source-id --snapshot PATH` is exclusive of Git flags. `check --base-snapshot BASE --head-snapshot HEAD --base-cases BASE.jsonl --head-cases HEAD.jsonl --out REPORT_DIR [--head-reviews REVIEWS.jsonl]`. `CaptureIdentity(corpus: str, adapter: str, source_sha256: str)` and `CaptureRevisions(base: CaptureIdentity | None, candidate: CaptureIdentity | None)` extend `write_report`'s `revisions` parameter to `GitRevisions | CaptureRevisions`. The successful v2 output recycles the gate digests; the sparse error output takes identity from whatever captures were independently validated.

- [ ] **Write CLI acceptance tests.** `test_git_capture_matches_git_source_id` verifies the existing source fingerprint, the captured digest and `source-id --snapshot` agree. `test_saved_captures_gate_a_release_without_reopening_source` uses stable IDs in a captured fixture, removes access to the source, asserts added/modified/deleted deltas and v2 provenance, then sees exit 2 for stale expectations, exit 3 for a stale staging index after the case edit, and exit 0 for the correct index and answer. Include a run with a permitted empty head showing the final deletion and no fabricated evidence. `test_invalid_capture_is_incomplete_without_services` covers digest tamper, different corpus, missing explicitly supplied reviews and unreadable inputs, including the sparse v2 error keys and retained peer identity; judge/app never called. `test_snapshot_usage_rejects_git_flags` asserts argparse exit 2 without a report for incomplete or mixed command forms. Add capture failures at the CLI boundary (missing DSN/SDK, later S3 read, occupied target), checking exit 3, no partial output and no leaked credentials. In GitHub tests, give the publisher a v2 report and check that it does not post a status.
- [ ] **Run the failing CLI cases.** `python3 -m unittest discover -s tests -p test_cli.py`; expected new-mode tests fail because the CLI does not yet recognize those flags. The old-path tests remain green.
- [ ] **Implement CLI routing and v2 reports.** Keep the current Git defaults and `main(..., app_url=...)` entry point. Resolve and validate mode-specific flags before I/O (track explicit options, then apply Git defaults). Construct exactly the selected capture adapter and print its saved digest only on success. In snapshot check, independently validate both captures before checking corpus equality or reading eval inputs; collect valid identities even when a peer fails. Use the CLI's existing service setup and shared gate for both modes. Read cases and provided head reviews as bytes, with omitted reviews represented by `b""`. Render literal Git v1 fields/links only with `GitRevisions`; render v2 digests, adapter names and comparison status with `CaptureRevisions`, and no Git links. A configuration or capture error uses the sparse report shape in the spec. No fallback to a live read.
- [ ] **Document the release workflow and routes.** Update the top-level README with runnable PostgreSQL query and S3 prefix commands, explicit SDK installs, read-only DB role and S3 `ListBucket` (prefix-scoped) / `GetObject` grants, bootstrap and baseline publication, immutable S3 prefix, Git compatibility, staging provenance, review-approval ownership, and confidential artifacts. Explain what an empty capture means and what this release does not automate. Update the map's snapshot, report and check routes to the new owners without claiming unverified historical revisions.
- [ ] **Run the end-to-end and compatibility files after the last edit.** `for name in cli github snapshot capture postgresql_source s3_source gate review impact pilot_staging; do python3 -m unittest discover -s tests -p "test_$name.py" || exit; done`; all pass. Use a fresh report path for each attempt. The test files cover the shared callers and the documented named edge cases without running research benchmarks.
- [ ] **Commit** the CLI release workflow and report integration with scoped verification evidence. Complete whole-branch review before delivery. Distinguish real-service smoke evidence, when available, from fixture-only coverage.
