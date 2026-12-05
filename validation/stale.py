"""Deterministic retrieval, passage tracking and review policies for the stale-expectation pilot."""
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
import re

HEADINGS = re.compile(r"^(#{1,6})[ \t]+(.+)$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
VERDICTS = {"SUPPORTED", "POTENTIALLY_OUTDATED", "UNCERTAIN"}


@dataclass(frozen=True)
class Anchor:
    path: str
    quote: str
    heading: tuple


def normalize(text):
    return " ".join(text.split())


def fingerprint(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def headings(text):
    positions, scopes, ancestry = [0], [()], {}
    offset, fence = 0, ""
    for line in text.splitlines(keepends=True):
        marker = FENCE.match(line)
        if marker:
            token = marker[1]
            if not fence:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = ""
        elif not fence and (match := HEADINGS.match(line.rstrip())):
            level = len(match[1])
            ancestry = {depth: title for depth, title in ancestry.items() if depth < level}
            ancestry[level] = normalize(re.sub(r"\s*\{#[^}]+\}\s*$|\s+#+\s*$", "", match[2]))
            positions.append(offset)
            scopes.append(tuple(ancestry.values()))
        offset += len(line)
    return positions, scopes


def section(scopes, offset):
    positions, titles = scopes
    return titles[bisect_right(positions, offset) - 1]


def track_anchor(anchor, old, candidate):
    if anchor.path not in candidate:
        return "file_missing"
    current = candidate[anchor.path]
    if old.get(anchor.path) == current:
        return "intact"
    pattern = r"\s+".join(re.escape(word) for word in anchor.quote.split())
    matches = list(re.finditer(pattern, current)) if pattern else []
    if not matches:
        return "quote_changed_or_missing"
    if len(matches) != 1:
        return "ambiguous"
    return "intact" if section(headings(current), matches[0].start()) == anchor.heading else "heading_changed"


def evidence_change(before, after):
    if before == after:
        return "unchanged"
    return "order" if Counter(before) == Counter(after) else "content"


def fused_retrieve(index, question, answer, branch_depth, top_k):
    scores = defaultdict(float)
    branches = {
        "question": index.retrieve(question, branch_depth),
        "question_and_expectation": index.retrieve(question + "\n" + answer, branch_depth),
    }
    for chunks in branches.values():
        for rank, chunk in enumerate(chunks, 1):
            scores[chunk] += 1 / (60 + rank)
    ranked = sorted(scores, key=lambda chunk: (-scores[chunk], chunk.path, chunk.span.start))
    return ranked[:top_k], branches


def evidence_items(docs, scopes, chunks):
    return [{"path": c.path, "headings": list(section(scopes[c.path], c.span.start)),
             "text": normalize(docs[c.path][c.span.start:c.span.end])} for c in chunks]


def cache_key(config, messages):
    return fingerprint({"judge": config, "messages": messages})


def judge_messages(prompt, question, answer, items):
    evidence = [{"id": i, **item} for i, item in enumerate(items, 1)]
    return [{"role": "system", "content": prompt}, {"role": "user", "content": json.dumps(
        {"question": question, "expected_answer": answer, "evidence": evidence}, ensure_ascii=False)}]


def parse_verdict(raw, available):
    cleaned = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw.strip(), flags=re.I)
    try:
        payload = json.loads(cleaned)
    except (ValueError, TypeError):
        return "INVALID", [], "malformed_json"
    if not isinstance(payload, dict):
        return "INVALID", [], "invalid_shape"
    status, citations = payload.get("status"), payload.get("sources")
    if not isinstance(status, str) or status not in VERDICTS or not isinstance(citations, list):
        return "INVALID", [], "invalid_shape"
    if any(type(ref) is not int or not 1 <= ref <= available for ref in citations):
        return "INVALID", [], "invalid_reference"
    if len(citations) != len(set(citations)) or (status == "SUPPORTED" and not citations):
        return "INVALID", [], "invalid_reference"
    return status, citations, None


def plan(method, prior, changed, link_states, retrieval_ok):
    if method in {"passage", "document"}:
        if not link_states:
            return "UNTRACKED"
        return "REVIEW" if any(state != "intact" for state in link_states) else "LINKS_INTACT"
    if not retrieval_ok:
        return "REVIEW"
    if method == "full":
        return "JUDGE"
    if method == "hybrid" and any(state != "intact" for state in link_states):
        return "REVIEW"
    if changed != "unchanged" or prior != "SUPPORTED":
        return "JUDGE"
    return "REUSE"


def outcome(action, verdict):
    if action == "JUDGE":
        return "SUPPORTED_BY_JUDGE" if verdict == "SUPPORTED" else "REVIEW"
    return action


def apply_edits(docs, edits):
    updated = dict(docs)
    for edit in edits:
        path, before, after = edit["path"], edit["before"], edit["after"]
        if before is None:
            if path in updated or after is None:
                raise ValueError(f"Invalid new document: {path}")
            updated[path] = after
        elif after is None:
            if updated[path] != before:
                raise ValueError(f"Unexpected content in deleted document: {path}")
            del updated[path]
        else:
            if not before or updated[path].count(before) != 1:
                raise ValueError(f"Edit must match exactly once: {path}")
            updated[path] = updated[path].replace(before, after, 1)
    return updated
