<p align="center">
  <img src="docs/corpusci-mark.svg" width="88" height="88" alt="">
</p>

<h1 align="center">CorpusCI</h1>

<p align="center"><strong>Catch stale RAG answers before they ship.</strong></p>

<p align="center">
  Review the answers your retrieval-augmented generation (RAG) app <em>should</em> give after a Markdown change,
  then check what it <em>actually</em> says in staging.
</p>

<p align="center">
  <strong>
    <a href="#try-the-demo">Try the demo</a> ·
    <a href="#quickstart">Run locally</a> ·
    <a href="#read-the-report">Read the report</a> ·
    <a href="#set-up-github">Set up GitHub</a>
  </strong>
</p>

<p align="center">
  <a href="#quickstart"><img alt="Python 3.12+" src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&amp;logo=python&amp;logoColor=white"></a>
  <a href="#set-up-github"><img alt="GitHub Actions integration" src="https://img.shields.io/badge/GitHub-Actions-2088FF?style=flat-square&amp;logo=githubactions&amp;logoColor=white"></a>
  <a href="#try-the-demo"><img alt="Pilot available" src="https://img.shields.io/badge/Status-Pilot-147D64?style=flat-square"></a>
</p>

---

## Try the demo

Your refund policy changes from **30 days** to **14 days**. CorpusCI flags the old expected answer for review. Once you update it, CorpusCI can tell whether staging picked up the new rule or still serves the old answer.

Run the walkthrough from a CorpusCI checkout with Python 3.12+ and Git. It uses local fixtures, so no credentials or external services are needed.

```sh
python3 -m unittest discover -s tests -p test_cli.py -k refund_pr
```

<details>
<summary>Run the hosted GitHub Actions pilot</summary>

The [pilot workflow](.github/workflows/corpusci-pilot.yml) builds a SQLite staging index from the [sample policy](pilot/knowledge/). With the hosted judge configured:

1. Open a same-repository PR changing the refund period from 30 to 14 days. Leave the expected answer at 30 days and run **CorpusCI pilot** from `main` in `candidate` mode to see a review flag.
2. Update the expected answer to 14 days. Run `stale-cache` to see a regression on the correct index, then `candidate` to see it pass.

Set `publish_status` to `false` to get the run summary without publishing the separate `corpusci/pilot` commit status.

</details>

## How it works

1. **Find affected cases.** Compare two Git commits and select evaluation cases based on changes to the Markdown or the cases themselves.
2. **Check the expectation.** An LLM judge reviews the expected answer against passages from the proposed docs. CorpusCI surfaces the evidence for review; it never rewrites an expectation.
3. **Check the app.** For supported or explicitly retained expectations, CorpusCI checks that staging used the intended index and compares the actual and expected answers for meaning.

CorpusCI works with your existing indexing and deployment pipeline. It doesn't build production indexes or replace human PR review.

## Quickstart

**Requirements:** Python 3.12+, Git, an OpenAI-compatible judge endpoint, and a staging answer endpoint. No `pip install` is needed.

```sh
git clone https://github.com/Ayushjain8541/CorpusCI.git
cd CorpusCI
```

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

> [!IMPORTANT]
> Staging must return the digest stored on the index that actually answered the question. Don't echo the requested digest: it would hide a stale index.

<details>
<summary>Staging endpoint request and response</summary>

CorpusCI sends a JSON `POST` to your configured answer URL. The endpoint returns the answer and the actual index digest:

```http
POST /answer
Content-Type: application/json

{"question":"How long is the refund period?","source_sha256":"<requested digest>"}

HTTP/1.1 200 OK
Content-Type: application/json

{"answer":"14 days","indexed_source_sha256":"<digest stored on the index used>"}
```

</details>

### 3. Run the check

```sh
export CORPUSCI_JUDGE_URL=https://judge.example/v1
export CORPUSCI_JUDGE_MODEL=your-judge-model
export CORPUSCI_APP_URL=https://staging.example/answer

python3 -m corpusci check --repo "$REPO" --base "$BASE_SHA" --head "$HEAD_SHA" \
  --out ./corpusci-report
```

