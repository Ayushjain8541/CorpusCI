"""Parse JSON without ambiguous object fields or non-finite values."""
import json


def _object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


def _invalid_number(_: str) -> None:
    raise ValueError("invalid JSON number")


def load_json(text: str) -> object:
    return json.loads(text, object_pairs_hook=_object, parse_constant=_invalid_number)
