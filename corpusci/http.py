"""Bounded JSON HTTP requests for configured services."""
from http.client import HTTPException
import ipaddress
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from corpusci.json_data import load_json


MAX_RESPONSE_BYTES = 1024 * 1024


class JsonHttpError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_url(url: str) -> None:
    try:
        if any(ord(char) <= 32 or ord(char) == 127 for char in url):
            raise ValueError
        parts = urlsplit(url)
        host = parts.hostname
        _ = parts.port
        if not host or parts.username is not None or parts.password is not None or parts.fragment:
            raise ValueError
        if parts.scheme == "https":
            return
        if parts.scheme == "http" and (host == "localhost" or ipaddress.ip_address(host).is_loopback):
            return
    except ValueError:
        pass
    raise JsonHttpError("invalid_endpoint")


def request_json(
    url: str, *, method: str = "GET", body: object = None, headers: dict[str, str] | None = None
) -> object:
    validate_url(url)
    request_headers = {"Accept": "application/json", **(headers or {})}
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        request_headers["Content-Type"] = "application/json"
    try:
        request = Request(url, data=data, headers=request_headers, method=method)
        with build_opener(_NoRedirect).open(request, timeout=30) as response:
            content = response.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as error:
        error.close()
        raise JsonHttpError(f"http_{error.code}") from error
    except (OSError, HTTPException, URLError, ValueError) as error:
        raise JsonHttpError("transport_error") from error
    if len(content) > MAX_RESPONSE_BYTES:
        raise JsonHttpError("response_too_large")
    try:
        return load_json(content.decode("utf-8"))
    except (ValueError, RecursionError) as error:
        raise JsonHttpError("invalid_response_json") from error
