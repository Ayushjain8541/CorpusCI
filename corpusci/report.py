"""Render human and machine reports for checked knowledge revisions."""
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
import textwrap
from urllib.parse import quote

from corpusci.gate import CaseResult, RunReport


EXIT_CODES = {"PASS": 0, "FAIL": 1, "REVIEW_REQUIRED": 2, "INCOMPLETE": 3}
_REPOSITORY = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+")


@dataclass(frozen=True)
class GitRevisions:
    base_commit: str
    candidate_commit: str


@dataclass(frozen=True)
class CaptureIdentity:
    corpus: str
    adapter: str
    source_sha256: str


@dataclass(frozen=True)
class CaptureRevisions:
    base: CaptureIdentity | None
    candidate: CaptureIdentity | None

    @property
    def corpus(self) -> str | None:
        if self.base and self.candidate and self.base.corpus == self.candidate.corpus:
            return self.base.corpus
        return None


@dataclass(frozen=True)
class RunError:
    error: str


def valid_web_repo(repo: str) -> bool:
    return _REPOSITORY.fullmatch(repo) is not None and repo.split("/")[1] not in {".", ".."}


def _block(value: str) -> str:
    # Indent every physical line, including blank lines. Candidate text never becomes Markdown.
    # Evidence line ranges count LF; show lone CR without introducing a displayed line.
    if "\r" in value:
        value = value.replace("\r\n", "\n").replace("\r", r"\r")
    return "\n" + textwrap.indent(value, "    ", lambda _: True) + "\n"


def _case_lines(row: CaseResult, evidence_root: str | None) -> list[str]:
    lines = [f"### {row.case.id}", f"- Impact: {', '.join(row.impact.reasons) or 'not selected'}"]
    if row.source is None:
        lines.append("- Source check: skipped")
    else:
        description = row.source.verdict
        if row.source.error:
            description += f" ({row.source.error})"
        if row.source.retained:
            description += " (retained in the candidate eval review file)"
        elif row.source.review_key:
            lines.append(f"- Review key: {row.source.review_key}")
        lines.append(f"- Source check: {description}")
    app = row.app_status if not row.app_reason else f"{row.app_status} ({row.app_reason})"
    lines.append(f"- Application check: {app}")
    if row.indexed_source_sha256:
        lines.append(f"- Reported index digest: {row.indexed_source_sha256}")
    if row.impact.reasons:
        lines.extend(["", "Question and expected answer",
                      _block(f"{row.case.question}\n{row.case.expected_answer}")])
    if row.retention_reason:
        lines.extend(["Retention justification", _block(row.retention_reason)])
    if row.actual_answer is not None:
        lines.extend(["Application answer", _block(row.actual_answer)])
    for index, evidence in enumerate(row.impact.candidate_evidence, start=1):
        label = f"Evidence {index}, lines {evidence.start_line}–{evidence.end_line}"
        if row.source and index in row.source.citations:
            label += " (cited)"
        if evidence_root:
            url = f"{evidence_root}/{quote(evidence.path, safe='/')}#L{evidence.start_line}-L{evidence.end_line}"
            label = f"[{label}]({url})"
        lines.extend([label, _block(f"{evidence.path}:{evidence.start_line}-{evidence.end_line}\n{evidence.text}")])
    return lines


