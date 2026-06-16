from __future__ import annotations

from email.utils import parseaddr

from gmail_important_bot.config import BotConfig
from gmail_important_bot.models import EmailMessage, ImportantMessage


def classify_message(
    message: EmailMessage, config: BotConfig
) -> ImportantMessage | None:
    """Score a normalized email and return it when it needs review."""

    sender_address = _sender_address(message.sender)
    if _matches_sender(sender_address, config.exclude_senders):
        return None

    score = 0
    reasons: list[str] = []
    labels = {label.upper() for label in message.labels}

    matched_label = _first_label_match(labels, config.important_labels)
    if matched_label:
        score += 4
        reasons.append(f"Gmail label: {matched_label}")

    if "UNREAD" in labels:
        score += 1
        reasons.append("Unread")

    matched_sender = _first_sender_match(sender_address, config.priority_senders)
    if matched_sender:
        score += 4
        reasons.append(f"Priority sender: {matched_sender}")

    subject_matches = _keyword_matches(message.subject, config.keywords)
    if subject_matches:
        score += 3
        reasons.append(f"Subject keyword: {subject_matches[0]}")

    snippet_matches = _keyword_matches(message.snippet, config.keywords)
    if snippet_matches:
        score += 2
        reasons.append(f"Snippet keyword: {snippet_matches[0]}")

    if message.has_attachment:
        score += 1
        reasons.append("Has attachment")

    if score < config.important_threshold:
        return None

    return ImportantMessage(message=message, score=score, reasons=tuple(reasons))


def _sender_address(sender: str) -> str:
    _, address = parseaddr(sender)
    return (address or sender).strip().lower()


def _first_sender_match(sender_address: str, patterns: tuple[str, ...]) -> str | None:
    for pattern in patterns:
        normalized = pattern.strip().lower()
        if not normalized:
            continue
        if _sender_matches_pattern(sender_address, normalized):
            return pattern
    return None


def _matches_sender(sender_address: str, patterns: tuple[str, ...]) -> bool:
    return _first_sender_match(sender_address, patterns) is not None


def _sender_matches_pattern(sender_address: str, pattern: str) -> bool:
    if pattern.startswith("@"):
        return sender_address.endswith(pattern)
    if "@" not in pattern:
        return sender_address.endswith(f"@{pattern}") or sender_address.endswith(
            f".{pattern}"
        )
    return sender_address == pattern


def _first_label_match(
    labels: set[str], important_labels: tuple[str, ...]
) -> str | None:
    for label in important_labels:
        normalized = label.strip().upper()
        if normalized in labels:
            return label
    return None


def _keyword_matches(text: str, keywords: tuple[str, ...]) -> list[str]:
    lowered_text = text.lower()
    return [
        keyword
        for keyword in keywords
        if keyword.strip() and keyword.strip().lower() in lowered_text
    ]
