# CorpusCI

**CI for knowledge base changes in retrieval-augmented generation (RAG) apps.**

When your refund policy changes from 30 days to 14 days, a test that still expects “30 days” can fail a correct answer or pass a stale one. CorpusCI checks the expected answer against the proposed Markdown changes first, then checks what your staging app actually says. The report tells you whether to update an expectation, fix the app, or rerun a check that couldn't finish.

[Quickstart](#quickstart) · [Read the report](#read-the-report) · [GitHub setup](#add-corpusci-to-github) · [Try the demo](#try-the-refund-policy-demo)

## How it works

1. **Find affected cases.** CorpusCI compares two Git commits, looks for changes to source evidence or evaluation cases, and selects cases to recheck.
2. **Review expectations against the docs.** An LLM judge checks whether the selected passages support each expected answer. If the answer looks outdated or the evidence is unclear, CorpusCI shows the passages and asks for review. It never rewrites your expectations.
3. **Check staging.** For supported or explicitly retained expectations, CorpusCI asks your app the same questions, verifies the index fingerprint the app reports, and has the judge compare the answers for meaning rather than exact wording.

CorpusCI works alongside your existing indexing and deployment pipeline. It doesn't build production indexes or test every question against every passage.

## Quickstart

You'll need **Python 3.12+**, **Git**, an **OpenAI-compatible judge endpoint**, and a **staging answer endpoint**. Clone CorpusCI and run the commands below from its checkout. No `pip install` is needed.

### 1. Commit your docs and evaluation cases

In the repository you want to check, put UTF-8 Markdown under `docs/` and add `corpusci/cases.jsonl` with one JSON object per line. Keep each `id` unique and stable across revisions.

```json
{"id":"refund","question":"How long is the refund period?","expected_answer":"30 days"}
```

CorpusCI reads committed files, not working-tree edits. The example below assumes your candidate branch is checked out and your local `main` is up to date.

### 2. Stage the candidate index

```sh
REPO=/path/to/your/knowledge-base
BASE_SHA=$(git -C "$REPO" rev-parse main)
HEAD_SHA=$(git -C "$REPO" rev-parse HEAD)

python3 -m corpusci source-id --repo "$REPO" --commit "$HEAD_SHA"
```

Use your existing pipeline to index the Markdown from `HEAD_SHA` and store the printed digest as metadata on that index. The digest covers Markdown paths and contents; editing only the evaluation cases doesn't change it.

Your staging endpoint accepts a JSON `POST` and returns an answer with the digest of the index it actually queried. **Don't echo the requested digest**: if staging uses the wrong index, CorpusCI needs to see that mismatch.

```http
POST /answer
Content-Type: application/json

{"question":"How long is the refund period?","source_sha256":"<requested digest>"}

HTTP/1.1 200 OK
Content-Type: application/json

{"answer":"14 days","indexed_source_sha256":"<digest stored on the index used>"}
```

### 3. Run the check

```sh
export CORPUSCI_JUDGE_URL=https://judge.example/v1
export CORPUSCI_JUDGE_MODEL=your-judge-model
export CORPUSCI_APP_URL=https://staging.example/answer

python3 -m corpusci check --repo "$REPO" --base "$BASE_SHA" --head "$HEAD_SHA" \
  --out ./corpusci-report
```

Set `CORPUSCI_JUDGE_TOKEN` and `CORPUSCI_APP_TOKEN` if the respective service requires bearer authentication. The judge URL is the API prefix; CorpusCI appends `/chat/completions`. The app URL is the full answer endpoint. Use HTTPS except for local loopback services.

The judge receives selected excerpts, evaluation data, and the staging answers it compares. The app receives the question and requested source digest. Use services authorized to process that data.

Use a new `--out` directory for each run. Add `--web-repo OWNER/REPO` to link evidence to exact GitHub lines. For a different layout, use `--docs-dir` on both commands and `--cases-path` or `--reviews-path` on `check`.

## Read the report

Open `report.md` for the verdict, source passages, and case-by-case results. Use `report.json` for automation. Both reports identify the checked revisions and show which cases ran or were skipped and why.

| Result | Exit code | What to do |
| --- | ---: | --- |
| `PASS` | 0 | Required checks passed for the cases covered. Review the coverage before relying on the result. |
| `FAIL` | 1 | Staging answered incorrectly on the intended index. Inspect the app answer and fix the regression. |
| `REVIEW_REQUIRED` | 2 | An expectation looks outdated or the evidence is unclear. Review the passages and update or retain the expectation. |
| `INCOMPLETE` | 3 | A required check couldn't finish or be verified. Check the reported error, such as a judge failure or an index digest mismatch. |

To resolve a flagged expectation, update `corpusci/cases.jsonl` and run the check on the new commit. If the answer should stay, add a justification to `corpusci/reviews.jsonl` using the exact review key from the report:

```json
{"id":"refund","review_key":"<key from the report>","reason":"Existing customers retain the 30-day window under the transition clause."}
```

A retention applies only to the same source and evaluation digests, case, and source verdict. It doesn't bypass the staging check. CorpusCI uses retrieval to select cases and passages, so a pass isn't a guarantee that all impacts were found.

## Add CorpusCI to GitHub

The [GitHub Actions template](examples/github/corpusci.yml) runs the same check on demand for an open, up-to-date PR from the same repository into `main`.

1. **Install the workflow.** Copy the `corpusci/` Python package into the target repository, keep the default input paths, and save the template as `.github/workflows/corpusci.yml`. Set up [CODEOWNERS](examples/github/CODEOWNERS.example) and protect `main`, which supplies the trusted runner code.
2. **Configure a protected environment.** Create `corpusci-pilot` and restrict it to `main`. Set the judge URL, model, and app URL as environment variables, and add the bearer tokens as secrets if needed. Register a [dedicated GitHub App](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app) with read/write **Commit statuses** permission, install it only on this repository, and configure `CORPUSCI_GITHUB_APP_CLIENT_ID` as a variable and `CORPUSCI_GITHUB_APP_PRIVATE_KEY` as a secret.
3. **Run it on a PR.** Stage the PR's index, then go to **Actions → CorpusCI pilot → Run workflow**, select `main`, and enter the PR number. Open the run summary from the PR's `corpusci/mvp` status. If the PR changes during a run, rerun on the current head. If the summary is too large for GitHub, run the CLI for the full report.
4. **Require the check.** After the first run, require `corpusci/mvp` in branch protection and select the dedicated App as its expected source. Require up-to-date branches and code-owner approval, and dismiss stale approvals. The status applies to the checked PR head; it does not replace human review of evaluation changes or retention decisions.

## Try the refund policy demo

Run the offline walkthrough from the CorpusCI checkout. It uses temporary Git repositories and local HTTP fixtures to exercise review, regression, and pass results. No credentials or external services needed.

```sh
python3 -m unittest discover -s tests -p test_cli.py -k refund_pr
```

For a hosted demo, this repository's [pilot workflow](.github/workflows/corpusci-pilot.yml) builds a SQLite staging index from the [sample policy](pilot/knowledge/). With the hosted judge configured, open a same-repository PR changing the refund period from 30 to 14 days and run **CorpusCI pilot** from `main` in `candidate` mode. After updating the expected answer to 14 days, try `stale-cache` to see a regression on the correct index, then `candidate` to see it pass. Set `publish_status` to `false` to use the run summary without publishing the separate `corpusci/pilot` status.

[Product brief](docs/PRODUCT_BRIEF.md) · [Validation notes](validation/FOLLOWUP_VALIDATION.md)
