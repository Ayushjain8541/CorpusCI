# CorpusCI MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship one GitHub PR workflow that detects stale RAG expectations, ties their resolution to the PR review, and gates release on the staging application's answers.

**Architecture:** CorpusCI reads immutable Git source and evaluation snapshots, then checks affected expectations against evidence drawn directly from the candidate documents. After resolution, it queries the staging application through one adapter and verifies the source digest reported by the index before comparing the answer. The CLI and the GitHub status share one report and gate policy.

**Tech Stack:** Python 3.12+, Git, `unittest`, JSON Lines, an OpenAI-compatible judge endpoint, and GitHub Actions with commit statuses.

**Spec:** [CorpusCI product brief](../../PRODUCT_BRIEF.md)

## Global Constraints

- Python 3.12+, Git, and Python standard library only. Judge and staging endpoints come from trusted configuration.
- Read UTF-8 Markdown and one JSON Lines evaluation file from Git commits. Each case contains a stable ID, a question and an expected answer.
- One staging HTTP answer adapter with reported index provenance. The user's existing pipeline builds the candidate index.
- `PASS`, `FAIL`, `REVIEW_REQUIRED`, or `INCOMPLETE`. `PASS` is the only successful CI status. Repository branch protection separately requires human approval and an up-to-date branch.
- Keep approval in the eval or retention diff and PR review. Keep source judging independent of the application. Preserve the existing provisional validation fixtures and scores. Use local deterministic doubles for implementation tests.

## Review Focus

- A docs path turns into a symlink. The reader rejects it without following it. Task 1.
- A new rule uses different words while the old source remains untouched. A small document delta reaches the source judge directly. Task 2.
- A reviewer previously retained an expectation and the source later changes. The previous resolution cannot clear the new flag. Task 3.
- The app returns the right answer with a stale index digest. The run is incomplete, and the answer comparator is skipped. Task 4.
- The PR head changes after the report was produced. The publisher refuses to attach a result to the newer head. Task 6.

## File structure

| Path | Responsibility |
| --- | --- |
| `corpusci/__init__.py`, `corpusci/snapshot.py` | Package and immutable Git snapshots, source/case/retention digests, input validation |
| `corpusci/retrieval.py`, `corpusci/impact.py` | Shared lexical retrieval and per-case candidate source evidence |
| `corpusci/review.py`, `corpusci/judge.py` | Source judgments, common judge transport, and proof that a retention matches the current inputs |
| `corpusci/app.py`, `corpusci/gate.py` | Staging adapter, answer judgments, and end-to-end report state |
| `corpusci/__main__.py`, `corpusci/report.py` | Local CLI, JSON report and Markdown report |
| `corpusci/github.py`, `examples/github/corpusci.yml`, `examples/github/CODEOWNERS.example`, `README.md` | Trusted PR integration, required status, and installation and pilot guide |
| `tests/test_snapshot.py` through `tests/test_github.py` | One test file per task, with a complete offline CLI scenario in `tests/test_cli.py` |
| `validation/evidence.py`, `validation/stale.py` | Keep public pilot imports working when sharing the existing retrieval core |

## Task 1 — Read and fingerprint Git inputs

**Files:** Create `corpusci/__init__.py`, `corpusci/snapshot.py`, and `tests/test_snapshot.py`.

**Interfaces.** `Case(id: str, question: str, expected_answer: str)`, `Retention(id: str, review_key: str, reason: str)`, and `Snapshot(commit: str, docs: dict[str, str], cases: dict[str, Case], retentions: dict[str, Retention], source_sha256: str, cases_sha256: str, retentions_sha256: str)` are frozen dataclasses. `read_snapshot(repo: Path, commit: str, docs_dir: str = "docs", cases_path: str = "corpusci/cases.jsonl", reviews_path: str = "corpusci/reviews.jsonl") -> Snapshot` and `read_docs(repo: Path, commit: str, docs_dir: str = "docs") -> dict[str, str]` raise `SnapshotError` for invalid inputs. `source_digest(docs: Mapping[str, str]) -> str` hashes canonical JSON of `{path: sha256(blob_bytes)}` using sorted keys, compact separators, UTF-8 and literal Unicode characters. Dataset and retention digests hash the raw Git blob bytes. Missing retention files use the SHA-256 of empty bytes.

