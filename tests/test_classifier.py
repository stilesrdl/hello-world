from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from gmail_important_bot.classifier import classify_message
from gmail_important_bot.config import BotConfig
from gmail_important_bot.models import EmailMessage


class ClassifierTest(unittest.TestCase):
    def test_priority_sender_and_subject_keyword_are_important(self) -> None:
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

        self.assertIsNotNone(important)
        assert important is not None
        self.assertEqual(important.score, 7)
        self.assertIn("Priority sender: ceo@example.com", important.reasons)
        self.assertIn("Subject keyword: deadline", important.reasons)

    def test_excluded_sender_is_ignored_even_with_keywords(self) -> None:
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

        self.assertIsNone(classify_message(message, config))

    def test_domain_sender_pattern_matches_subdomains(self) -> None:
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

        self.assertIsNotNone(important)
        assert important is not None
        self.assertEqual(important.score, 4)

    def test_low_score_message_is_not_important(self) -> None:
        config = BotConfig(important_threshold=5, keywords=("review",))
        message = EmailMessage(
            id="msg-4",
            thread_id="thread-4",
            sender="teammate@example.com",
            subject="Weekly review notes",
            snippet="",
        )

        self.assertIsNone(classify_message(message, config))


if __name__ == "__main__":
    unittest.main()
