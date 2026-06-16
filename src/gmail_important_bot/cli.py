from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

from gmail_important_bot.classifier import classify_message
from gmail_important_bot.config import BotConfig, load_config
from gmail_important_bot.gmail import build_gmail_service, fetch_messages
from gmail_important_bot.models import ImportantMessage
from gmail_important_bot.notifier import ConsoleNotifier, SlackNotifier
from gmail_important_bot.state import SeenState


def main() -> int:
    args = _parse_args()
    config_path = _config_path(args.config)
    config = load_config(config_path)
    service = build_gmail_service(args.credentials, args.token)

    try:
        if args.once:
            run_once(service, config, include_seen=args.include_seen)
            return 0

        while True:
            run_once(service, config, include_seen=args.include_seen)
            time.sleep(config.poll_seconds)
    except KeyboardInterrupt:
        print("\nStopping Gmail monitor.")
        return 0


def run_once(service: object, config: BotConfig, include_seen: bool = False) -> None:
    state = SeenState.load(config.state_file)
    messages = fetch_messages(service, query=config.query, max_results=config.max_results)

    important_messages: list[ImportantMessage] = []
    for message in messages:
        if not include_seen and state.is_seen(message.id):
            continue

        important = classify_message(message, config)
        if important is not None:
            important_messages.append(important)

    important_messages.sort(
        key=lambda important: (
            important.score,
            important.message.received_at.timestamp()
            if important.message.received_at
            else 0,
        ),
        reverse=True,
    )

    _notify(config, important_messages)

    if important_messages and not include_seen:
        state.mark_seen({important.message.id for important in important_messages})
        state.save()


def _notify(config: BotConfig, important_messages: list[ImportantMessage]) -> None:
    ConsoleNotifier().notify(important_messages)

    webhook_url = _slack_webhook_url(config)
    if webhook_url and important_messages:
        try:
            SlackNotifier(webhook_url).notify(important_messages)
        except OSError as exc:
            print(f"Slack notification failed: {exc}", file=sys.stderr)


def _slack_webhook_url(config: BotConfig) -> str | None:
    if not config.slack_webhook_url_env:
        return None
    return os.environ.get(config.slack_webhook_url_env)


def _config_path(config_arg: str | None) -> Path | None:
    if config_arg:
        return Path(config_arg)

    default_path = Path("config.json")
    if default_path.exists():
        return default_path

    return None


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Monitor Gmail and alert when messages look important."
    )
    parser.add_argument(
        "--credentials",
        default="credentials.json",
        help="Path to Google OAuth desktop credentials JSON.",
    )
    parser.add_argument(
        "--token",
        default="token.json",
        help="Path where the Gmail OAuth token should be stored.",
    )
    parser.add_argument(
        "--config",
        help="Path to JSON config. Defaults to config.json when present.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Check Gmail once and exit instead of polling forever.",
    )
    parser.add_argument(
        "--include-seen",
        action="store_true",
        help="Notify for messages that were already reported in prior runs.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    raise SystemExit(main())