- [ ] **Write tests in `tests/test_snapshot.py`.** Use temporary Git repos with two commits and a dirty worktree. Pin the following assertions, with `base` and `head` loaded from their full commit IDs.

  ```python
  # test_snapshot_uses_git_bytes_even_with_local_edits
  self.assertIn("30 days", base.docs["docs/refunds.md"])
  self.assertIn("14 days", head.docs["docs/refunds.md"])
  self.assertNotEqual(base.source_sha256, head.source_sha256)
  # test_expectation_edit_does_not_move_source_revision
  self.assertEqual(head.source_sha256, eval_edit.source_sha256)
  self.assertNotEqual(head.cases_sha256, eval_edit.cases_sha256)
  # test_rejects_symlink_and_duplicate_case_id
  with self.assertRaisesRegex(SnapshotError, "regular Git blob"):
      read_snapshot(repo, symlink_commit)
  with self.assertRaisesRegex(SnapshotError, "duplicate case id"):
      read_snapshot(repo, duplicate_commit)
  ```

- [ ] **Run the red tests.** `python3 -m unittest discover -s tests -p test_snapshot.py` fails on the missing module.
- [ ] **Implement the snapshot reader.** Read full 40-hex immutable commit IDs with `git ls-tree -r -z` and `git cat-file blob` by object ID, using argv and Git's regular file modes. Read only `.md` descendants of the configured relative docs root and the two configured JSONL files. Require canonical repository-relative POSIX paths, strict UTF-8 and unique IDs in each file. Require at least one case and one Markdown file. Blank JSONL lines may be ignored. Reject malformed records and empty values with the path and line number. Use case IDs matching `[A-Za-z0-9][A-Za-z0-9_.-]*`, 64 lowercase hex for retention keys, and preserve exact question and answer strings. Reject symlinks and submodule entries within configured inputs. Do not read files from the worktree.
- [ ] **Run the green tests.** `python3 -m unittest discover -s tests -p test_snapshot.py` passes.
- [ ] **Commit.** `git add corpusci/__init__.py corpusci/snapshot.py tests/test_snapshot.py && git commit -m "Read immutable CorpusCI inputs from Git"`

## Task 2 — Find affected cases and collect candidate evidence

**Files:** Create `corpusci/retrieval.py`, `corpusci/impact.py`, `tests/test_impact.py`. Modify `validation/evidence.py` and `validation/stale.py` at their `BM25` and `fused_retrieve` definitions and imports.

**Interfaces.** Consumes `Snapshot`. `Evidence(path: str, start_line: int, end_line: int, text: str)` uses one-based inclusive lines. `Impact(case_id: str, reasons: tuple[str, ...], candidate_evidence: tuple[Evidence, ...])`. `SourceDelta(added: tuple[str, ...], modified: tuple[str, ...], deleted: tuple[str, ...])` contains sorted paths. `find_impacts(base: Snapshot, candidate: Snapshot) -> ImpactScan` returns `ImpactScan(delta: SourceDelta, cases: dict[str, Impact])` over the union of case IDs. Reasons in canonical order are `CASE_ADDED`, `CASE_CHANGED`, `CASE_REMOVED`, `RETRIEVED_EVIDENCE_CHANGED`, `CHANGED_DOCUMENT`. Empty reasons mean the case was unselected. Removed cases contain only `CASE_REMOVED` and no candidate evidence.

