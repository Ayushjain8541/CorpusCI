# CorpusCI — CI for knowledge base changes

## Problem

Retrieval-augmented generation (RAG) applications can change their behaviour even when application code, prompts and models stay fixed. Adding, editing or deleting knowledge base documents can change what an application should say and invalidate the expected answers in its evaluation suite.

Consider a customer support chatbot whose refund policy changes from 30 days to 14 days. The chatbot can correctly answer 14 days and fail a test that still expects 30. It can also retrieve obsolete information, answer 30 days and pass that outdated test.

## Product idea

**CorpusCI is an open-source developer tool for reviewing which evaluation expectations a documentation pull request may invalidate.** It flags stale or uncertain expectations, presents evidence from the candidate documents, and checks whether the application serves the approved answers before release.

The first users are teams that already keep Markdown documentation and a question-and-answer evaluation suite in Git, and that can expose a staging instance of their RAG application. Documentation assistants, internal knowledge assistants and customer support chatbots are natural starting points. CorpusCI fits around their existing index, application and evaluation data.

## MVP workflow

1. **Compare Git revisions.** The pull request supplies a base and a candidate commit. CorpusCI inventories added, edited and deleted Markdown files and matches existing evaluation cases by stable ID. The report also lists cases added, edited or removed from the eval file.
2. **Check expectations against source documents.** CorpusCI retrieves from Git snapshots and searches the added and changed documents directly. A changed evidence set, relevant document edit or changed evaluation case can trigger revalidation. The expectation check uses the candidate source documents independently of the application's answer and candidate index. Evidence links point to the reviewed revision and show the passages that informed the verdict.
3. **Resolve flags in the pull request.** Maintainers update the expected answer in the eval file or record a justification for keeping a flagged answer. A retention record binds the justification to the exact source and evaluation inputs and the flagged verdict. CorpusCI rechecks the resulting revision. The repository's required human review covers changes to the eval and retention files, with approval reset after substantive updates. CorpusCI never rewrites expectations automatically.
4. **Check the staging application against the reviewed expectations.** One HTTP adapter asks the application the affected questions and checks the answers against the candidate expected answers. The adapter must report the source digest of the index actually used for the answer. A missing or different digest makes the application check incomplete. This verifies the provenance the adapter reports. Inspecting individual indexed chunks for stale, missing or orphaned entries belongs to later integrations.
5. **Report a decision on the exact candidate commit.** The report identifies the base and candidate commits, document and eval digests, affected cases, evidence, resolutions and app results. Per-case entries show which checks ran, which were skipped and why, and which could not finish. A required check with a missing result blocks release, as does an unresolved expectation or an evaluated regression. A passing report describes the checks that ran and their coverage.

In the refund example, the PR report first flags the 30-day expectation using the candidate policy. A maintainer changes the eval answer to 14 days and the PR goes through human review. CorpusCI checks the revised expectation and queries the staging application against the matching source snapshot. An app answer of 30 days fails the gate even though a reviewer has accepted the new expectation.

## MVP decisions

| Area | First release |
| --- | --- |
| Source and cases | Read UTF-8 Markdown and one JSON Lines evaluation file from Git commits. Each case contains a stable ID, a question and an expected answer. |
| Application | One staging HTTP answer adapter with reported index provenance. The user's existing pipeline builds the candidate index. |
| Review | GitHub pull request review covers the eval-file diff and any explicit retention justifications. The CorpusCI status binds the machine check to the candidate commit. |
| Gate | `PASS`, `FAIL`, `REVIEW_REQUIRED`, or `INCOMPLETE`. `PASS` is the only successful CI status. Repository branch protection separately requires human approval and an up-to-date branch. |
| Runtime | Python 3.12+, Git, and Python standard library only. Judge and staging endpoints come from trusted configuration. |

The CLI and the GitHub workflow are two entry points into one workflow. The CLI lets a maintainer reproduce the report locally without writing to GitHub. A maintainer-triggered GitHub run publishes a status to the exact PR head and links to the report. The default pilot targets one GitHub repository and same-repository PRs. Application setup, index building and release stay with the team's pipeline.

## Differentiation and scope

CorpusCI treats a knowledge base edit as a possible change to the specification for a RAG answer. Its contribution is the review workflow linking those source changes to expected answers, human approval and an application check. General-purpose evaluation, ingestion, observability, dashboard and deployment platforms are outside the MVP. Candidate retrieval can omit relevant information, so the gate reports which cases it evaluated and the evidence it saw. A broad contradiction check and exhaustive impact detection are outside the MVP.

### Follow-on option — suspect link tracking

Teams looking for passage-level traceability may later be able to approve links from tests to evidence. A changed or missing approved passage would raise a suspect flag for review. Intact links and unlinked tests would still use the default retrieval workflow, including direct search of added and changed content. A validated prior verdict could be reused when the relevant inputs remain unchanged.

In the provisional 37-case holdout, each hybrid routed the same 14 outdated expectations to review as full and retrieval-triggered revalidation. Each hybrid used 16 candidate judge calls per repeat, compared with 37 for full revalidation, and flagged two to four additional valid cases versus full. Human review time was unmeasured. A future decision about offering links should include both setup and review effort. [Validation report](https://github.com/Ayushjain8541/CorpusCI/blob/e98ded8/validation/FOLLOWUP_VALIDATION.md)

## MVP success

One team takes a real documentation PR from a flagged stale expectation through human approval to a CI result that checks whether its staging application serves the updated answer. The report provides enough evidence for a reviewer to resolve the flag and enough detail to reproduce the decision for the same revisions. Replaying the workflow with an app answer that still follows the old policy produces a blocking result. Product adoption and review effort can be assessed during that pilot.
