"""Coordinate the source check, app check, and release verdict."""
from dataclasses import dataclass
from typing import Callable, Sequence

from corpusci.app import AppError, AppResponse, check_answer
from corpusci.impact import Impact, SourceDelta, find_impacts
from corpusci.review import SourceDecision, judge_source
from corpusci.snapshot import Case, Snapshot


@dataclass(frozen=True)
class CaseResult:
    case: Case
    impact: Impact
    source: SourceDecision | None
    retention_reason: str | None
    app_status: str
    app_reason: str | None
    actual_answer: str | None = None
    indexed_source_sha256: str | None = None


@dataclass(frozen=True)
class RunReport:
    base_commit: str
    candidate_commit: str
    base_source_sha256: str
    candidate_source_sha256: str
    base_cases_sha256: str
    candidate_cases_sha256: str
    candidate_retentions_sha256: str
    document_delta: SourceDelta
    status: str
    cases: tuple[CaseResult, ...]


def _check_case(
    base: Snapshot,
    candidate: Snapshot,
    impact: Impact,
    complete: Callable[[Sequence[dict[str, str]]], str],
    ask: Callable[[str, str], AppResponse],
) -> CaseResult:
    case = candidate.cases.get(impact.case_id)
    if case is None:
        return CaseResult(base.cases[impact.case_id], impact, None, None, "SKIPPED", "case_removed")
    if not impact.reasons:
        return CaseResult(case, impact, None, None, "SKIPPED", "not_selected")

    source = judge_source(complete, candidate, case, impact)
    if source.verdict == "ERROR":
        return CaseResult(case, impact, source, None, "SKIPPED", "source_check_error")
    if source.verdict != "SUPPORTED" and not source.retained:
        return CaseResult(case, impact, source, None, "SKIPPED", "source_review_required")

    reason = candidate.retentions[case.id].reason if source.retained else None
    try:
        response = ask(case.question, candidate.source_sha256)
    except AppError as error:
        return CaseResult(case, impact, source, reason, "INCOMPLETE", error.code)
    if response.indexed_source_sha256 != candidate.source_sha256:
        return CaseResult(case, impact, source, reason, "INCOMPLETE", "index_digest_mismatch",
                          response.answer, response.indexed_source_sha256)

    status = check_answer(complete, case, response)
    app_reason = {"UNCERTAIN": "answer_uncertain", "ERROR": "answer_judge_error"}.get(status)
    return CaseResult(case, impact, source, reason, "INCOMPLETE" if app_reason else status,
                      app_reason, response.answer, response.indexed_source_sha256)


def _gate_status(results: tuple[CaseResult, ...]) -> str:
    if any(row.app_status == "INCOMPLETE" or row.app_reason == "source_check_error" for row in results):
        return "INCOMPLETE"
    if any(row.app_status == "MISMATCH" for row in results):
        return "FAIL"
    if any(row.app_reason == "source_review_required" for row in results):
        return "REVIEW_REQUIRED"
    return "PASS"


def run(
    base: Snapshot,
    candidate: Snapshot,
    complete: Callable[[Sequence[dict[str, str]]], str],
    ask: Callable[[str, str], AppResponse],
) -> RunReport:
    scan = find_impacts(base, candidate)
    results = tuple(_check_case(base, candidate, impact, complete, ask) for impact in scan.cases.values())
    return RunReport(
        base.commit, candidate.commit, base.source_sha256, candidate.source_sha256,
        base.cases_sha256, candidate.cases_sha256, candidate.retentions_sha256, scan.delta,
        _gate_status(results), results,
    )
