"""Run a model on candidate text, with no access to the benchmark labels."""
import json
import os
from pathlib import Path
import re
from time import perf_counter
from urllib.request import Request, urlopen

from validation.evidence import source_spans

MODEL = "mlx-community/Qwen2.5-7B-Instruct-4bit"
MODEL_REVISION = "c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed"
MAX_TOKENS = 320
PROMPT = Path(__file__).with_name("selector_prompt.txt").read_text(encoding="utf-8").strip()


class LocalModel:
    def __init__(self, model=MODEL, revision=MODEL_REVISION, *, no_thinking=False):
        from mlx_lm import load
        self.model, self.tokenizer = load(model, revision=revision)
        self.no_thinking = no_thinking

    def format_prompt(self, messages):
        options = {"enable_thinking": False} if self.no_thinking else {}
        return self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, **options,
        )

    def __call__(self, messages):
        from mlx_lm import stream_generate
        from mlx_lm.sample_utils import make_sampler

        prompt = self.format_prompt(messages)
        parts = []
        for response in stream_generate(self.model, self.tokenizer, prompt, max_tokens=MAX_TOKENS,
                                        sampler=make_sampler(temp=0)):
            parts.append(response.text)
        return "".join(parts), {"prompt_tokens": response.prompt_tokens,
                                "completion_tokens": response.generation_tokens,
                                "finish_reason": response.finish_reason}


class HTTPModel:
    def __init__(self, endpoint, model):
        self.url = endpoint.rstrip("/") + "/chat/completions"
        self.model = model

    def __call__(self, messages):
        body = json.dumps({"model": self.model, "messages": messages, "temperature": 0,
                           "max_tokens": MAX_TOKENS}).encode()
        headers = {"Content-Type": "application/json"}
        if key := os.getenv("CORPUSCI_MODEL_API_KEY"):
            headers["Authorization"] = f"Bearer {key}"
        with urlopen(Request(self.url, body, headers), timeout=120) as response:
            data = json.load(response)
        first = data["choices"][0]
        usage = {**(data.get("usage") or {}), "finish_reason": first.get("finish_reason")}
        return first["message"]["content"] or "", usage


def select(model, docs, chunks, question, answer):
    candidates = []
    for index, chunk in enumerate(chunks, 1):
        lines = [f"{line}: {docs[chunk.path][start:end].strip()}"
                 for line, (start, end) in enumerate(chunk.units, 1)]
        candidates.append(f"Candidate {index} | {chunk.path}\n" + "\n".join(lines))
    user = json.dumps({"question": question, "expected_answer": answer}, ensure_ascii=False)
    user += "\n\nSOURCE CANDIDATES\n" + "\n\n".join(candidates)
    started = perf_counter()
    text, usage = model([{"role": "system", "content": PROMPT}, {"role": "user", "content": user}])
    elapsed = perf_counter() - started
    clean = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", text.strip(), flags=re.I)
    try:
        payload = json.loads(clean)
    except (ValueError, TypeError):
        payload = None
    if (not isinstance(payload, dict) or payload.get("status") not in ("full", "partial", "none")
            or not isinstance(payload.get("spans"), list)):
        return "NEEDS_REVIEW", None, [], {"invalid": 1, "seconds": elapsed, **usage}, text
    status = payload["status"]
    selected, invalid = source_spans(chunks, payload["spans"])
    invalid += bool(selected) if status == "none" else not selected
    outcome = "NEEDS_REVIEW"
    if not invalid:
        outcome = {"full": "PROPOSED", "partial": "NEEDS_REVIEW", "none": "UNTRACKED"}[status]
    return outcome, status, selected, {"invalid": invalid, "seconds": elapsed, **usage}, text
