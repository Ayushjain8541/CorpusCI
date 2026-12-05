# CorpusCI Live Pilot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Exercise the merged MVP through real GitHub Actions runs with SoCLaaS, a staging index and a dedicated GitHub App.

**Architecture:** The trusted runner fetches an immutable same-repository PR and builds a small SQLite index in that job. It starts a loopback HTTP app that returns the digest of the index used. The existing GitHub integration publishes to the pilot-only `corpusci/pilot` status context.

**Tech Stack:** Python 3.12 standard library, SQLite FTS5, GitHub Actions and SoCLaaS.

**Spec:** [Product brief](../../PRODUCT_BRIEF.md) and [MVP plan](2026-12-05-corpusci-mvp.md).

## Global Constraints

Only the synthetic refund policy goes to the hosted judge during this pilot. Store tokens as secrets in an environment restricted to `main`. Install a private GitHub App only on CorpusCI with access to write commit statuses.

## Review Focus

- A changed eval file leaves the index digest unchanged.
- The staging API returns its index digest even when the caller requests a different one.
- The deliberate old-answer mode queries the current index before serving a cached baseline answer.
- The pilot-only status never doubles as a mandatory production check.
- A subsequent PR update gets its own status and evidence links.

## Tasks

### 1. Stage the pilot application and connect the runner

- [ ] Test that the same question returns the candidate or deliberately cached answer while both report the candidate digest.
- [ ] Run the test before adding `pilot/staging.py`.
- [ ] Add the staging app, `pilot/run.py`, and explicit, optional configuration in the existing CLI/runner. Activate the workflow and add a baseline refund policy and expected answer.
- [ ] Run the suites on Python 3.12 and lint the workflow. Commit the verified changes.

### 2. Configure GitHub and SoCLaaS

- [ ] Confirm the pretested SoCLaaS model answers a minimal request. Store its key in the main-only environment.
- [ ] Register and install the dedicated GitHub App, store the key in the environment, and verify repository scope.
- [ ] Merge the pilot setup and confirm the workflow is discoverable on protected `main`.

### 3. Run the live pilot

- [ ] Open a PR changing the refund window from 30 to 14 days with the old expectation. Verify `REVIEW_REQUIRED` on the first head.
- [ ] Update the same PR's expectation to 14 days. Verify `FAIL` with the explicit stale-cache mode and `PASS` in candidate mode.
- [ ] Confirm both GitHub Actions summaries and the dedicated App's statuses. Keep the synthetic policy PR open as a demonstration.