Set `CORPUSCI_JUDGE_TOKEN` or `CORPUSCI_APP_TOKEN` if the corresponding service requires a bearer token. Use HTTPS except on loopback.

<details>
<summary>URL format and CLI options</summary>

The judge URL is the API prefix; CorpusCI appends `/chat/completions`. The app URL is the full answer endpoint.

Add `--web-repo OWNER/REPO` to link evidence to exact lines on GitHub. For a different layout, set `--docs-dir` on both commands, and `--cases-path` or `--reviews-path` on `check`.

</details>

Use a fresh `--out` directory for each run.

## Read the report

Open `report.md` for the verdict, source passages, and which cases ran or were skipped. Use `report.json` to consume the same results in automation.

| Result | Exit code | What to do |
| --- | ---: | --- |
| `PASS` | 0 | Required checks passed for the cases covered. Check the report for skips. |
| `FAIL` | 1 | Staging answered incorrectly on the intended index. Investigate the app's answer. |
| `REVIEW_REQUIRED` | 2 | An expectation looks outdated or the evidence is unclear. Review the source passages. |
| `INCOMPLETE` | 3 | A required check couldn't finish or be verified. Check the reported error, such as a judge failure or index mismatch. |

To resolve a review, update `corpusci/cases.jsonl` and rerun on the new commit. If the answer should stay, record why using the exact review key from the report.

<details>
<summary>Record a retention decision</summary>

Add one JSON line to `corpusci/reviews.jsonl`:

```json
{"id":"refund","review_key":"<key from the report>","reason":"Existing customers retain the 30-day window under the transition clause."}
```

The decision applies only to the same source snapshot, evaluation set, case, and verdict. It does not bypass the staging check.

</details>

## Set up GitHub

Use the [GitHub Actions template](examples/github/corpusci.yml) to check open, up-to-date PRs from the same repository into `main`.

1. **Install the workflow.** Copy the `corpusci/` package into the target repository and save the template as `.github/workflows/corpusci.yml`. Keep the default input paths, configure [CODEOWNERS](examples/github/CODEOWNERS.example), and protect `main`, which supplies the trusted runner code.
2. **Configure the environment.** Create `corpusci-pilot` and restrict it to `main`. Set `CORPUSCI_JUDGE_URL`, `CORPUSCI_JUDGE_MODEL`, and `CORPUSCI_APP_URL` as variables, and the bearer tokens as secrets when needed.
3. **Run it on a PR.** After configuring the status publisher below, stage the PR's index. In **Actions → CorpusCI pilot → Run workflow**, select `main` and enter the PR number. Follow the PR's `corpusci/mvp` status to the run summary. If the PR changes, run again on the new head. If the summary hits GitHub's size limit, use the CLI for the full report.
4. **Require the check.** After the first run, require `corpusci/mvp` in branch protection with the dedicated App as its expected source. Require up-to-date branches and code-owner review, and dismiss stale approvals.

<details>
<summary>Configure the GitHub status publisher</summary>

Register a [dedicated GitHub App](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app) with read/write **Commit statuses** permission and install it only on the target repository. In `corpusci-pilot`, set `CORPUSCI_GITHUB_APP_CLIENT_ID` as a variable and `CORPUSCI_GITHUB_APP_PRIVATE_KEY` as a secret.

The workflow uses its own read-only token for the PR and the dedicated App token to publish the status on the checked commit.

</details>

## Data and limits

- **Coverage:** CorpusCI selects cases and passages using retrieval. A pass covers the checks that ran; it doesn't guarantee that all affected cases were found.
- **Data sent to services:** The judge sees selected source excerpts, evaluation data, and the staging answers it compares. Staging receives the question and requested source digest. Use endpoints authorized to process that data.

---

[Product brief](docs/PRODUCT_BRIEF.md) · [Validation notes](validation/FOLLOWUP_VALIDATION.md)
