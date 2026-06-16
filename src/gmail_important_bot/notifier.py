from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass

from gmail_important_bot.models import ImportantMessage


@dataclass(frozen=True)
class ConsoleNotifier:
    """Writes review-worthy messages to stdout."""

    def notify(self, messages: list[ImportantMessage]) -> None:
        if not messages:
            print("No important Gmail messages found.")
            return

        print(f"Found {len(messages)} important Gmail message(s):")
        for index, important in enumerate(messages, start=1):
            message = important.message
            reasons = ", ".join(important.reasons)
            print(f"\n{index}. {message.subject or '(no subject)'}")
            print(f"   From: {message.sender or '(unknown sender)'}")
            print(f"   Date: {message.display_date}")
            print(f"   Score: {important.score}")
            print(f"   Why: {reasons}")
            if message.snippet:
                print(f"   Snippet: {message.snippet}")


@dataclass(frozen=True)
class SlackNotifier:
    """Sends review summaries to a Slack incoming webhook."""

    webhook_url: str

    def notify(self, messages: list[ImportantMessage]) -> None:
        if not messages:
            return

        payload = {"text": _slack_text(messages)}
        request = urllib.request.Request(
            self.webhook_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            if response.status >= 400:
                raise RuntimeError(f"Slack webhook returned HTTP {response.status}")


def _slack_text(messages: list[ImportantMessage]) -> str:
    lines = [f"Found {len(messages)} important Gmail message(s) to review:"]
    for important in messages:
        message = important.message
        reasons = ", ".join(important.reasons)
        lines.extend(
            [
                "",
                f"*{message.subject or '(no subject)'}*",
                f"From: {message.sender or '(unknown sender)'}",
                f"Date: {message.display_date}",
                f"Score: {important.score}",
                f"Why: {reasons}",
            ]
        )
        if message.snippet:
            lines.append(f"Snippet: {message.snippet}")
    return "\n".join(lines)
