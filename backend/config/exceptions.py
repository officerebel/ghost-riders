"""Shared API error format (design: "Error handling").

Every error response has the shape::

    {"detail": "Human readable message", "fields": {"field": ["message", ...]}}

``fields`` is only present for validation errors on specific fields. Nested fields use
dotted names, for example ``"trick_goals.0.custom_name"``.
"""

from typing import Any

from rest_framework.response import Response
from rest_framework.views import exception_handler

GENERIC_FIELD_MESSAGE = "Please check the highlighted fields."
GENERIC_MESSAGE = "Something went wrong."
TOP_LEVEL_KEYS = {"detail", "non_field_errors"}


def _messages(value: Any) -> list[str]:
    if isinstance(value, list | tuple):
        result: list[str] = []
        for item in value:
            result.extend(_messages(item))
        return result
    if isinstance(value, dict):
        return [msg for item in value.values() for msg in _messages(item)]
    return [str(value)]


def _collect_fields(prefix: str, value: Any, fields: dict[str, list[str]]) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            _collect_fields(f"{prefix}.{key}" if prefix else str(key), item, fields)
    elif isinstance(value, list | tuple) and any(isinstance(i, dict | list) for i in value):
        for index, item in enumerate(value):
            if item:
                _collect_fields(f"{prefix}.{index}", item, fields)
    else:
        fields.setdefault(prefix, []).extend(_messages(value))


def format_error(data: Any) -> dict[str, Any]:
    detail_parts: list[str] = []
    fields: dict[str, list[str]] = {}

    if isinstance(data, dict):
        for key, value in data.items():
            if key in TOP_LEVEL_KEYS:
                detail_parts.extend(_messages(value))
            else:
                _collect_fields(str(key), value, fields)
    else:
        detail_parts.extend(_messages(data))

    if detail_parts:
        detail = " ".join(detail_parts)
    else:
        detail = GENERIC_FIELD_MESSAGE if fields else GENERIC_MESSAGE

    body: dict[str, Any] = {"detail": detail}
    if fields:
        body["fields"] = fields
    return body


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    response = exception_handler(exc, context)
    if response is None:
        # Unhandled errors become a plain 500 from Django; no stack traces reach users
        # because DEBUG is off in production.
        return None
    response.data = format_error(response.data)
    return response
