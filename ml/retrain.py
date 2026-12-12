"""Retrain MailShield with modern emails, balanced so the model learns scams, not dates.

Run from the project folder:  python ml/retrain.py

Data used (all inside data/, which git ignores):
- data/phishing_email.csv          Kaggle (Alam 2024): old legitimate + old phishing
- data/nazario/*.txt               Nazario phishing corpus 2023-2025 (mbox files)
- data/phishing_pot-main/**/*.eml  phishing_pot: real phishing caught by honeypots
- data/modern_emails.csv           your own Gmail: INBOX = legitimate, SPAM = phishing

Why balanced: there are thousands of modern phishing emails but only hundreds of
modern legitimate ones. Adding them all would teach "modern = scam". So modern
phishing is capped and modern legitimate emails are repeated, until both sides
of the modern era are about the same size.
"""
import email
import html
import mailbox
import re
import time
from email import policy
from pathlib import Path

import joblib
import pandas as pd
from nltk.corpus import stopwords
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from preprocess import clean_text
from predict import PHISHING_THRESHOLD, SUSPICIOUS_THRESHOLD

DATA = Path("data")
MODEL_PATH = Path("models/mailshield_model.joblib")
BACKUP_PATH = Path("models/mailshield_model_before_retrain.joblib")
REPORT_PATH = Path("reports/retrain_results.txt")

MODERN_PHISHING_CAP = 3000   # most modern phishing emails used for training
MAX_BODY_CHARS = 100_000     # read at most this much of each email part
APP_TEXT_LIMIT = 5000        # the app only classifies the first 5,000 characters
SEED = 42

# Words that only show WHERE an email came from, not whether it is a scam.
# phishing_pot replaces addresses with "phishing@pot"; Nazario's mailbox is
# jose@monkey.org. Add the names of anyone whose own mailbox you train on.
FINGERPRINTS = {
    "jose", "monkey", "pot", "phishing",
}
EMAIL_ADDRESS = re.compile(r"\S+@\S+")
HIDDEN_BLOCKS = re.compile(r"<(script|style|head)\b.*?</\1\s*>", re.S | re.I)
TAGS = re.compile(r"<[^>]+>")
ENGLISH = set(stopwords.words("english"))


def remove_fingerprints(text):
    return " ".join(w for w in str(text).split() if w not in FINGERPRINTS)


def html_to_text(raw):
    """HTML email -> readable words (fast, no BeautifulSoup needed for 15,000 emails)."""
    raw = HIDDEN_BLOCKS.sub(" ", raw[:MAX_BODY_CHARS])
    return html.unescape(TAGS.sub(" ", raw))


def looks_english(raw):
    """phishing_pot has many Portuguese and Spanish emails; the model reads English.
    Keep an email only if at least 15% of its words are common English words."""
    words = re.findall(r"[a-z]+", raw.lower())
    if len(words) < 5:
        return False
    return sum(w in ENGLISH for w in words) / len(words) >= 0.15


def message_text(msg):
    """Subject + body of one email (plain text preferred, HTML as fallback)."""
    plain, html_parts = [], []
    for part in msg.walk():
        if part.is_multipart() or part.get_content_disposition() == "attachment":
            continue
        kind = part.get_content_type()
        if kind not in ("text/plain", "text/html"):
            continue
        try:
            payload = part.get_payload(decode=True) or b""
            text = payload[:MAX_BODY_CHARS].decode(
                part.get_content_charset() or "utf-8", errors="replace")
        except (LookupError, ValueError):
            continue
        (plain if kind == "text/plain" else html_parts).append(text)
    body = "\n".join(plain) if plain else html_to_text("\n".join(html_parts))
    subject = str(msg.get("subject", "") or "")
    text = " ".join(f"{subject} {body}".split())  # tidy spaces
    return text[:APP_TEXT_LIMIT]  # same amount of text the app looks at


def load_phishing_folder(rows, source):
    """Clean the raw emails of one source into a table (label 1 = phishing)."""
    raw = [EMAIL_ADDRESS.sub(" ", r) for r in rows]
    kept = [r for r in raw if looks_english(r)]
    df = pd.DataFrame({"clean": [remove_fingerprints(clean_text(r)) for r in kept]})
    df["label"], df["source"] = 1, source
    df = df[df["clean"].str.split().str.len() >= 5].drop_duplicates("clean")
    print(f"  {source}: {len(rows)} read, {len(kept)} English, {len(df)} kept after cleaning")
    return df


# ---------------- 1. Load every source ----------------
print("Loading data...")
kaggle = pd.read_csv(DATA / "phishing_email.csv")
kaggle["clean"] = kaggle["text_combined"].apply(clean_text).apply(remove_fingerprints)
kaggle["source"] = "Kaggle"
print(f"  Kaggle: {len(kaggle)} emails")

nazario_rows = []
for path in sorted((DATA / "nazario").glob("*")):
    for msg in mailbox.mbox(str(path), factory=lambda f: email.message_from_binary_file(f, policy=policy.default)):
        try:
            nazario_rows.append(message_text(msg))
        except Exception:
            continue
