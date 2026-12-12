"""Chapter 4: test the ORIGINAL model and the RETRAINED model on exactly the same emails.

Run from the project folder:  python ml/evaluate.py
Result: reports/evaluation.txt

Test sets (no model was trained on them):
1. Kaggle test set        - the same 20% split as train.py and retrain.py
2. Modern phishing        - the same 20% of Nazario + phishing_pot + own spam that retrain.py kept aside
3. Your own Inbox         - the same 20% that retrain.py kept aside, minus the first 494 emails
                            (collected on 4 Nov, which the original model may have trained on)
4. Friends' phishing      - the scam emails your friends sent (data/malaysian_phishing/*.eml or *.txt)
"""
import email
import html
import mailbox
import re
from email import policy
from pathlib import Path

import joblib
import pandas as pd
from nltk.corpus import stopwords
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import train_test_split

from preprocess import clean_text
from predict import PHISHING_THRESHOLD, SUSPICIOUS_THRESHOLD

DATA = Path("data")
MODELS = {
    "Original": Path("models/mailshield_model_before_retrain.joblib"),
    "Retrained": Path("models/mailshield_model.joblib"),
}
REPORT_PATH = Path("reports/evaluation.txt")
OLD_INBOX_ROWS = 494     # rows of modern_emails.csv collected before 7 Nov
MAX_BODY_CHARS = 100_000
APP_TEXT_LIMIT = 5000
SEED = 42

# Same cleaning rules as retrain.py, so the test emails match the training emails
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
    raw = HIDDEN_BLOCKS.sub(" ", raw[:MAX_BODY_CHARS])
    return html.unescape(TAGS.sub(" ", raw))


def looks_english(raw):
    words = re.findall(r"[a-z]+", raw.lower())
    if len(words) < 5:
        return False
    return sum(w in ENGLISH for w in words) / len(words) >= 0.15


def message_text(msg):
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
    return " ".join(f"{subject} {body}".split())[:APP_TEXT_LIMIT]


def read_eml(path):
    with open(path, "rb") as f:
        return message_text(email.message_from_binary_file(f, policy=policy.default))


def phishing_table(rows, source):
    raw = [EMAIL_ADDRESS.sub(" ", r) for r in rows]
    kept = [r for r in raw if looks_english(r)]
    df = pd.DataFrame({"clean": [remove_fingerprints(clean_text(r)) for r in kept]})
    df["label"], df["source"] = 1, source
    return df[df["clean"].str.split().str.len() >= 5].drop_duplicates("clean")


# ---------------- Rebuild the exact test sets retrain.py kept aside ----------------
print("Loading test sets...")
kaggle = pd.read_csv(DATA / "phishing_email.csv")
kaggle["clean"] = kaggle["text_combined"].apply(clean_text).apply(remove_fingerprints)
_, k_test = train_test_split(kaggle, test_size=0.2, random_state=SEED, stratify=kaggle["label"])

nazario_rows = []
for path in sorted((DATA / "nazario").glob("*")):
    for msg in mailbox.mbox(str(path), factory=lambda f: email.message_from_binary_file(f, policy=policy.default)):
        try:
            nazario_rows.append(message_text(msg))
        except Exception:
            continue
pot_rows = []
for path in (DATA / "phishing_pot-main").rglob("*.eml"):
    try:
        pot_rows.append(read_eml(path))
    except Exception:
        continue

own = pd.read_csv(DATA / "modern_emails.csv")
own["clean"] = own["text_combined"].apply(clean_text).apply(remove_fingerprints)
own = own[own["clean"].str.split().str.len() >= 3]

modern_phish = pd.concat([
    phishing_table(nazario_rows, "Nazario"),
    phishing_table(pot_rows, "phishing_pot"),
    own[own["label"] == 1],
]).drop_duplicates("clean")
_, mp_test = train_test_split(modern_phish, test_size=0.2, random_state=SEED)
_, ol_test = train_test_split(own[own["label"] == 0], test_size=0.2, random_state=SEED)
ol_test = ol_test[ol_test.index >= OLD_INBOX_ROWS]  # only emails neither model has seen

