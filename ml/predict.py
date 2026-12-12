from pathlib import Path
import joblib

from preprocess import clean_text

# Load the trained model once
MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "mailshield_model.joblib"
model = joblib.load(MODEL_PATH)

# One email at a time is faster on 1 CPU core than spreading tiny jobs
# over all cores (LIME and SHAP call the model hundreds of times per email)
model.named_steps["rf"].set_params(n_jobs=1)

# Thresholds for the 3 classes
PHISHING_THRESHOLD = 0.75
SUSPICIOUS_THRESHOLD = 0.45


def classify(text):
    """Return label, phishing score and confidence for one email."""
    cleaned = clean_text(text)

    # Share of the 100 trees that voted "phishing" (0.0 to 1.0)
    phishing_score = float(model.predict_proba([cleaned])[0][1])

    if phishing_score >= PHISHING_THRESHOLD:
        label = "Phishing"
        confidence = phishing_score
    elif phishing_score >= SUSPICIOUS_THRESHOLD:
        label = "Suspicious"
        confidence = phishing_score
    else:
        label = "Legitimate"
        confidence = 1 - phishing_score

    return {
        "label": label,
        "phishing_score": round(phishing_score, 3),
        "confidence": round(confidence * 100, 1),
    }


if __name__ == "__main__":
    tests = {
        "Maybank scam": "Dear Customer, your Maybank2u account has been suspended due to unusual activity. Click here to verify your account immediately: http://maybank2u-secure-login.com/verify. Failure to verify within 24 hours will result in permanent closure.",
        "FYP meeting": "Hi Sam, just a reminder that our FYP meeting with Dr Lee is moved to Thursday 3pm at the faculty meeting room. Please bring your draft chapter 4. Thanks, Danial",
        "Shopee order": "Your Shopee order 2411045ABC has been shipped. Track your parcel in the Shopee app. Estimated delivery 6 Nov.",
        "Prize scam": "Congratulations! You have been selected to receive a RM500 gift voucher. Reply with your name and phone number to claim before Friday.",
        "UMPSA library": "UMPSA Library: The book you borrowed is due on 10 November 2026. Please return or renew online to avoid fines.",
    }
    for name, email in tests.items():
        print(f"{name:15} -> {classify(email)}")