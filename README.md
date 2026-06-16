# Gmail Important Bot

A small Python bot that monitors your Gmail inbox and tells you when a message
looks important enough to review.

It uses the Gmail API with a read-only OAuth token, scores recent messages with
configurable rules, prints a concise review summary, and can optionally send the
same summary to Slack through an incoming webhook.

## What counts as important?

The bot adds points for signals such as:

- Gmail labels like `IMPORTANT` or `STARRED`
- unread messages
- priority senders or sender domains
- keywords in the subject or snippet
- attachments

Messages whose score reaches `important_threshold` are reported. You can tune the
rules in `config.json`.

## Setup

1. Create Gmail API credentials:
   - Go to Google Cloud Console.
   - Enable the Gmail API.
   - Create an OAuth client ID for a Desktop app.
   - Download the JSON file as `credentials.json` in this repository.
2. Install the bot:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e .
   ```

3. Create your local config:

   ```bash
   cp config.example.json config.json
   ```

4. Edit `config.json` with your priority senders, keywords, and threshold.

5. Run one check:

   ```bash
   gmail-important-bot --once
   ```

   The first run opens a browser for Google OAuth consent and writes
   `token.json` locally. The bot requests only the Gmail read-only scope.

## Continuous monitoring

Run without `--once` to keep polling:

```bash
gmail-important-bot
```

The polling interval is controlled by `poll_seconds` in `config.json`.

The bot stores IDs it already reported in `.gmail-important-bot-state.json` so it
does not repeatedly alert on the same important message. Use `--include-seen` if
you want to reprint previous alerts.

## Slack notifications

To send alerts to Slack as well as the console:

1. Create a Slack incoming webhook.
2. Export the webhook URL using the environment variable configured in
   `config.json`:

   ```bash
   export GMAIL_BOT_SLACK_WEBHOOK_URL="https://hooks.slack.com/services/..."
   gmail-important-bot
   ```

Do not commit your `credentials.json`, `token.json`, `config.json`, or webhook
URL.

## Configuration

See `config.example.json` for all options.

- `query`: Gmail search query to monitor.
- `poll_seconds`: delay between checks in continuous mode.
- `max_results`: maximum Gmail messages to inspect per poll.
- `important_threshold`: minimum score needed to notify.
- `priority_senders`: exact addresses, domains like `example.com`, or suffixes
  like `@example.com`.
- `keywords`: important terms matched against subject and snippet.
- `important_labels`: Gmail label IDs that should increase the score.
- `exclude_senders`: senders or domains to ignore.
- `slack_webhook_url_env`: environment variable containing a Slack webhook URL.
