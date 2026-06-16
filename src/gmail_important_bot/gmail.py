from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

from gmail_important_bot.models import EmailMessage

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
METADATA_HEADERS = ["From", "Subject", "Date"]


def build_gmail_service(credentials_path: str | Path, token_path: str | Path) -> Any:
    """Create an authenticated Gmail API service using OAuth desktop credentials."""

    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise RuntimeError(
            "Missing Gmail API dependencies. Install them with `pip install -e .`."
        ) from exc

    token_file = Path(token_path)
    credentials = None

    if token_file.exists():
        credentials = Credentials.from_authorized_user_file(token_file, SCOPES)

    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(credentials_path), SCOPES
            )
            credentials = flow.run_local_server(port=0)

        token_file.parent.mkdir(parents=True, exist_ok=True)
        token_file.write_text(credentials.to_json(), encoding="utf-8")

    return build("gmail", "v1", credentials=credentials)


def fetch_messages(service: Any, query: str, max_results: int) -> list[EmailMessage]:
    """Fetch recent Gmail messages and normalize the fields used by the bot."""

    response = (
        service.users()
        .messages()
        .list(userId="me", q=query, maxResults=max_results)
        .execute()
    )
    message_refs = response.get("messages", [])
    messages: list[EmailMessage] = []

    for message_ref in message_refs:
        message_id = message_ref["id"]
        raw_message = (
            service.users()
            .messages()
            .get(userId="me", id=message_id, format="full")
            .execute()
        )
        messages.append(_parse_message(raw_message))

    return messages


def _parse_message(raw_message: dict[str, Any]) -> EmailMessage:
    payload = raw_message.get("payload", {})
    headers = _headers_by_name(payload.get("headers", []))
    labels = tuple(raw_message.get("labelIds", []))
    received_at = _message_datetime(raw_message, headers.get("date", ""))

    return EmailMessage(
        id=raw_message["id"],
        thread_id=raw_message.get("threadId", ""),
        sender=headers.get("from", ""),
        subject=headers.get("subject", ""),
        snippet=raw_message.get("snippet", ""),
        labels=labels,
        received_at=received_at,
        has_attachment=_has_attachment(payload),
    )


def _headers_by_name(headers: list[dict[str, str]]) -> dict[str, str]:
    return {
        header.get("name", "").lower(): header.get("value", "")
        for header in headers
        if header.get("name")
    }


def _message_datetime(
    raw_message: dict[str, Any], date_header: str
) -> datetime | None:
    internal_date = raw_message.get("internalDate")
    if isinstance(internal_date, str) and internal_date.isdigit():
        return datetime.fromtimestamp(int(internal_date) / 1000, tz=timezone.utc)

    if date_header:
        try:
            parsed = parsedate_to_datetime(date_header)
        except (TypeError, ValueError):
            return None
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed

    return None


def _has_attachment(payload: dict[str, Any]) -> bool:
    filename = payload.get("filename")
    body = payload.get("body", {})
    if filename and body.get("attachmentId"):
        return True

    return any(_has_attachment(part) for part in payload.get("parts", []))
