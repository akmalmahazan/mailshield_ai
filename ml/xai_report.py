"""Chapter 4: compare LIME and SHAP on test emails and draw the SHAP chart.

Run from the project folder:  python ml/xai_report.py
Results go into the reports folder:
- xai_comparison.csv   one row per email (LIME words, SHAP words, times, agreement)
- xai_summary.txt      the numbers for your Chapter 4 table
- shap_top_words.png   which words push the model the most (SHAP, across all emails)
"""
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # save charts to files, no window
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.model_selection import train_test_split

from explain import explain_lime, explain_shap, shap_explainer
from predict import model
from preprocess import clean_text

EMAILS_PER_CLASS = 50   # 50 phishing + 50 legitimate test emails
TOP_WORDS = 6           # same number of words the app shows
OUT = Path("reports")
OUT.mkdir(exist_ok=True)

# 1. Same 80/20 split as train.py, so these are emails the model never saw
df = pd.read_csv("data/phishing_email.csv")
_, test = train_test_split(df, test_size=0.2, random_state=42, stratify=df["label"])
sample = pd.concat([
    test[test["label"] == 1].sample(EMAILS_PER_CLASS, random_state=1),
    test[test["label"] == 0].sample(EMAILS_PER_CLASS, random_state=1),
])

rows, global_shap = [], {}
print(f"Explaining {len(sample)} test emails with LIME and SHAP...")
for n, (text, label) in enumerate(zip(sample["text_combined"], sample["label"]), 1):
    cleaned = clean_text(text)
    if not cleaned:
        continue

    start = time.time()
    lime_words = explain_lime(text, TOP_WORDS)
    lime_time = time.time() - start

    start = time.time()
    shap_words = explain_shap(text, TOP_WORDS)
    shap_time = time.time() - start

    # SHAP check: base value + all word scores should equal the model's score
    full = shap_explainer([cleaned], max_evals=300, silent=True)
    shap_total = float(full.base_values[0] + full.values[0].sum())
    model_score = float(model.predict_proba([cleaned])[0][1])
    for token, score in zip(full.data[0], full.values[0]):
        word = token.strip()
        if word:
            global_shap.setdefault(word, []).append(float(score))

    lime_set = {w["word"] for w in lime_words}
    shap_set = {w["word"] for w in shap_words}
    shared = lime_set & shap_set
    lime_sign = {w["word"]: w["weight"] > 0 for w in lime_words}
    shap_sign = {w["word"]: w["weight"] > 0 for w in shap_words}
    same_direction = sum(lime_sign[w] == shap_sign[w] for w in shared)

    rows.append({
        "true_label": "Phishing" if label == 1 else "Legitimate",
        "phishing_score": round(model_score, 3),
        "lime_words": ", ".join(f"{w['word']} ({w['weight']:+.3f})" for w in lime_words),
        "shap_words": ", ".join(f"{w['word']} ({w['weight']:+.3f})" for w in shap_words),
        "shared_words": len(shared),
        "overlap": round(len(shared) / len(lime_set | shap_set), 3) if lime_set | shap_set else 0,
        "same_top_word": bool(lime_words and shap_words and lime_words[0]["word"] == shap_words[0]["word"]),
        "same_direction": round(same_direction / len(shared), 3) if shared else None,
        "shap_sum_error": round(abs(shap_total - model_score), 6),
        "lime_seconds": round(lime_time, 3),
        "shap_seconds": round(shap_time, 3),
    })
    if n % 10 == 0:
        print(f"  {n}/{len(sample)} done")

results = pd.DataFrame(rows)
results.to_csv(OUT / "xai_comparison.csv", index=False)

# 2. Summary numbers for the Chapter 4 table
summary = "\n".join([
    f"Test emails explained:                {len(results)}",
    f"Average LIME time per email:          {results['lime_seconds'].mean():.2f} s",
    f"Average SHAP time per email:          {results['shap_seconds'].mean():.2f} s",
    f"Same strongest word (LIME vs SHAP):   {results['same_top_word'].mean() * 100:.1f} %",
    f"{f'Average shared words in top {TOP_WORDS}:':<38}{results['shared_words'].mean():.1f}",
    f"Average overlap (Jaccard):            {results['overlap'].mean():.3f}",
    f"Shared words, same direction:         {results['same_direction'].dropna().mean() * 100:.1f} %",
    f"SHAP additivity, largest error:       {results['shap_sum_error'].max():.6f}",
])
(OUT / "xai_summary.txt").write_text(summary + "\n")
print("\n" + summary)

# 3. SHAP chart: average effect of the words seen in at least 5 emails
average = {
    word: sum(scores) / len(scores)
    for word, scores in global_shap.items() if len(scores) >= 5
}
top = sorted(average.items(), key=lambda item: abs(item[1]), reverse=True)[:15][::-1]
words = ["web link" if w == "url" else w for w, _ in top]
values = [v for _, v in top]
colors = ["#C62828" if v > 0 else "#2E7D32" for v in values]

fig, ax = plt.subplots(figsize=(8, 6))
ax.barh(words, values, color=colors)
ax.axvline(0, color="#444444", linewidth=0.8)
ax.set_xlabel("Average SHAP value (red = towards phishing, green = towards legitimate)")
ax.set_title(f"Words with the strongest average effect ({len(results)} test emails)")
fig.tight_layout()
fig.savefig(OUT / "shap_top_words.png", dpi=200)
print(f"\nSaved: {OUT / 'xai_comparison.csv'}, {OUT / 'xai_summary.txt'}, {OUT / 'shap_top_words.png'}")