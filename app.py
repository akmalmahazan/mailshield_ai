import json
import logging
import os
import re
import secrets
import sys
import time
from datetime import datetime, timedelta, timezone
from email.utils import parseaddr
from pathlib import Path

from dotenv import load_dotenv
import requests
from urllib.parse import quote

from flask import Flask, abort, jsonify, redirect, render_template, request, session, url_for
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google_auth_httplib2 import AuthorizedHttp
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from httplib2 import Http
from oauthlib.oauth2.rfc6749.errors import OAuth2Error
from werkzeug.middleware.proxy_fix import ProxyFix

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
CLIENT_SECRET_FILE = BASE_DIR / "client_secret.json"
SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/gmail.readonly",
]
GMAIL_SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
MAX_EMAILS = 20
GMAIL_TIMEOUT = 10  # seconds one Gmail request may hang (Google's default is 60)
MALAYSIA_TIME = timezone(timedelta(hours=8))
# How long a sign-in lasts (Q8)
IDLE_MINUTES = 30  # signed out after 30 minutes with no clicks
MAX_MINUTES = 60   # and always after 1 hour, when Google's Gmail permission runs out anyway


def env_on(name):
    """True when a .env switch is set to 1 / true / yes."""
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes")


# Switches in .env (all OFF unless you turn them on)
DEBUG = env_on("FLASK_DEBUG")            # localhost only, never on the server
HTTPS = env_on("HTTPS")                  # turn on when hosted behind HTTPS
BEHIND_PROXY = env_on("BEHIND_PROXY")    # turn on when Nginx sits in front

# Let app.py use the ML code inside the ml folder
sys.path.append(str(BASE_DIR / "ml"))
from predict import PHISHING_THRESHOLD, SUSPICIOUS_THRESHOLD, classify  # noqa: E402
from explain import explain  # noqa: E402
from advice import get_caution_advice, get_indicator_type  # noqa: E402
from gmail_client import fetch_latest_emails  # noqa: E402
from translations import (  # noqa: E402
    ADVICE_MS, INDICATOR_TYPES_MS, LANGUAGES, MONTHS_MS, translate,
)
from database import (  # noqa: E402
    EmailResult, PhishingIndicator, ScanSession, SessionLocal, User,
    decrypt, encrypt, init_db,
)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("mailshield")

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]

# Session cookie: JavaScript can't read it, other sites can't send it with forms,
# HTTPS-only when hosted, and the browser forgets it after MAX_MINUTES
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=HTTPS,
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=MAX_MINUTES),
)

# Behind Nginx, trust its X-Forwarded headers so Flask knows the real https:// address
if BEHIND_PROXY:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)


# ---------------- rate limiting (Flask-Limiter) ----------------
def limit_key():
    """Limit per signed-in user, or per IP address before sign-in."""
    return session.get("user_id") or get_remote_address()


limiter = Limiter(
    key_func=limit_key,
    app=app,
    default_limits=["300 per hour"],
    storage_uri="memory://",
)


# ---------------- security headers ----------------
CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' https://fonts.googleapis.com",
    "font-src https://fonts.gstatic.com",
    "img-src 'self' data:",
    "form-action 'self'",
    "frame-ancestors 'none'",
    "base-uri 'none'",
    "object-src 'none'",
])


@app.after_request
def security_headers(response):
    response.headers["Content-Security-Policy"] = CSP
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if HTTPS:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if session.get("user_id"):
        response.headers["Cache-Control"] = "no-store"  # don't keep private pages in the browser cache
    return response

init_db()  # make sure the 4 tables exist