nazario = load_phishing_folder(nazario_rows, "Nazario 2023-2025")

pot_rows = []
pot_files = list((DATA / "phishing_pot-main").rglob("*.eml"))
start = time.time()
for n, path in enumerate(pot_files, 1):
    try:
        with open(path, "rb") as f:
            pot_rows.append(message_text(email.message_from_binary_file(f, policy=policy.default)))
    except Exception:
        continue
    if n % 1000 == 0:
        print(f"    phishing_pot: {n}/{len(pot_files)} files read ({time.time() - start:.0f}s)")
pot = load_phishing_folder(pot_rows, "phishing_pot")

own = pd.read_csv(DATA / "modern_emails.csv")
own["clean"] = own["text_combined"].apply(clean_text).apply(remove_fingerprints)
own["source"] = own["source"].map({"INBOX": "Own Inbox", "SPAM": "Own Spam"})
own = own[own["clean"].str.split().str.len() >= 3]
print(f"  Own Gmail: {(own['label'] == 0).sum()} inbox (legitimate), {(own['label'] == 1).sum()} spam")

# ---------------- 2. Split each source 80/20 (test parts are never trained on) ----------------
k_train, k_test = train_test_split(kaggle, test_size=0.2, random_state=SEED, stratify=kaggle["label"])
modern_phish = pd.concat([nazario, pot, own[own["label"] == 1]]).drop_duplicates("clean")
mp_train, mp_test = train_test_split(modern_phish, test_size=0.2, random_state=SEED)
own_legit = own[own["label"] == 0]
ol_train, ol_test = train_test_split(own_legit, test_size=0.2, random_state=SEED)

# ---------------- 3. Balance the modern part ----------------
mp_train = mp_train.sample(min(MODERN_PHISHING_CAP, len(mp_train)), random_state=SEED)
repeat = max(1, round(len(mp_train) / max(1, len(ol_train))))
train = pd.concat([k_train, mp_train] + [ol_train] * repeat).sample(frac=1, random_state=SEED)
print(f"\nTraining rows: {len(train)}  (Kaggle {len(k_train)}, modern phishing {len(mp_train)}, "
      f"own inbox {len(ol_train)} x{repeat})")

# ---------------- 4. Score the OLD model first (for before/after) ----------------
old_model = joblib.load(MODEL_PATH) if MODEL_PATH.exists() else None

model = Pipeline([
    ("tfidf", TfidfVectorizer(max_features=5000, min_df=2)),
    ("rf", RandomForestClassifier(n_estimators=100, n_jobs=-1, random_state=SEED)),
])
print("Training... (a few minutes)")
model.fit(train["clean"], train["label"])

lines = []


def say(text=""):
    print(text)
    lines.append(text)


def app_labels(m, texts):
    """Same 3 groups the app shows, using the app's thresholds."""
    p = m.predict_proba(list(texts))[:, 1]
    return pd.Series(pd.cut(p, [-1, SUSPICIOUS_THRESHOLD, PHISHING_THRESHOLD, 2],
                            right=False, labels=["Looks safe", "Be careful", "Likely phishing"]))


def compare(name, data, wanted):
    say(f"\n=== {name} ({len(data)} emails) ===")
    for label, m in (("Before", old_model), ("After ", model)):
        if m is None:
            continue
        groups = app_labels(m, data["clean"]).value_counts()
        right = (m.predict(data["clean"]) == data["label"]).mean() * 100
        say(f"  {label}: {right:5.1f}% correct | "
            + " | ".join(f"{g}: {groups.get(g, 0)}" for g in ("Likely phishing", "Be careful", "Looks safe"))
            + f"   (should be: {wanted})")


say("RESULTS (test emails the model never saw)")
compare("Kaggle test set (old emails, 2000s)", k_test, "both classes")
compare("Modern phishing (Nazario + phishing_pot + own spam)", mp_test, "Likely phishing")
compare("Your own Inbox (modern legitimate)", ol_test, "Looks safe")

pred = model.predict(k_test["clean"])
say("\nNew model, Kaggle test set in detail:")
say(f"Accuracy: {accuracy_score(k_test['label'], pred):.4f}")
say(classification_report(k_test["label"], pred, target_names=["Legitimate", "Phishing"], digits=4))
say("Confusion matrix:\n" + str(confusion_matrix(k_test["label"], pred)))

# ---------------- 5. Save (old model kept as a backup) ----------------
REPORT_PATH.parent.mkdir(exist_ok=True)
REPORT_PATH.write_text("\n".join(lines) + "\n")
if old_model is not None and not BACKUP_PATH.exists():
    MODEL_PATH.replace(BACKUP_PATH)
    print(f"\nOld model backed up to {BACKUP_PATH}")
joblib.dump(model, MODEL_PATH, compress=3)
print(f"New model saved to {MODEL_PATH}")
print(f"Results saved to {REPORT_PATH}")
