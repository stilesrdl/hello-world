from __future__ import annotations

from gmail_important_bot.classifier import classify_message
from gmail_important_bot.config import BotConfig
from gmail_important_bot.models import EmailMessage


def test_priority_sender_and_subject_keyword_are_important() -> None:
    config = BotConfig(
        important_threshold=5,
        priority_senders=("ceo@example.com",),
        keywords=("deadline",),
    )
    message = EmailMessage(
        id="msg-1",
        thread_id="thread-1",
        sender="Example CEO <ceo@example.com>",
        subject="Deadline for board packet",
        snippet="Please review this today.",
    )

    important = classify_message(message, config)

    assert important is not None
    assert important.score == 7
    assert "Priority sender: ceo@example.com" in important.reasons
    assert "Subject keyword: deadline" in important.reasons


def test_excluded_sender_is_ignored_even_with_keywords() -> None:
    config = BotConfig(
        important_threshold=3,
        keywords=("urgent",),
        exclude_senders=("newsletter@example.com",),
    )
    message = EmailMessage(
        id="msg-2",
        thread_id="thread-2",
        sender="newsletter@example.com",
        subject="Urgent deal",
        snippet="Urgent urgent urgent",
    )

    assert classify_message(message, config) is None


def test_domain_sender_pattern_matches_subdomains() -> None:
    config = BotConfig(
        important_threshold=4,
        priority_senders=("important-client.com",),
    )
    message = EmailMessage(
        id="msg-3",
        thread_id="thread-3",
        sender="owner@alerts.important-client.com",
        subject="Heads up",
        snippet="",
    )

    important = classify_message(message, config)

    assert important is not None
    assert important.score == 4


def test_low_score_message_is_not_important() -> None:
    config = BotConfig(important_threshold=5, keywords=("review",))
    message = EmailMessage(
        id="msg-4",
        thread_id="thread-4",
        sender="teammate@example.com",
        subject="Weekly review notes",
        snippet="",
    )

    assert classify_message(message, config) is None