- [ ] **Write tests in `tests/test_impact.py`.** Construct snapshots with the same stable IDs. Use a short new Markdown policy with paraphrased wording and an unchanged old guide. Include a deleted old guide and a docs-unchanged eval-only edit. Bind `impacts`, `deletion` and `eval_only` to the `cases` properties of their respective scans.

  ```python
  # test_small_delta_exposes_paraphrased_override
  self.assertIn("CHANGED_DOCUMENT", impacts["refund"].reasons)
  self.assertIn("docs/new-policy.md", {e.path for e in impacts["refund"].candidate_evidence})
  # test_deleted_evidence_selects_case_without_citing_deleted_source
  self.assertEqual(deletion_scan.delta.deleted, ("docs/refunds.md",))
  self.assertTrue(deletion["refund"].reasons)
  self.assertNotIn("docs/refunds.md", {e.path for e in deletion["refund"].candidate_evidence})
  # test_eval_edit_and_removed_case_are_explicit
  self.assertIn("CASE_CHANGED", eval_only["refund"].reasons)
  self.assertEqual(eval_only["retired"].reasons, ("CASE_REMOVED",))
  self.assertEqual(eval_only["hours"].reasons, ())
  ```

- [ ] **Run the red tests.** `python3 -m unittest discover -s tests -p test_impact.py` fails on the missing module.
- [ ] **Extract retrieval primitives into `corpusci/retrieval.py`.** Move `Span`, `Chunk`, `units`, `chunk_documents`, `terms`, `BM25`, and `fused_retrieve` from the pilot. Re-export each through its previous import path. Keep scoring and model code in `validation/`.
- [ ] **Implement `find_impacts`.** Compare paths and blob content to form the document inventory and separate before and after deltas. The before delta contains modified and removed documents. The after delta contains modified and added documents. For each surviving case use its candidate question and expectation in both snapshot searches. Reuse two-branch BM25 plus reciprocal rank fusion with six per branch and eight fused. Compare ordered `(path, whitespace-normalized text)` results. Independently search both document deltas. Include all chunks when a delta contains at most four chunks, in path/offset order, so small paraphrased edits enter review. Otherwise fuse the same two queries against that delta and take four chunks. Treat any chunkless search input as empty evidence. Either delta returning evidence adds `CHANGED_DOCUMENT`. Give candidate delta chunks the first slots in the evidence, then fill remaining slots from the candidate corpus, with exact path/range deduplication and eight total. Before-delta text informs impact selection only. Include candidate source evidence for any selected case. Surface the limited coverage of larger deltas in the report.
- [ ] **Run the green tests and pilot regressions.** `python3 -m unittest discover -s tests -p test_impact.py && python3 -m unittest discover -s validation/tests` passes using local fixtures.
- [ ] **Commit.** `git add corpusci/retrieval.py corpusci/impact.py validation/evidence.py validation/stale.py tests/test_impact.py && git commit -m "Collect candidate evidence from Git document changes"`

## Task 3 — Judge source support and bind retention decisions

**Files:** Create `corpusci/judge.py`, `corpusci/review.py`, and `tests/test_review.py`.

**Interfaces.** `JudgeClient(endpoint: str, model: str, api_key: str | None = None)` exposes `complete(messages: Sequence[dict[str, str]]) -> str` and raises `JudgeError(code: str)` on failed transport, missing response, or truncation. `SourceDecision(verdict: str, citations: tuple[int, ...], review_key: str | None, retained: bool, error: str | None)`. `judge_source(complete: Callable[[Sequence[dict[str, str]]], str], candidate: Snapshot, case: Case, impact: Impact) -> SourceDecision` emits `SUPPORTED`, `POTENTIALLY_OUTDATED`, `UNCERTAIN`, or `ERROR`. `retention_key(candidate: Snapshot, case: Case, verdict: str) -> str` hashes canonical JSON containing `source_sha256`, `cases_sha256`, the case ID, question, expected answer, and verdict. Use sorted keys, compact separators and UTF-8. The retention file itself is excluded from the key so a maintainer can add a decision without invalidating it.

- [ ] **Write tests in `tests/test_review.py`.** Inject a fake completion returning the cited JSON. For the retention test, copy the suggestion from the first run to the candidate's retention file. From that retained state, make separate commits that change a source document and the eval file.

  ```python
  # test_flag_requires_resolution_and_binds_to_current_source
  self.assertEqual(flag.verdict, "POTENTIALLY_OUTDATED")
  self.assertFalse(flag.retained)
  self.assertTrue(resolved.retained)
  self.assertFalse(moved_source.retained)
  self.assertFalse(edited_eval.retained)
  self.assertNotEqual(flag.review_key, moved_source.review_key)
  # test_rejects_phantom_source_id
  self.assertEqual(bad_citation.verdict, "ERROR")
  self.assertEqual(bad_citation.error, "invalid_citation")
  ```

