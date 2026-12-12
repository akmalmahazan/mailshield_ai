import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

from preprocess import clean_text

# 1. Load the dataset
print("Loading dataset...")
df = pd.read_csv("data/phishing_email.csv")

# 2. Clean every email with the same function the app will use
print("Cleaning text...")
df["clean"] = df["text_combined"].apply(clean_text)

# 3. Split: 80% train, 20% test
X_train, X_test, y_train, y_test = train_test_split(
    df["clean"], df["label"],
    test_size=0.2, random_state=42, stratify=df["label"]
)
print("Train size:", len(X_train), "| Test size:", len(X_test))

# 4. Build the model: TF-IDF -> Random Forest
model = Pipeline([
    ("tfidf", TfidfVectorizer(max_features=5000, min_df=2)),
    ("rf", RandomForestClassifier(n_estimators=100, n_jobs=-1, random_state=42)),
])

# 5. Train
print("Training... (this takes a few minutes)")
model.fit(X_train, y_train)

# 6. Test on the 20% the model has never seen
y_pred = model.predict(X_test)
print("\nAccuracy:", round(accuracy_score(y_test, y_pred), 4))
print(classification_report(y_test, y_pred, target_names=["Legitimate", "Phishing"], digits=4))
print("Confusion matrix:")
print(confusion_matrix(y_test, y_pred))

# 7. Save the trained model
joblib.dump(model, "models/mailshield_model.joblib", compress=3)
print("\nModel saved to models/mailshield_model.joblib")