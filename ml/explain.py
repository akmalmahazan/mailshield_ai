"""Explainable AI: which words pushed the model towards phishing or legitimate.

Two methods are used on every email:
- LIME: changes the email many times and fits a simple model around it.
- SHAP: shares the phishing score fairly between the words (Shapley values),
  so base value + all word scores = the model's phishing score.
Words found by both methods are the strongest signs."""
import shap
from lime.lime_text import LimeTextExplainer

from preprocess import clean_text
from predict import model

lime_explainer = LimeTextExplainer(class_names=["Legitimate", "Phishing"])


def phishing_probability(texts):
    """Phishing score (0.0 to 1.0) for a list of cleaned emails."""
    return model.predict_proba(list(texts))[:, 1]


# SHAP treats each word of the email as a "player" and hides words to see
# how the phishing score changes. Words are split on spaces, same as TF-IDF.
shap_explainer = shap.Explainer(phishing_probability, shap.maskers.Text(r"\s+"))


def _top(word_scores, num_words, method):
    """Keep the strongest words and put them in the format the app uses."""
    strongest = sorted(word_scores.items(), key=lambda item: -abs(item[1]))[:num_words]
    return [
        {
            "word": word,
            "weight": round(float(score), 4),
            "direction": "phishing" if score > 0 else "legitimate",
            "method": method,
        }
        for word, score in strongest
        if round(float(score), 4) != 0
    ]


def explain_lime(text, num_words=6):
    """LIME: the words that pushed the model towards phishing or legitimate."""
    cleaned = clean_text(text)
    if not cleaned:
        return []
    result = lime_explainer.explain_instance(
        cleaned,
        model.predict_proba,
        num_features=num_words,
        num_samples=1000,
    )
    return _top(dict(result.as_list()), num_words, "LIME")


def explain_shap(text, num_words=6, max_evals=300):
    """SHAP: each word's share of the phishing score."""
    cleaned = clean_text(text)
    if not cleaned:
        return []
    values = shap_explainer([cleaned], max_evals=max_evals, silent=True)
    scores = {}
    for token, score in zip(values.data[0], values.values[0]):
        word = token.strip()
        if word:
            scores[word] = scores.get(word, 0.0) + float(score)  # same word twice = add up
    return _top(scores, num_words, "SHAP")


def explain(text, num_words=6):
    """Both methods together (LIME first, then SHAP)."""
    return explain_lime(text, num_words) + explain_shap(text, num_words)


if __name__ == "__main__":
    import time

    email = (
        "Dear Customer, your Maybank2u account has been suspended due to "
        "unusual activity. Click here to verify your account immediately: "
        "http://maybank2u-secure-login.com/verify. Failure to verify within "
        "24 hours will result in permanent closure."
    )
    for name, fn in (("LIME", explain_lime), ("SHAP", explain_shap)):
        start = time.time()
        words = fn(email)
        print(f"\n{name} ({time.time() - start:.2f}s)")
        for item in words:
            print(f"  {item['word']:12} {item['weight']:+.4f}  {item['direction']}")