# ---------------- template helpers ----------------
def get_csrf_token():
    """A secret per browser session, checked on every form submit (blocks CSRF)."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def get_lang():
    """The interface language chosen by this browser: 'en' or 'ms'."""
    lang = session.get("lang", "en")
    return lang if lang in LANGUAGES else "en"


def t(key, **values):
    return translate(get_lang(), key, **values)


THEMES = ("light", "dark")
THEME_COOKIE_DAYS = 365


def get_theme():
    """Light or dark mode, remembered in a small cookie (not secret, so JavaScript may set it too)."""
    theme = request.cookies.get("theme", "light")
    return theme if theme in THEMES else "light"


@app.context_processor
def inject_helpers():
    return {"csrf_token": get_csrf_token(), "t": t, "lang": get_lang(), "theme": get_theme(),
            "session_timer": session_time_left()}


def clear_session_keep_language():
    lang = get_lang()
    session.clear()
    session["lang"] = lang


@app.template_filter("local_time")
def local_time(value):
    """UTC time from the database -> Malaysia time, e.g. 'Today, 3:41 pm'."""
    if value is None:
        return ""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    local = value.astimezone(MALAYSIA_TIME)
    today = datetime.now(MALAYSIA_TIME).date()
    hour = local.hour % 12 or 12
    if get_lang() == "ms":
        clock = f"{hour}:{local.minute:02d} {'pg' if local.hour < 12 else 'ptg'}"
        month = MONTHS_MS[local.month - 1]
    else:
        clock = f"{hour}:{local.minute:02d} {'am' if local.hour < 12 else 'pm'}"
        month = local.strftime("%b")
    if local.date() == today:
        return f"{t('today')}, {clock}"
    if local.date() == today - timedelta(days=1):
        return f"{t('yesterday')}, {clock}"
    return f"{local.day} {month} {local.year}, {clock}"


# ---------------- helpers ----------------
def make_flow(state=None):
    return Flow.from_client_secrets_file(
        str(CLIENT_SECRET_FILE),
        scopes=SCOPES,
        state=state,
        redirect_uri=url_for("callback", _external=True),
    )


def current_user(db):
    """The signed-in User row, or None.
    The cookie must belong to the user's latest sign-in and the user must not have
    signed out, so an old or copied cookie stops working."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    user = db.get(User, user_id)
    if not user or not user.access_token or not user.session_created_at:
        return None
    signed_in_at = user.session_created_at
    if signed_in_at.tzinfo is None:
        signed_in_at = signed_in_at.replace(tzinfo=timezone.utc)
    # PostgreSQL may give the time back in another time zone, so compare as a number
    if abs(session.get("login_at", 0) - signed_in_at.timestamp()) > 0.001:
        return None
    return user


def get_credentials(user):
    """Rebuild Google credentials from the encrypted token in the database.
    Returns None if the token has expired (the user must sign in again)."""
    if not user or not user.access_token:
        return None
    expiry = user.token_expiry
    if expiry is not None:
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
        if expiry <= datetime.now(timezone.utc):
            return None
    return Credentials(token=decrypt(user.access_token))


def forget_gmail_token(db, user):
    """Delete the saved Gmail token and ask Google to cancel it, so it can't be used anywhere."""
    token = decrypt(user.access_token)
    user.access_token = None
    db.commit()
    try:
        requests.post(
            "https://oauth2.googleapis.com/revoke", data={"token": token},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=5,
        )
    except requests.RequestException as e:
        log.warning("Token revoke failed: %s", e)


def show_message(title, message, link_url, link_text, user_name=None, status=200):
    return render_template(
        "message.html", title=title, message=message,
        link_url=link_url, link_text=link_text, user_name=user_name,
    ), status


def check_csrf():
    """Stop forms that were sent from another website."""
    if not secrets.compare_digest(request.form.get("csrf_token", ""), get_csrf_token()):
        abort(400)


@app.errorhandler(429)
def too_many_requests(e):
    return show_message(
        t("too_many_t"), t("too_many_d"), url_for("index"), t("back"), status=429,
    )


# ---------------- session time limits (Q8) ----------------
def session_time_left():
    """Seconds left before the idle limit and the 1-hour limit, or None when signed out.
    The page uses this to sign itself out on time (static/session.js)."""
    if "user_id" not in session or "login_at" not in session:
        return None
    now = time.time()
    login_at = session["login_at"]
    last_seen = session.get("last_seen", login_at)
    return {
        "idle": max(0, int(last_seen + IDLE_MINUTES * 60 - now) + 1),
        "max": max(0, int(login_at + MAX_MINUTES * 60 - now) + 1),
    }