- [ ] **Run the red tests.** `python3 -m unittest discover -s tests -p test_review.py` fails on the missing module.
- [ ] **Implement the judge transport.** Use `urllib.request` with a 30-second timeout, temperature 0 and 320 output tokens. Use `POST <endpoint>/chat/completions` and `CORPUSCI_JUDGE_TOKEN` through the caller. Require HTTPS except HTTP loopback for local development. Reject redirects. Surface a short error code without returning raw payloads or credentials.
- [ ] **Implement `judge_source` and `retention_key`.** Use a source-specific prompt and pass question, expected answer and numbered candidate evidence as structured data. Pass source content as data in the user message. Require JSON `{"status":"SUPPORTED|POTENTIALLY_OUTDATED|UNCERTAIN","sources":[1]}` with distinct, in-range integer references. `SUPPORTED` requires at least one citation. An empty evidence list yields `UNCERTAIN` without a model call. `ERROR` has no resolution key. For a review verdict, mark `retained` only when the corresponding record has the exact computed key. Record the source verdict even if the flag is resolved by retention.
- [ ] **Run the green tests.** `python3 -m unittest discover -s tests -p test_review.py` passes.
- [ ] **Commit.** `git add corpusci/judge.py corpusci/review.py tests/test_review.py && git commit -m "Revalidate expectations and bind review decisions"`

## Task 4 — Evaluate the staged app and apply the gate

**Files:** Create `corpusci/app.py`, `corpusci/gate.py`, and `tests/test_gate.py`.

**Interfaces.** `AppResponse(answer: str, indexed_source_sha256: str)` and `HttpApp(endpoint: str, api_key: str | None = None)` with `answer(question: str, source_sha256: str) -> AppResponse`. `check_answer(complete: Callable[[Sequence[dict[str, str]]], str], case: Case, response: AppResponse) -> str` returns `MATCH`, `MISMATCH`, `UNCERTAIN`, or `ERROR`. `run(base: Snapshot, candidate: Snapshot, complete: Callable[[Sequence[dict[str, str]]], str], ask: Callable[[str, str], AppResponse]) -> RunReport`. `CaseResult(case: Case, impact: Impact, source: SourceDecision | None, retention_reason: str | None, app_status: str, app_reason: str | None, actual_answer: str | None, indexed_source_sha256: str | None)` includes the candidate case or the base case for a removal. `RunReport(base_commit: str, candidate_commit: str, base_source_sha256: str, candidate_source_sha256: str, base_cases_sha256: str, candidate_cases_sha256: str, candidate_retentions_sha256: str, document_delta: SourceDelta, status: str, cases: tuple[CaseResult, ...])`.

- [ ] **Write tests in `tests/test_gate.py`.** Build a 30-to-14-day document edit and inspect the single `refund` row. Supply fake app/complete callbacks with call logs.

  ```python
  # test_source_review_blocks_the_app_until_an_expected_answer_is_revised
  self.assertEqual(stale_expected.status, "REVIEW_REQUIRED")
  self.assertEqual(stale_expected.cases[0].app_reason, "source_review_required")
  self.assertEqual(stale_expected_app_calls, [])
  # test_matching_index_can_still_serve_a_regression
  self.assertEqual(app_still_old.status, "FAIL")
  self.assertEqual(app_still_old.cases[0].app_status, "MISMATCH")
  self.assertEqual(app_uses_new_rule.status, "PASS")
  # test_correct_answer_from_stale_index_stays_incomplete
  self.assertEqual(wrong_index.status, "INCOMPLETE")
  self.assertEqual(wrong_index.cases[0].app_reason, "index_digest_mismatch")
  self.assertEqual(answer_comparison_calls_for_wrong_index, [])
  # test_unselected_cases_are_visible
  self.assertIsNone(no_change.cases[0].source)
  self.assertEqual(no_change.cases[0].app_reason, "not_selected")
  ```

