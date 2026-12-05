"""Load validated source snapshots and build the fixed TechQA evaluation sample."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import tarfile
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
import zipfile

ROOT = Path(__file__).resolve().parent


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def download(url, path, checksum=None):
    def verify(candidate):
        if checksum and sha256(candidate.read_bytes()).hexdigest() != checksum:
            raise ValueError(f"SHA-256 mismatch: {candidate}. Use the pinned archive.")

    if path.is_file():
        verify(path)
        return path
    temporary = NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", suffix=".part", delete=False)
    pending = Path(temporary.name)
    try:
        with temporary as output, urlopen(url, timeout=60) as source:
            shutil.copyfileobj(source, output)
        verify(pending)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)
    return path


def fastapi(cache):
    manifest = json.loads((ROOT / "corpus_manifest.json").read_text())
    archive = download(manifest["source_archive"], cache / "fastapi.tar.gz")
    docs = {}
    with tarfile.open(archive) as bundle:
        for item in manifest["documents"]:
            path = item["path"]
            with bundle.extractfile(f"fastapi-{manifest['commit']}/{path}") as file:
                content = file.read()
            if sha256(content).hexdigest() != item["sha256"]:
                raise ValueError(f"FastAPI source hash mismatch: {path}")
            docs[path] = content.decode("utf-8")
    cases = read_jsonl(ROOT / "data/cases.jsonl")
    gold = {row["id"]: row for row in read_jsonl(ROOT / "data/gold.jsonl")}
    return docs, cases, gold, {"revision": manifest["commit"], "labels": "provisional_ai_audit"}


def techqa(cache):
    manifest = json.loads((ROOT / "data/techqa_manifest.json").read_text())
    base = f"{manifest['repository']}/resolve/{manifest['revision']}"
    files = {name: download(f"{base}/{name}", cache / f"techqa-{name}", checksum)
             for name, checksum in manifest["sha256"].items()}
    with zipfile.ZipFile(files["corpus.zip"]) as archive:
        docs = {}
        for member in archive.infolist():
            if member.is_dir():
                continue
            path = PurePosixPath(member.filename).name
            if path in docs:
                raise ValueError(f"Ambiguous TechQA filename: {path}")
            docs[path] = archive.read(member).decode("utf-8")
    records = json.loads(files["train.json"].read_text(encoding="utf-8"))
    counts = Counter()
    eligible = []
    for row in records:
        if row["is_impossible"]:
            counts["no_expected_answer"] += 1
            continue
        context, = row["contexts"]
        path = context["filename"]
        if docs[path] != context["text"]:
            raise ValueError(f"TechQA context differs from source: {row['id']}")
        answer = row["answer"]
        matches = list(re.finditer(re.escape(answer), docs[path])) if answer else []
        if not matches:
            counts["non_verbatim_answer"] += 1
            continue
        sets = [[{"path": path, "start_char": m.start(), "end_char": m.end(), "quote": m.group()}]
                for m in matches]
        eligible.append((row, path, sets))
    counts["eligible_exact_answer"] = len(eligible)
    cases, gold, seen = [], {}, set()
    for prefix, split, need in [
        ("TRAIN_", "dev", manifest["development_cases"]),
        ("DEV_", "held_out", manifest["held_out_cases"]),
    ]:
        pool = [entry for entry in eligible if entry[0]["id"].startswith(prefix)]
        count = 0
        for row, path, sets in sorted(pool, key=lambda entry: sha256(
            f"{manifest['sample_seed']}:{entry[0]['id']}".encode()).digest()):
            if path in seen:
                continue
            seen.add(path)
            cases.append({"id": row["id"], "question": row["question"],
                          "expected_answer": row["answer"], "split": split})
            gold[row["id"]] = {"support": "full", "type": "extractive_techqa",
                               "acceptable_evidence_sets": sets}
            count += 1
            if count == need:
                break
        if count != need:
            raise ValueError(f"Insufficient distinct TechQA documents for {split}")
    return docs, cases, gold, {"revision": manifest["revision"], "labels": "published_extractive",
                              "sample_seed": manifest["sample_seed"], **counts}
