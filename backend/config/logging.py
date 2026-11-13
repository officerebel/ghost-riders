"""Logging filter that removes sensitive values (Requirement 8.6).

Passwords, tokens and contact links must never reach the logs. The filter:

* formats the message and replaces values after sensitive keys, for example
  ``password=hunter2`` or ``"contact_link": "https://..."``,
* replaces sensitive keys in dicts passed as log arguments,
* replaces sensitive ``extra=`` attributes on the log record.
"""

import logging
import re
from typing import Any

REDACTED = "[REDACTED]"

# Matches key names such as password, new_password, reset_token, csrfmiddlewaretoken,
# contact_link, sessionid and secret_key.
SENSITIVE_KEY = re.compile(r"password|token|contact_link|secret|sessionid", re.IGNORECASE)

_KEY = r"[\w-]*(?:password|token|contact_link|secret|sessionid)[\w-]*"
SENSITIVE_PAIR = re.compile(
    r"""(?P<key>["']?""" + _KEY + r"""["']?\s*[:=]\s*)"""
    r"""(?P<value>"[^"]*"|'[^']*'|[^\s,&;}\])]+)""",
    re.IGNORECASE,
)

# Attributes every LogRecord has; never treated as user-supplied extras.
_STANDARD_ATTRS = set(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {
    "message",
    "asctime",
}


def redact_text(text: str) -> str:
    return SENSITIVE_PAIR.sub(lambda m: f"{m.group('key')}{REDACTED}", text)


def redact_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: REDACTED
            if isinstance(key, str) and SENSITIVE_KEY.search(key)
            else redact_value(item)
            for key, item in value.items()
        }
    if isinstance(value, list | tuple):
        return type(value)(redact_value(item) for item in value)
    if isinstance(value, str):
        return redact_text(value)
    return value


class RedactSensitiveFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if record.args:
            if isinstance(record.args, dict):
                record.args = redact_value(record.args)
            else:
                record.args = tuple(redact_value(arg) for arg in record.args)

        try:
            message = record.getMessage()
        except Exception:  # noqa: BLE001 - never let logging break the request
            message = str(record.msg)
        record.msg = redact_text(message)
        record.args = None

        for name in list(vars(record)):
            if name in _STANDARD_ATTRS:
                continue
            if SENSITIVE_KEY.search(name):
                setattr(record, name, REDACTED)
        return True
