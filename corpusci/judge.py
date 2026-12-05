"""Configured OpenAI-compatible chat completion transport."""
from typing import Sequence
from urllib.parse import urlsplit

from corpusci.http import JsonHttpError, request_json, validate_url


class JudgeError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


class JudgeClient:
    def __init__(self, endpoint: str, model: str, api_key: str | None = None):
        try:
            validate_url(endpoint)
        except JsonHttpError as error:
            raise JudgeError(error.code) from error
        if urlsplit(endpoint).query or not model.strip():
            raise JudgeError("invalid_judge_config")
        self.url = endpoint.rstrip("/") + "/chat/completions"
        self.model = model
        self.headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}

    def complete(self, messages: Sequence[dict[str, str]]) -> str:
        try:
            response = request_json(self.url, method="POST", headers=self.headers, body={
                "model": self.model,
                "messages": list(messages),
                "temperature": 0,
                "max_tokens": 320,
            })
        except JsonHttpError as error:
            raise JudgeError(error.code) from error
        try:
            choice = response["choices"][0]
            content = choice["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise JudgeError("invalid_judge_response") from error
        if choice.get("finish_reason") == "length":
            raise JudgeError("truncated_judge_response")
        if choice.get("finish_reason") == "content_filter":
            raise JudgeError("filtered_judge_response")
        if not isinstance(content, str) or not content.strip():
            raise JudgeError("missing_judge_content")
        return content