def _markdown(
    report: RunReport | RunError, revisions: GitRevisions | CaptureRevisions, evidence_root: str | None,
) -> str:
    if isinstance(revisions, GitRevisions):
        revision_lines = [f"Base commit: {revisions.base_commit}", f"Candidate commit: {revisions.candidate_commit}"]
        error_revisions = f"Base: {revisions.base_commit}\nCandidate: {revisions.candidate_commit}"
    else:
        base, candidate = revisions.base, revisions.candidate
        revision_lines = [f"Corpus: {revisions.corpus or 'unverified'}",
                          f"Base adapter: {base.adapter if base else 'unverified'}",
                          f"Candidate adapter: {candidate.adapter if candidate else 'unverified'}"]
        error_revisions = "\n".join([
            *revision_lines,
            f"Base source digest: {base.source_sha256 if base else 'unverified'}",
            f"Candidate source digest: {candidate.source_sha256 if candidate else 'unverified'}",
        ])
    if isinstance(report, RunError):
        return "\n".join([
            "# CorpusCI — INCOMPLETE", "", "Input or configuration error",
            _block(report.error), "Revisions",
            _block(error_revisions),
        ])

    cases = report.cases
    lines = [
        f"# CorpusCI — {report.status}", "",
        *(f"- {line}" for line in revision_lines),
        f"- Base source digest: {report.base_source_sha256}",
        f"- Candidate source digest: {report.candidate_source_sha256}",
        f"- Base eval digest: {report.base_cases_sha256}",
        f"- Candidate eval digest: {report.candidate_cases_sha256}",
        f"- Candidate retention digest: {report.candidate_retentions_sha256}", "",
        "## Coverage", "",
        f"- Cases reported: {len(cases)}",
        f"- Source checks complete: {sum(row.source is not None and row.source.verdict != 'ERROR' for row in cases)}",
        f"- Source checks skipped: {sum(row.source is None for row in cases)}",
        f"- Source checks incomplete: {sum(row.app_reason == 'source_check_error' for row in cases)}",
        f"- App checks complete: {sum(row.app_status in ('MATCH', 'MISMATCH') for row in cases)}",
        f"- App checks skipped: {sum(row.app_status == 'SKIPPED' for row in cases)}",
        f"- App checks incomplete: {sum(row.app_status == 'INCOMPLETE' for row in cases)}",
        f"- Regressions: {sum(row.app_status == 'MISMATCH' for row in cases)}",
        f"- Unresolved expectation reviews: {sum(row.app_reason == 'source_review_required' for row in cases)}",
        "",
        "Larger document changes may contain relevant evidence beyond the retrieved passages.",
        "",
        "## Document changes", "",
    ]
    for name, paths in asdict(report.document_delta).items():
        lines.append(f"{name.title()} ({len(paths)})")
        if paths:
            lines.append(_block("\n".join(paths)))
        else:
            lines.append("")
    lines.extend(["## Cases", ""])
    for row in cases:
        lines.extend(_case_lines(row, evidence_root))
        lines.append("")
    return "\n".join(lines)


def _atomic_text(path: Path, content: str) -> None:
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as writer:
            temporary = Path(writer.name)
            writer.write(content)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def write_report(
    report: RunReport | RunError, output_dir: Path, revisions: GitRevisions | CaptureRevisions,
    web_repo: str | None = None,
) -> None:
    evidence_root = None
    if web_repo is not None:
        if not isinstance(revisions, GitRevisions) or not valid_web_repo(web_repo):
            raise ValueError("GitHub evidence links require Git revisions and OWNER/REPO.")
        evidence_root = f"https://github.com/{web_repo}/blob/{revisions.candidate_commit}"
    output_dir.mkdir(parents=True, exist_ok=True)
    if isinstance(revisions, GitRevisions):
        metadata = {"schema_version": 1, **asdict(revisions)}
    else:
        base, candidate = revisions.base, revisions.candidate
        metadata = {
            "schema_version": 2,
            "corpus": revisions.corpus,
            "base_adapter": base.adapter if base else None,
            "candidate_adapter": candidate.adapter if candidate else None,
            "base_source_sha256": base.source_sha256 if base else None,
            "candidate_source_sha256": candidate.source_sha256 if candidate else None,
        }
    data = {**metadata, **asdict(report)}
    if isinstance(report, RunError):
        data.update(status="INCOMPLETE", cases=[])
    _atomic_text(output_dir / "report.md", _markdown(report, revisions, evidence_root))
    _atomic_text(output_dir / "report.json", json.dumps(data, ensure_ascii=False, indent=2) + "\n")