- [ ] **Run the red tests.** `python3 -m unittest discover -s tests -p test_gate.py` fails on the missing module.
- [ ] **Implement `HttpApp.answer` and `check_answer`.** HTTP POST to the configured answer URL with `{"question":"...","source_sha256":"..."}`. Require `{"answer":"...","indexed_source_sha256":"..."}` with a non-empty answer and a 64-character lowercase hex digest that the adapter got from the index actually queried. Use a 30-second timeout, HTTPS outside loopback, and `CORPUSCI_APP_TOKEN` through the caller. Reject redirects. Use a typed `AppError(code: str)` for invalid responses and HTTP or transport errors. The separate comparison prompt gets only the question, expected answer and actual answer. It uses strict JSON `{"status":"MATCH|MISMATCH|UNCERTAIN"}`.
- [ ] **Implement `run`.** Process cases in stable ID order. Record unselected and removed cases as `SKIPPED` with `not_selected` or `case_removed`. Only judge selected cases against candidate source evidence. For `SUPPORTED` or an explicit retention, query the app with the candidate source digest. A missing/mismatched digest, a failed call, or an uncertain comparison gives an `INCOMPLETE` app status. Skip the app on an unresolved source review (`source_review_required`) or a source failure (`source_check_error`). Preserve all per-case reasons. Resolve the overall state in priority order `INCOMPLETE`, `FAIL`, `REVIEW_REQUIRED`, `PASS`. A run with no selected cases describes its coverage as zero app checks.
- [ ] **Run the green tests.** `python3 -m unittest discover -s tests -p test_gate.py` passes.
- [ ] **Commit.** `git add corpusci/app.py corpusci/gate.py tests/test_gate.py && git commit -m "Gate releases on reviewed expectations and staged answers"`

## Task 5 — Deliver the runnable CLI and reports

**Files:** Create `corpusci/__main__.py`, `corpusci/report.py`, and `tests/test_cli.py`.

**Interfaces.** `main(argv: Sequence[str] | None = None) -> int`. `write_report(report: RunReport | RunError, output_dir: Path, web_repo: str | None = None) -> None` writes `report.json` and `report.md` atomically per file. `RunError(base_commit: str | None, candidate_commit: str | None, error: str)` represents input and config failures and serializes as `INCOMPLETE` with empty cases. `report.json` records `schema_version: 1` and the named result fields. `source-id --repo PATH --commit SHA [--docs-dir docs]` prints the source digest and requires only the Markdown source tree. `check --repo PATH --base SHA --head SHA --out DIR [--docs-dir docs] [--cases-path corpusci/cases.jsonl] [--reviews-path corpusci/reviews.jsonl] [--web-repo OWNER/REPO]` uses `CORPUSCI_JUDGE_URL`, `CORPUSCI_JUDGE_MODEL`, `CORPUSCI_JUDGE_TOKEN`, `CORPUSCI_APP_URL`, `CORPUSCI_APP_TOKEN`. Tokens are optional for local fixtures. Outcome exit codes are `PASS=0`, `FAIL=1`, `REVIEW_REQUIRED=2`, `INCOMPLETE=3`.

- [ ] **Write end-to-end tests in `tests/test_cli.py`.** Use branch-independent Git fixtures and loopback HTTP stubs for the judge and the application. Run `python3 -m corpusci check` as a subprocess against a baseline with a 30-day refund rule, a changed document with the old expectation, and a revised eval commit. Exercise an app answering 30 and then 14 on the same source digest. Make the judge stub choose the verdict by inspecting its inputs.

  ```python
  # test_refund_pr_reaches_review_then_fail_then_pass
  self.assertEqual([unresolved.returncode, incorrect.returncode, ok.returncode], [2, 1, 0])
  self.assertEqual(len(app_calls), 2)
  self.assertEqual(report["candidate_commit"], revised_head)
  self.assertEqual(report["candidate_source_sha256"], requested_source_digest)
  self.assertIn(f"/blob/{revised_head}/docs/refunds.md#L", markdown)
  # test_source_id_and_incomplete_input
  self.assertEqual(source_id.stdout.strip(), requested_source_digest)
  self.assertEqual(broken.returncode, 3)
  self.assertEqual(broken_report["status"], "INCOMPLETE")
  ```

