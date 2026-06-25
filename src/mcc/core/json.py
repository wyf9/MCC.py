from __future__ import annotations

import json
from typing import cast

from mcc.core.errors import MccProtocolParseError
from mcc.types.protocol import JsonObject, JsonValue


def parse_json_text(text: str, context: str) -> JsonValue:
    try:
        return cast(JsonValue, json.loads(text))
    except json.JSONDecodeError as error:
        raise MccProtocolParseError(f"Failed to parse {context} as JSON.", text, error) from error


def is_json_object(value: object) -> bool:
    return isinstance(value, dict)


def expect_json_object(value: object, context: str) -> JsonObject:
    if not isinstance(value, dict):
        raise MccProtocolParseError(
            f"Expected {context} to be a JSON object.",
            json.dumps(value),
        )
    return cast(JsonObject, value)


def expect_string(value: object, context: str, raw: str) -> str:
    if not isinstance(value, str):
        raise MccProtocolParseError(f"Expected {context} to be a string.", raw)
    return value


def expect_boolean(value: object, context: str, raw: str) -> bool:
    if not isinstance(value, bool):
        raise MccProtocolParseError(f"Expected {context} to be a boolean.", raw)
    return value


def expect_number(value: object, context: str, raw: str) -> int | float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise MccProtocolParseError(f"Expected {context} to be a number.", raw)
    return value