CLEANUP_EVERY = 5 * 60  # seconds
_last_cleanup = 0.0


@app.before_request
def clean_up_old_tokens():
    """Delete Gmail tokens from sign-ins older than MAX_MINUTES, even if that user never
    comes back (closed the tab, laptop asleep). Google's token has expired by then anyway.
    Runs at most once every 5 minutes, on any visitor's request."""
    global _last_cleanup
    if request.endpoint == "static" or time.time() - _last_cleanup < CLEANUP_EVERY:
        return None
    _last_cleanup = time.time()
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=MAX_MINUTES)
    try:
        with SessionLocal() as db:
            old = (
                db.query(User)
                .filter(User.access_token.isnot(None))
                .filter((User.session_created_at < cutoff) | (User.token_expiry < datetime.now(timezone.utc)))
                .all()
            )
            for user in old:
                user.access_token = None
            db.commit()
            if old:
                log.info("Deleted %d expired Gmail token(s)", len(old))
    except Exception:
        log.exception("Token clean-up failed")  # never block the page because of clean-up
    return None


@app.before_request
def end_old_sessions():
    """Sign the user out after IDLE_MINUTES without a click, or MAX_MINUTES after signing in.
    Both times come from the server clock. login_at is also checked against the database
    in current_user(), so an edited or copied cookie can't make a sign-in last longer."""
    if "user_id" not in session or request.endpoint == "static":
        return None
    now = time.time()
    login_at = session.get("login_at", 0)
    last_seen = session.get("last_seen", login_at)
    if now - login_at > MAX_MINUTES * 60:
        reason = "max"
    elif now - last_seen > IDLE_MINUTES * 60:
        reason = "idle"
    else:
        # Still active: restart the idle clock. The page's own "how long is left?" check
        # is not the user doing anything, so it doesn't count as activity.
        if request.endpoint != "session_status":
            session["last_seen"] = now
        return None

    with SessionLocal() as db:
        user = current_user(db)  # only this sign-in's token, not a newer one
        if user:
            forget_gmail_token(db, user)
    clear_session_keep_language()
    log.info("Session ended (%s)", reason)
    if request.endpoint in ("session_status", "session_stay"):
        return jsonify(active=False, reason=reason)
    return show_message(
        t(f"ended_{reason}_t"), t(f"ended_{reason}_d", idle=IDLE_MINUTES, hours=MAX_MINUTES // 60),
        url_for("login"), t("sign_in_again"),
    )


@app.route("/session/status")
def session_status():
    """Asked by session.js: is this sign-in still active, and how long is left?
    The server sees clicks from every tab, so a tab asks here before signing itself out."""
    left = session_time_left()
    with SessionLocal() as db:
        if not left or not current_user(db):
            return jsonify(active=False, reason="out")
    return jsonify(active=True, idle_left=left["idle"], max_left=left["max"])


@app.route("/session/stay", methods=["POST"])
def session_stay():
    """The "Stay signed in" button: counts as activity, so the idle clock restarts.
    It can't move the 1-hour limit."""
    check_csrf()
    return session_status()


@app.route("/session/ended")
def session_ended():
    """Where session.js sends the page when time is up. If the session somehow is still
    active, nothing is ended and the user just goes home."""
    with SessionLocal() as db:
        if current_user(db):
            return redirect(url_for("index"))
    reason = request.args.get("reason")
    if reason not in ("idle", "max"):
        return redirect(url_for("index"))
    return show_message(
        t(f"ended_{reason}_t"), t(f"ended_{reason}_d", idle=IDLE_MINUTES, hours=MAX_MINUTES // 60),
        url_for("login"), t("sign_in_again"),
    )


# ---------------- pages ----------------
@app.route("/")
def index():
    with SessionLocal() as db:
        user = current_user(db)
        if not user or not get_credentials(user):
            return render_template("login.html")
        last_scan = (
            db.query(ScanSession)
            .filter(ScanSession.user_id == user.user_id)
            .order_by(ScanSession.scan_timestamp.desc())
            .first()
        )
        return render_template(
            "home.html", user_name=user.name, email=decrypt(user.email),
            max_emails=MAX_EMAILS, last_scan=last_scan, active="scan",
        )


@app.route("/scan", methods=["GET", "POST"])
@limiter.limit("5 per minute; 30 per hour", methods=["POST"])
def scan():
    # Scanning changes data, so it only runs from the form (POST) with a valid CSRF token
    if request.method == "GET":
        return redirect(url_for("index"))
    check_csrf()

    with SessionLocal() as db:
        user = current_user(db)
        creds = get_credentials(user)
        if not creds:
            return redirect(url_for("index"))

        # 1. Retrieve emails (UC2)
        try:
            gmail = build("gmail", "v1", http=AuthorizedHttp(creds, http=Http(timeout=GMAIL_TIMEOUT)))
            emails = fetch_latest_emails(gmail, max_results=MAX_EMAILS)
        except HttpError as e:
            log.warning("Gmail API error: %s", e)
            if e.resp.status == 401:
                # Token no longer accepted by Google (revoked or expired): sign in again
                return show_message(
                    t("expired_t"), t("expired_d"), url_for("login"), t("sign_in_again"),
                )
            return show_message(
                t("busy_t"), t("busy_d"), url_for("index"), t("back"), user.name,
            )
        except Exception:
            # No internet, DNS failure, proxy or timeout: show a friendly page, not a crash
            log.exception("Could not reach Gmail")
            return show_message(
                t("busy_t"), t("busy_d"), url_for("index"), t("back"), user.name,
            )

        # 2. Emails this user already analysed before (reuse instead of rescanning)
        ids = [e["id"] for e in emails]
        previous = {}
        rows = (
            db.query(EmailResult)
            .join(ScanSession)
            .filter(ScanSession.user_id == user.user_id, EmailResult.message_id.in_(ids))
            .order_by(EmailResult.result_id)
            .all()
        )
        for row in rows:
            previous[row.message_id] = row  # latest result wins

        scan_session = ScanSession(user_id=user.user_id)
        db.add(scan_session)
        db.flush()  # gives scan_session its session_id

        counts = {"Phishing": 0, "Suspicious": 0, "Legitimate": 0}
        for e in emails:
            old = previous.get(e["id"])
            received_at = e.get("received_at") or (old.email_received_at if old else None)
            # Results saved before SHAP was added only have LIME words: analyse them again
            if old and old.indicators and not any(
                i.explanation_method == "SHAP" for i in old.indicators
            ):
                old = None
            old_check = load_check(old.sender_check) if old else None
            if old:
                # Copy the earlier result into this session
                label, confidence = old.classification_label, old.confidence_score
                indicators = [
                    (decrypt(i.indicator_text), i.indicator_type, i.contribution_score,
                     i.explanation_method or "LIME")
                    for i in old.indicators
                ]
            else:
                # 3. Analyse (UC3): NLP -> Random Forest -> LIME + SHAP
                text = (e["subject"] + " " + e["body"])[:5000]
                try:
                    result = classify(text)
                    words = explain(text)
                except Exception:
                    log.exception("Could not analyse email %s, skipped", e["id"])
                    continue
                label, confidence = result["label"], result["confidence"]
                indicators = [
                    (w["word"], get_indicator_type(w["word"], w["weight"]), w["weight"],
                     w["method"])
                    for w in words
                ]

            # 4. Sender check (Q9): Gmail's own SPF/DKIM/DMARC result, read from the headers
            auth = e.get("auth") or old_check
            label, confidence, check = apply_sender_check(
                label, confidence, auth, already_raised=bool(old_check and old_check.get("raised")),
            )

            email_result = EmailResult(
                session_id=scan_session.session_id,
                message_id=e["id"],
                email_subject=encrypt(e["subject"]),
                email_sender=encrypt(e["sender"]),
                classification_label=label,
                confidence_score=confidence,
                caution_advice=get_caution_advice(label),
                email_received_at=received_at,
                sender_check=encrypt(json.dumps(check)) if check else None,
            )
            db.add(email_result)
            db.flush()
            for text_, type_, score, method in indicators:
                db.add(PhishingIndicator(
                    result_id=email_result.result_id,
                    indicator_text=encrypt(text_),
                    indicator_type=type_,
                    contribution_score=score,
                    explanation_method=method,
                ))
            counts[label] += 1

        scan_session.total_email_scanned = sum(counts.values())
        scan_session.total_phishing_detected = counts["Phishing"]
        scan_session.total_suspicious_detected = counts["Suspicious"]
        scan_session.total_legitimate_detected = counts["Legitimate"]
        db.commit()

        return redirect(url_for("results", session_id=scan_session.session_id))


# Gmail message IDs are short hexadecimal strings. Anything else is never put in a link.
GMAIL_ID = re.compile(r"[0-9a-fA-F]{8,40}")


def gmail_link(message_id, account_email):
    """Link that opens this exact email in Gmail, in the right Google account.
    #all/ also finds it after it was archived or moved to another folder."""
    if not message_id or not GMAIL_ID.fullmatch(message_id):
        return None
    return (
        "https://mail.google.com/mail/?authuser=" + quote(account_email or "", safe="")
        + "#all/" + message_id
    )


# ---------------- sender check (Q9): Gmail's SPF / DKIM / DMARC result ----------------
def apply_sender_check(label, confidence, auth, already_raised=False):
    """Rule added on top of the AI: if Gmail's DMARC check FAILED (the sender is faked),
    an email the AI rated Legitimate is raised one step, to Suspicious.
    A pass never lowers a verdict, because a scammer's own look-alike domain passes too.
    The AI's phishing probability is kept; only the label changes."""
    if not auth:
        return label, confidence, None
    check = {k: auth.get(k, "none") for k in ("spf", "dkim", "dmarc", "domain")}
    check["raised"] = already_raised
    if check["dmarc"] == "fail" and label == "Legitimate":
        label = "Suspicious"
        confidence = round(100 - confidence, 1)  # Suspicious stores the phishing probability
        check["raised"] = True
    return label, confidence, check


def load_check(saved):
    """The saved sender check (encrypted JSON), or None for rows saved before it existed."""
    if not saved:
        return None
    try:
        return json.loads(decrypt(saved))
    except (ValueError, TypeError):
        return None


def test_state(word):
    if word == "pass":
        return "ok"
    if word in ("fail", "softfail"):
        return "bad"
    return "none"


def sender_view(check):
    """What the results page shows for one email's sender check."""
    if not check:
        return None
    state = test_state(check.get("dmarc"))
    return {
        "state": state,
        "domain": check.get("domain") or "",
        "raised": bool(check.get("raised")),
        "tests": [
            {"name": name.upper(), "state": test_state(check.get(name)),
             "word": t("auth_" + test_state(check.get(name)))}
            for name in ("spf", "dkim", "dmarc")
        ],
    }


def scam_score(label, confidence):
    """Phishing score (0-100) from the saved label and confidence."""
    if confidence is None:
        return None
    return confidence if label in ("Phishing", "Suspicious") else 100 - confidence


# Legend ranges, built from the same cut-offs the model uses
SCAM_FROM = round(PHISHING_THRESHOLD * 100)      # 75
CAREFUL_FROM = round(SUSPICIOUS_THRESHOLD * 100)  # 45
LEGEND = [
    ("Phishing", f"{SCAM_FROM}–100%", "legend_scam"),
    ("Suspicious", f"{CAREFUL_FROM}–{SCAM_FROM - 1}%", "legend_care"),
    ("Legitimate", f"0–{CAREFUL_FROM - 1}%", "legend_safe"),
]


FILTERS = [
    ("all", "All", None),
    ("phishing", "Likely phishing", "Phishing"),
    ("suspicious", "Be careful", "Suspicious"),
    ("legitimate", "Looks safe", "Legitimate"),
]
LABEL_ORDER = {"Phishing": 0, "Suspicious": 1, "Legitimate": 2}


@app.route("/results/<int:session_id>")
def results(session_id):
    with SessionLocal() as db:
        user = current_user(db)
        if not user:
            return redirect(url_for("index"))

        scan_session = db.get(ScanSession, session_id)
        # Users may only see their own scans
        if not scan_session or scan_session.user_id != user.user_id:
            abort(404)

        show = request.args.get("show", "all")
        wanted = {key: label for key, _, label in FILTERS}
        if show not in wanted:
            show = "all"

        counts = {
            "Phishing": scan_session.total_phishing_detected,
            "Suspicious": scan_session.total_suspicious_detected,
            "Legitimate": scan_session.total_legitimate_detected,
        }
        filters = [
            (
                key,
                t("v_" + label) if label else t("filter_all"),
                counts[label] if label else scan_session.total_email_scanned,
            )
            for key, _, label in FILTERS
        ]

        account_email = decrypt(user.email)
        rows = []
        for r in sorted(scan_session.results,
                        key=lambda r: LABEL_ORDER.get(r.classification_label, 3)):
            if wanted[show] and r.classification_label != wanted[show]:
                continue
            name, address = parseaddr(decrypt(r.email_sender) or "")

            # Join LIME and SHAP: one line per word, showing which method found it
            signs = {}
            for i in r.indicators:
                word = decrypt(i.indicator_text)
                key = (word, i.contribution_score > 0)
                sign = signs.setdefault(key, {
                    "text": t("web_link") if word == "url" else word,
                    "type": INDICATOR_TYPES_MS.get(i.indicator_type, i.indicator_type)
                    if get_lang() == "ms" else i.indicator_type,
                    "score": 0.0,
                    "methods": set(),
                })
                sign["methods"].add(i.explanation_method or "LIME")
                if abs(i.contribution_score) > abs(sign["score"]):
                    sign["score"] = i.contribution_score
            for sign in signs.values():
                sign["methods"] = sorted(sign["methods"])  # ["LIME", "SHAP"]
                sign["both"] = len(sign["methods"]) == 2
            # Words both methods agree on come first, then the strongest
            indicators = sorted(
                signs.values(), key=lambda i: (not i["both"], -abs(i["score"])),
            )
            rows.append({
                "id": r.result_id,
                "sender_name": name or address or "Unknown sender",
                "sender_address": address if name else "",
                "subject": decrypt(r.email_subject) or "(no subject)",
                "label": r.classification_label,
                "confidence": r.confidence_score,
                "advice": ADVICE_MS.get(r.classification_label, r.caution_advice)
                if get_lang() == "ms" else r.caution_advice,
                # One number with one meaning on every row: how likely the email is phishing.
                # Saved confidence is the phishing probability for Phishing/Suspicious and
                # (100 - phishing probability) for Legitimate, so flip it back for safe emails.
                "scam_score": scam_score(r.classification_label, r.confidence_score),
                "received": r.email_received_at,
                "gmail_link": gmail_link(r.message_id, account_email),
                "check": sender_view(load_check(r.sender_check)),
                "scam_signs": [i for i in indicators if i["score"] > 0],
                "safe_signs": [i for i in indicators if i["score"] <= 0],
            })

        label = wanted[show]
        show_name = t("v_" + label) if label else t("filter_all")
        return render_template(
            "results.html", scan=scan_session, results=rows, filters=filters, legend=LEGEND,
            show=show, show_name=show_name, user_name=user.name, active="scan",
        )


@app.route("/history")
def history():
    with SessionLocal() as db:
        user = current_user(db)
        if not user:
            return redirect(url_for("index"))
        sessions = (
            db.query(ScanSession)
            .filter(ScanSession.user_id == user.user_id)
            .order_by(ScanSession.scan_timestamp.desc())
            .all()
        )
        return render_template(
            "history.html", sessions=sessions, user_name=user.name, active="history",
        )


@app.route("/language/<code>")
def set_language(code):
    """Switch the interface between English and Bahasa Melayu."""
    if code in LANGUAGES:
        session["lang"] = code
    back = request.referrer or ""
    # only go back to a page on this site
    if back.startswith(request.host_url):
        return redirect(back)
    return redirect(url_for("index"))


@app.route("/theme/<mode>")
def set_theme(mode):
    """Switch between light and dark mode. The switch normally does this in the browser
    without reloading; this route is the fallback when JavaScript is off."""
    back = request.referrer or ""
    # only go back to a page on this site
    response = redirect(back if back.startswith(request.host_url) else url_for("index"))
    if mode in THEMES:
        response.set_cookie(
            "theme", mode, max_age=THEME_COOKIE_DAYS * 24 * 3600,
            samesite="Lax", secure=HTTPS, httponly=False,
        )
    return response


# ---------------- login / logout (UC1) ----------------
@app.route("/login")
@limiter.limit("10 per minute", key_func=get_remote_address)
def login():
    flow = make_flow()
    auth_url, state = flow.authorization_url(
        access_type="online",  # no refresh token; leaving this out means "offline" in this library
        include_granted_scopes="true",
    )
    session["state"] = state
    session["code_verifier"] = flow.code_verifier
    return redirect(auth_url)


@app.route("/callback")
@limiter.limit("10 per minute", key_func=get_remote_address)
def callback():
    if request.args.get("error"):
        return show_message(t("perm_t"), t("perm_d"), url_for("login"), t("try_again"))

    state = session.pop("state", None)
    code_verifier = session.pop("code_verifier", None)
    # This browser must have started the sign-in itself (blocks login CSRF)
    if not state or not code_verifier or request.args.get("state") != state:
        return show_message(
            t("expired_t"), t("expired_d"), url_for("login"), t("sign_in_again"),
        )

    flow = make_flow(state=state)
    flow.code_verifier = code_verifier

    # Check the user actually allowed Gmail access
    granted = request.args.get("scope", "").split()
    if GMAIL_SCOPE not in granted:
        return show_message(t("perm_t"), t("perm_d"), url_for("login"), t("try_again"))

    try:
        flow.fetch_token(authorization_response=request.url)
    except OAuth2Error as e:
        log.warning("Token exchange failed: %s", e)
        return show_message(
            t("expired_t"), t("expired_d"), url_for("login"), t("sign_in_again"),
        )
    creds = flow.credentials

    # Verify the ID token from Google and read the user's profile
    try:
        info = id_token.verify_oauth2_token(
            creds.id_token, google_requests.Request(), creds.client_id,
            clock_skew_in_seconds=10,
        )
    except ValueError as e:
        log.warning("ID token verification failed: %s", e)
        return show_message(t("failed_t"), t("failed_d"), url_for("login"), t("try_again"))

    expiry = creds.expiry.replace(tzinfo=timezone.utc) if creds.expiry else None
    signed_in_at = datetime.now(timezone.utc)

    with SessionLocal() as db:
        user = db.get(User, info["sub"])
        if not user:
            user = User(user_id=info["sub"])
            db.add(user)
        user.email = encrypt(info.get("email", ""))
        user.name = info.get("name", "")
        user.access_token = encrypt(creds.token)
        user.token_expiry = expiry
        user.session_created_at = signed_in_at
        db.commit()

    # New session after sign-in (blocks session fixation); end_old_sessions() times it out
    clear_session_keep_language()
    session.permanent = True
    session["user_id"] = info["sub"]
    session["login_at"] = signed_in_at.timestamp()
    session["last_seen"] = signed_in_at.timestamp()
    return redirect(url_for("index"))


@app.route("/logout", methods=["GET", "POST"])
def logout():
    # Signing out changes data, so it only runs from the form (POST) with a valid CSRF token
    if request.method == "GET":
        return redirect(url_for("index"))
    check_csrf()
    with SessionLocal() as db:
        user = current_user(db)
        if user:
            forget_gmail_token(db, user)
    clear_session_keep_language()
    return redirect(url_for("index"))


if __name__ == "__main__":
    # Only for running on your laptop. On the server, Gunicorn runs the app instead.
    app.run(host="localhost", port=5000, debug=DEBUG)