# Phishing emails from friends: .eml files, or .txt files (first line = subject)
my_files = sorted((DATA / "malaysian_phishing").glob("*.eml")) + sorted((DATA / "malaysian_phishing").glob("*.txt"))
my_rows = []
for path in my_files:
    try:
        raw = read_eml(path) if path.suffix == ".eml" else path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        continue
    my_rows.append({"file": path.name, "clean": remove_fingerprints(clean_text(EMAIL_ADDRESS.sub(" ", raw))),
                    "label": 1, "english": looks_english(raw)})
malaysian = pd.DataFrame(my_rows, columns=["file", "clean", "label", "english"]).drop_duplicates("clean")

# ---------------- Score both models ----------------
models = {name: joblib.load(path) for name, path in MODELS.items() if path.exists()}
lines = []


def say(text=""):
    print(text)
    lines.append(text)


def groups(m, texts):
    p = m.predict_proba(list(texts))[:, 1]
    g = pd.cut(p, [-1, SUSPICIOUS_THRESHOLD, PHISHING_THRESHOLD, 2], right=False,
               labels=["Looks safe", "Be careful", "Likely phishing"])
    return p, pd.Series(g)


totals = {name: [0, 0] for name in models}  # model -> [correct, emails], over all test sets


def score(correct, total):
    return f"{correct}/{total}".rjust(13) + f" {correct / total * 100:6.1f}%"


def row(name, data, wanted):
    say(f"\n{name} ({len(data)} emails, should be: {wanted})")
    say(f"  {'Model':<10} {'Correct':>21} {'Likely phishing':>16} {'Be careful':>11} {'Looks safe':>11}")
    for model_name, m in models.items():
        if data.empty:
            continue
        _, g = groups(m, data["clean"])
        counts = g.value_counts()
        correct = int((m.predict(data["clean"]) == data["label"]).sum())
        totals[model_name][0] += correct
        totals[model_name][1] += len(data)
        say(f"  {model_name:<10} {score(correct, len(data))} {counts.get('Likely phishing', 0):>16} "
            f"{counts.get('Be careful', 0):>11} {counts.get('Looks safe', 0):>11}")


say("EVALUATION: both models on exactly the same unseen emails")
say("Correct = the model's own yes/no answer matches the true label (phishing when the score is above 0.5).")
say(f"The app's labels use other cut-offs: Be careful from {SUSPICIOUS_THRESHOLD}, "
    f"Likely phishing from {PHISHING_THRESHOLD}.")
row("1. Kaggle test set (old emails)", k_test, "both classes")
# Only this set has both classes, so only here do per-class scores mean something
say(f"\n  {'Model':<10} {'Class':<11} {'Precision':>9} {'Recall':>7} {'F1-score':>9} {'Emails':>7}")
for model_name, m in models.items():
    scores = precision_recall_fscore_support(k_test["label"], m.predict(k_test["clean"]), labels=[0, 1])
    for class_name, precision, recall, f1, emails in zip(("Legitimate", "Phishing"), *scores):
        say(f"  {model_name:<10} {class_name:<11} {precision:>9.3f} {recall:>7.3f} {f1:>9.3f} {emails:>7}")
row("2. Modern phishing (Nazario + phishing_pot + own spam)", mp_test, "Likely phishing")
row("3. Your own Inbox (modern legitimate)", ol_test, "Looks safe")
row("4. Friends' phishing emails", malaysian, "Likely phishing")

say("\nTOTAL (all four test sets together)")
for model_name, (correct, total) in totals.items():
    say(f"  {model_name:<10} {score(correct, total)}")

if not malaysian.empty:
    say("\nFriends' phishing emails, one by one (phishing score 0-1 and the app's label):")
    scores = {name: groups(m, malaysian["clean"]) for name, m in models.items()}
    for i, r in malaysian.reset_index(drop=True).iterrows():
        parts = [f"{name}: {scores[name][0][i]:.2f} {scores[name][1][i]}" for name in models]
        language = "" if r["english"] else "  (mostly not English)"
        say(f"  {r['file']:<32} " + " | ".join(parts) + language)

REPORT_PATH.parent.mkdir(exist_ok=True)
REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"\nSaved to {REPORT_PATH}")