- [ ] **Run the red tests.** `python3 -m unittest discover -s tests -p test_cli.py` fails with the missing entry point.
- [ ] **Implement `source-id` and `check`.** Compute `source-id` using `source_digest(read_docs(...))`. Construct the check clients from trusted process environment, write reports to a fresh output directory, and return the specified codes. For invalid input or config, write an `INCOMPLETE` report with `schema_version`, `error`, `base_commit` and `candidate_commit` arguments where available, and empty cases. Do not publish a successful result from a prior run if report writing fails.
- [ ] **Implement `write_report`.** Use temporary files and replace `report.json` and `report.md` in the requested filesystem. Summarize totals for evaluated, skipped, unresolved and incomplete checks. Render the candidate expectation, effective resolution, source snippets, and app result for affected cases. Use immutable commit links with URL-escaped paths for `--web-repo` and show the literal path and lines locally. Escape untrusted text in Markdown and never include provider request headers or raw errors. Git remains the authority for whether the displayed candidate changes have been approved.
- [ ] **Run the green tests.** `python3 -m unittest discover -s tests` passes, including the full refund scenario.
- [ ] **Commit.** `git add corpusci/__main__.py corpusci/report.py tests/test_cli.py && git commit -m "Expose CorpusCI CLI and revision-bound reports"`

## Task 6 — Publish a trusted GitHub PR status and document the pilot

**Files:** Create `corpusci/github.py`, `examples/github/corpusci.yml`, `examples/github/CODEOWNERS.example`, `tests/test_github.py`, and `README.md`.

**Interfaces.** `GitHubClient(repository: str, token: str, *, status_token: str)` exposes `get_pull(number: int) -> Pull` and `post_status(commit: str, state: str, target_url: str) -> None`. `Pull(number: int, base: str, head: str, same_repo: bool, base_branch: str, is_open: bool)` holds immutable base/head commit IDs. `publish_if_current(client: GitHubClient, checked: Pull, report: Mapping[str, object], run_url: str) -> bool` rereads the PR just before publishing and posts status `corpusci/mvp` to the exact checked head. Publish `success` for `PASS`, `failure` for `FAIL` and `REVIEW_REQUIRED`, and `error` for `INCOMPLETE`. Unknown, missing or mismatched report metadata must never publish success. `main(argv: Sequence[str] | None = None) -> int` in `corpusci/github.py` reads `--repository OWNER/REPO --pr NUMBER --run-url HTTPS_URL`, plus `GITHUB_TOKEN`, `CORPUSCI_GITHUB_STATUS_TOKEN`, `GITHUB_SHA` and `GITHUB_STEP_SUMMARY` from the environment. It returns the check's exit code after publication or `3` if the run cannot publish.

- [ ] **Write tests in `tests/test_github.py`.** Use a fake GitHub client and a previously checked PR. Advance the head or base between the run and publish. Exercise all four outcome mappings on the same base and head.

  ```python
  # test_moving_refs_do_not_receive_success_from_an_old_report
  self.assertFalse(publish_if_current(moved_head, checked, report, run_url))
  self.assertFalse(publish_if_current(moved_base, checked, report, run_url))
  self.assertEqual(moved_head.posts + moved_base.posts, [])
  # test_status_is_bound_to_checked_head_and_result
  self.assertEqual([post.state for post in current.posts], ["success", "failure", "failure", "error"])
  self.assertEqual({post.commit for post in current.posts}, {checked.head})
  ```

