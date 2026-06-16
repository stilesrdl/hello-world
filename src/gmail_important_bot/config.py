from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class BotConfig:
    """Runtime settings and importance rules for the Gmail bot."""

    query: str = "in:inbox newer_than:7d"
    poll_seconds: int = 300
    max_results: int = 25
    important_threshold: int = 5
    state_file: str = ".gmail-important-bot-state.json"
    priority_senders: tuple[str, ...] = field(default_factory=tuple)
    keywords: tuple[str, ...] = field(default_factory=tuple)
    important_labels: tuple[str, ...] = ("IMPORTANT", "STARRED")
    exclude_senders: tuple[str, ...] = field(default_factory=tuple)
    slack_webhook_url_env: str | None = "GMAIL_BOT_SLACK_WEBHOOK_URL"


def load_config(path: str | Path | None) -> BotConfig:
    """Load JSON config, returning defaults when no path is provided."""

    if path is None:
        return BotConfig()

    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as config_file:
        raw_config = json.load(config_file)

    if not isinstance(raw_config, dict):
        raise ValueError(f"{config_path} must contain a JSON object")

    return BotConfig(
        query=_string(raw_config, "query", BotConfig.query),
        poll_seconds=_positive_int(raw_config, "poll_seconds", BotConfig.poll_seconds),
        max_results=_positive_int(raw_config, "max_results", BotConfig.max_results),
        important_threshold=_positive_int(
            raw_config, "important_threshold", BotConfig.important_threshold
        ),
        state_file=_string(raw_config, "state_file", BotConfig.state_file),
        priority_senders=_string_tuple(raw_config, "priority_senders"),
        keywords=_string_tuple(raw_config, "keywords"),
        important_labels=_string_tuple(
            raw_config, "important_labels", BotConfig.important_labels
        ),
        exclude_senders=_string_tuple(raw_config, "exclude_senders"),
        slack_webhook_url_env=_optional_string(
            raw_config, "slack_webhook_url_env", BotConfig.slack_webhook_url_env
        ),
    )


def _string(raw_config: dict[str, Any], key: str, default: str) -> str:
    value = raw_config.get(key, default)
    if not isinstance(value, str):
        raise ValueError(f"{key} must be a string")
    return value


def _optional_string(
    raw_config: dict[str, Any], key: str, default: str | None
) -> str | None:
    value = raw_config.get(key, default)
    if value is None or isinstance(value, str):
        return value
    raise ValueError(f"{key} must be a string or null")


def _positive_int(raw_config: dict[str, Any], key: str, default: int) -> int:
    value = raw_config.get(key, default)
    if not isinstance(value, int) or value < 1:
        raise ValueError(f"{key} must be a positive integer")
    return value


def _string_tuple(
    raw_config: dict[str, Any], key: str, default: tuple[str, ...] = ()
) -> tuple[str, ...]:
    value = raw_config.get(key, default)
    if not isinstance(value, list | tuple) or not all(
        isinstance(item, str) for item in value
    ):
        raise ValueError(f"{key} must be a list of strings")
    return tuple(value)
