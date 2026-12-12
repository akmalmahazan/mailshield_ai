import base64
import re
import time
from datetime import datetime, timezone
from email.utils import parseaddr

from bs4 import BeautifulSoup
from googleapiclient.errors import HttpError

# Safety limits: a scammer can send a huge email to freeze the scan.
# The model only reads the first 5,000 characters anyway, so 200 KB is plenty.
MAX_PART_BYTES = 200_000
MAX_TOTAL_CHARS = 200_000

# Gunicorn kills a request that runs too long, so reading the Inbox has one time limit
# for ALL its Gmail requests and retries together, not one per email.
FETCH_SECONDS = 15


def _execute(request, deadline):
    """Run a Gmail request. If Google says 'slow down', wait 1s, 2s, 4s... and try again,
    but never past the deadline (a time.monotonic() value)."""
    wait = 1
    while True:
        if time.monotonic() >= deadline:
            raise TimeoutError("Gmail took too long")
        try:
            return request.execute()
        except HttpError as e:
            too_fast = e.resp.status in (403, 429) and "ratelimitexceeded" in str(e).lower()
            if not too_fast or time.monotonic() + wait >= deadline:
                raise
            print(f"Gmail rate limit hit, waiting {wait}s...")
            time.sleep(wait)
            wait *= 2


def _decode(data):
    """Gmail sends email content in base64url. Turn it back into text.
    Only the first MAX_PART_BYTES are decoded, so a giant email can't eat the memory."""
    limit = (MAX_PART_BYTES * 4 // 3) // 4 * 4  # base64 characters, kept a multiple of 4
    data = data[:limit]
    padded = data + "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(padded).decode("utf-8", errors="replace")


def _html_to_text(html):
    """Turn an HTML email into plain readable text."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["style", "script", "head"]):
        tag.decompose()
    return soup.get_text(" ")


def _get_body(payload):
    """Find the email text. Prefer plain text, fall back to HTML."""
    plain, html = [], []

    def walk(part):
        mime = part.get("mimeType", "")
        data = part.get("body", {}).get("data")
        if data and mime == "text/plain":
            plain.append(_decode(data))
        elif data and mime == "text/html":
            html.append(_decode(data))
        for sub in part.get("parts", []):
            walk(sub)

    walk(payload)
    if plain:
        return "\n".join(plain)[:MAX_TOTAL_CHARS]
    return _html_to_text("\n".join(html)[:MAX_TOTAL_CHARS])


# Gmail checks every incoming email with SPF, DKIM and DMARC and writes the outcome in an
# "Authentication-Results: mx.google.com; ..." header. Gmail adds its own header at the TOP,
# so the first one from mx.google.com is Gmail's. A sender can add a fake one lower down,
# which is why only the first is used.
GMAIL_AUTH_SERVER = "mx.google.com"
AUTH_WORDS = {"pass", "fail", "softfail", "neutral", "none", "temperror", "permerror",
              "policy", "bestguesspass"}
DOMAIN = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+")


def sender_check(header_list, from_header):
    """SPF, DKIM and DMARC results from Gmail's own check, plus the sending domain.
    Each result is a short word such as "pass", "fail" or "none"."""
    from_domain = parseaddr(from_header)[1].rpartition("@")[2].strip().lower()
    gmail_results = [
        h["value"] for h in header_list
        if h.get("name", "").lower() == "authentication-results"
        and h.get("value", "").strip().lower().startswith(GMAIL_AUTH_SERVER)
    ]
    text = gmail_results[0] if gmail_results else ""

    def results(method):
        found = [w.lower() for w in re.findall(rf"\b{method}=([A-Za-z]+)", text)]
        return [w if w in AUTH_WORDS else "none" for w in found]

    spf, dkim, dmarc = results("spf"), results("dkim"), results("dmarc")
    match = re.search(r"\bdmarc=[A-Za-z]+[^;]*?\bheader\.from=([A-Za-z0-9.-]+)", text)
    domain = (match.group(1) if match else from_domain).lower()
    return {
        "spf": spf[0] if spf else "none",
        "dkim": "pass" if "pass" in dkim else (dkim[0] if dkim else "none"),  # any valid signature
        "dmarc": dmarc[0] if dmarc else "none",
        "domain": domain if DOMAIN.fullmatch(domain) else "",
    }


def fetch_latest_emails(gmail, max_results=20):
    """The newest Inbox emails (read-only). Raises HttpError or TimeoutError if Gmail
    can't deliver them within FETCH_SECONDS."""
    deadline = time.monotonic() + FETCH_SECONDS
    response = _execute(gmail.users().messages().list(
        userId="me", labelIds=["INBOX"], maxResults=max_results,
    ), deadline)

    emails = []
    for m in response.get("messages", []):
        msg = _execute(gmail.users().messages().get(
            userId="me", id=m["id"], format="full"
        ), deadline)

        header_list = msg["payload"].get("headers", [])
        headers = {h["name"].lower(): h["value"] for h in header_list}
        # When Gmail itself received the email. Unlike the "Date" line, the sender can't fake this.
        try:
            received_at = datetime.fromtimestamp(int(msg["internalDate"]) / 1000, timezone.utc)
        except (KeyError, TypeError, ValueError):
            received_at = None
        emails.append({
            "id": msg["id"],
            "received_at": received_at,
            "sender": headers.get("from", ""),
            "auth": sender_check(header_list, headers.get("from", "")),
            "subject": headers.get("subject", "(no subject)"),
            "date": headers.get("date", ""),
            "body": _get_body(msg["payload"]),
        })
    return emails