- [ ] **Run the red tests.** `python3 -m unittest discover -s tests -p test_github.py` fails on the missing module.
- [ ] **Implement `GitHubClient` and `publish_if_current`.** Use `GET /repos/{owner}/{repo}/pulls/{number}` and `POST /repos/{owner}/{repo}/statuses/{sha}`. Require a current open same-repository PR targeting `main`, matching base/head in both PR reads and in the report. Send the workflow-run URL as `target_url`. A matching incomplete report with otherwise valid metadata can publish `error`. Refuse mismatched or unknown reports. [GitHub commit status reference](https://docs.github.com/en/rest/commits/statuses#create-a-commit-status)
- [ ] **Implement the GitHub entry point.** Validate the PR is open, same-repository, targets `main`, and has `base == GITHUB_SHA`. In a temporary data repo fetch the exact base commit and `refs/pull/<number>/head`, confirm the fetched head SHA and verify that the base is an ancestor. Git fetch uses a process-scoped credential for the configured GitHub remote. Set a pending status on the validated head before fetching or checking it. On preparation failure, post an error status if the head is still current. Read candidate data via Git objects and execute the trusted runner. Append rendered Markdown to `GITHUB_STEP_SUMMARY` before posting the status. Report a rerun is required if the PR changes while it is being checked.
- [ ] **Add the maintainer-triggered workflow template.** Run `workflow_dispatch` with a required `number` input `pr_number` and validate it is a positive integer. Restrict the job and its `corpusci-pilot` environment to protected `main`. Serialize dispatches by PR number. Give the job token `contents: read` and `pull-requests: read`. Mint a separate token for the dedicated status-publisher App using its protected-environment credentials and the pinned `actions/create-github-app-token` action. Limit it to commit status writes on the current repo. On `ubuntu-24.04`, check out trusted runner code at `github.sha` using `actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd` (v6.0.2), with `persist-credentials: false`. Pass event fields through environment variables and invoke `python3 -m corpusci.github` with quoted arguments. Keep candidate files out of the runner checkout. [GitHub workflow events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch) · [Pinned checkout release](https://github.com/actions/checkout/releases/tag/v6.0.2)
- [ ] **Document adoption in `README.md` and the CODEOWNERS example.** Show JSONL case and retention examples, snapshot digest handoff to the staging index builder and how to run the CLI. Install the versioned `corpusci/` code, workflow template and CODEOWNERS on the pilot's default branch. Run it once before making `corpusci/mvp` required from the dedicated GitHub App. Require current branches and code-owner approval with dismissal of stale approvals. Cover both eval and retention files alongside the CI configuration in the example. The machine status can finish before a code-owner approves, and GitHub enforces both. Document the real PR pilot from flag to corrected expectation to stale-app failure and updated-app pass. [GitHub branch protection reference](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
- [ ] **Run the green tests.** `python3 -m unittest discover -s tests && python3 -m unittest discover -s validation/tests` passes. Verify the documented pilot sequence against the offline refund fixture.
- [ ] **Commit.** `git add corpusci/github.py examples/github/corpusci.yml examples/github/CODEOWNERS.example tests/test_github.py README.md && git commit -m "Publish CorpusCI PR status from a trusted workflow"`

## Pilot acceptance

In the configured pilot repository, propose a real Markdown rule change with a known expected answer. Use the existing staging pipeline to publish an index labeled with `source-id` for that candidate. Confirm the first report requests review and links to the changed source. Revise the expectation and obtain code-owner approval. Confirm the old status cannot satisfy the new head and that changing the approved eval diff dismisses the prior approval. Confirm the app serving the old answer on the intended source digest produces `FAIL`. Update the app or index as needed, rerun the check and confirm the approved head can pass. If the staging index is unavailable, use the offline scenario to verify behavior and record live pilot acceptance as pending.

## Coverage by outcome

| Product outcome | Owning tasks |
| --- | --- |
| Compare exact Git revisions and identify impacted tests | 1–2 |
| Revalidate from source and resolve findings in the eval or retention diff | 2–3, 6 |
| Check application behavior against the approved PR expectations and candidate index | 4, 6 |
| Explain incomplete and skipped checks and publish a status on the reviewed head | 4–6 |
| Walk one real docs change through a pilot PR | 6 |
