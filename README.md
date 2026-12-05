# CorpusCI

CorpusCI reviews changes to a Git-backed RAG knowledge base. It checks whether the candidate documents still support existing evaluation answers, then checks the staging app against the reviewed expectations. The report distinguishes an outdated expectation, an application regression, and a check that could not finish.

[Product brief](docs/PRODUCT_BRIEF.md) · [Implementation plan](docs/superpowers/plans/2026-12-05-corpusci-mvp.md) · [Earlier validation](validation/FOLLOWUP_VALIDATION.md)

## Inputs

Use Python 3.12 or newer and Git. The CLI has no third-party Python dependencies. In the repository under test, put the Markdown corpus under `docs/` and the UTF-8 evaluation set in `corpusci/cases.jsonl`, with one record per line and a stable ID for each case.

```json
{"id":"refund","question":"How long is the refund period?","expected_answer":"30 days"}
```

Provide an OpenAI-compatible judge URL ending in the API prefix, such as `https://judge.example/v1`, and the model name. Configure the application's full staging answer URL separately.

| Environment variable | Value |
| --- | --- |
| `CORPUSCI_JUDGE_URL` | Judge API prefix. CorpusCI sends requests to its `/chat/completions` endpoint. |
| `CORPUSCI_JUDGE_MODEL` | Judge model identifier |
| `CORPUSCI_JUDGE_TOKEN` | Judge bearer token when required |
| `CORPUSCI_APP_URL` | Full staging answer URL |
| `CORPUSCI_APP_TOKEN` | Staging app bearer token when required |

The judge receives selected source excerpts and evaluation data. The answer comparison sends the staged app response to the judge. Use services authorized to process that information. The app receives the question and requested source digest. HTTP is available for loopback fixtures. Other service URLs use HTTPS.

## Prepare the staging index and run the check

From the checkout containing the CorpusCI code, supply the local pilot repository path and its full base and head Git commit IDs.

```sh
python3 -m corpusci source-id --repo "$PILOT_REPO" --commit "$HEAD_SHA"
```

Build the candidate index using your existing pipeline and attach the printed digest to the index. The digest represents Markdown paths and file bytes. Changing only an evaluation record preserves the source digest. The adapter must return the digest recorded on the actual index that answered the request, even when it differs from the requested digest.

```text
POST https://staging.example/answer
{"question":"How long is the refund period?","source_sha256":"<candidate digest>"}

200 OK
{"answer":"14 days","indexed_source_sha256":"<digest of the index actually queried>"}
```

```sh
python3 -m corpusci check --repo "$PILOT_REPO" --base "$BASE_SHA" --head "$HEAD_SHA" \
  --out ./new-report-directory --web-repo YOUR-ORG/YOUR-REPO
```

Use a fresh `--out` directory for each run. `report.md` explains each decision and links to the candidate passages when `--web-repo` is supplied. `report.json` records the same results for automation. Use `--docs-dir`, `--cases-path`, and `--reviews-path` to change the local CLI input paths.

| Outcome | Exit code | Meaning |
| --- | --- | --- |
| `PASS` | 0 | All required checks completed successfully for the reported coverage. |
| `FAIL` | 1 | The application failed an answer comparison on the intended index. |
| `REVIEW_REQUIRED` | 2 | A source finding needs a revised expectation or a documented retention decision. |
| `INCOMPLETE` | 3 | A required check could not be completed or verified. |

The report lists skipped cases and explains why they were skipped. CorpusCI searches edited documents directly and compares retrieved evidence across revisions. Large edits can still contain relevant material outside the retrieved evidence.

## Review in GitHub

1. Add the versioned `corpusci/` Python code, [workflow template](examples/github/corpusci.yml) and [CODEOWNERS example](examples/github/CODEOWNERS.example) to the pilot repository. Save the template as `.github/workflows/corpusci.yml` and replace the CODEOWNERS placeholders. Protect `main`, which supplies the trusted runner code.
2. Create a GitHub environment named `corpusci-pilot` and restrict it to `main`. Set the three URL/model variables and the two service bearer token secrets as needed. Create a dedicated GitHub App with read and write access to **Commit statuses** and install it only on the pilot repository. In the protected environment, set `CORPUSCI_GITHUB_APP_CLIENT_ID` and store its private key as the secret `CORPUSCI_GITHUB_APP_PRIVATE_KEY`. The job token reads the PR and repository. The dedicated App's installation token publishes the status. [Registering a GitHub App](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app)
3. Dispatch **CorpusCI pilot** from `main` with the number of an open same-repository PR. Runs for one PR are serialized. A rerun puts the validated head back in pending before checking it. Start with an updated branch and a staged index for that candidate. Open the run summary using the PR's `corpusci/mvp` status link. If the PR changed during the check, dispatch again on the current revision. [Manually running a workflow](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)
4. After the first run registers the status, require `corpusci/mvp` with the dedicated GitHub App selected as its expected source. Require up-to-date branches, pull request approval and code-owner reviews, and dismiss stale approvals after changes. GitHub applies the human review requirement separately from the CorpusCI status. [GitHub branch protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

For a flagged expectation, edit the answer in the PR and rerun. To keep an answer after reviewing the finding, copy the exact review key into `corpusci/reviews.jsonl` and state why. The code owner reviews that diff too.

```json
{"id":"refund","review_key":"<64-character key from the report>","reason":"Existing customers retain the 30-day window under the transition clause."}
```

The retention applies only while the source and eval digests, case and verdict match. A judge or index failure remains incomplete. If the report exceeds GitHub's job summary limit, the workflow publishes an incomplete status with the checked revisions. Run the CLI locally for the full report. [GitHub job summary limits](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands#step-isolation-and-limits)

## Built-in live pilot

This repository's [pilot workflow](.github/workflows/corpusci-pilot.yml) builds a fresh SQLite staging index from the synthetic policy under `pilot/knowledge/`. The staging app binds to loopback within the Actions job. It returns its own candidate index digest. The App publishes `corpusci/pilot` so the synthetic run is distinguishable from an adoption workflow's production check. The `corpusci-pilot` environment provides the hosted judge and status-publisher credentials.

To exercise the workflow, open a same-repository PR updating the 30-day rule to 14 days with the old expected answer. Dispatch **CorpusCI pilot** with the PR number and `candidate` mode. The change should request review. Update the answer in `corpusci/cases.jsonl` to 14 days. Run `stale-cache` to exercise an application regression with the correct index digest, then run `candidate` to verify that the corrected answer passes. Set `publish_status` to false to inspect the workflow summary without writing a commit status. Both staging modes query the actual candidate index. The stale-cache mode deliberately returns the answer from the baseline index afterward.

## Adopting the workflow and running tests

Change a real refund rule from 30 days to 14 while keeping the old expected answer. With the candidate index staged, run CorpusCI and inspect the review flag. Update the eval answer to 14 days and have the code owner approve the revised diff. The previous commit's check cannot satisfy the updated head. Have staging serve the old answer against the candidate index and verify a failure. Once it serves the updated answer, rerun the check and verify the approved head can pass.

The offline test runs that same sequence through real temporary Git repositories and local HTTP services. The pilot unit tests from prior validation run locally too.

```sh
python3 -m unittest discover -s tests
python3 -m unittest discover -s validation/tests
```
