import pandas as pd

# 1. Load the dataset
df = pd.read_csv("data/phishing_email.csv")

# 2. How big is it?
print("Rows and columns:", df.shape)

# 3. Show the first 5 rows
print(df.head())

# 4. How many phishing vs legitimate?
print(df["label"].value_counts())

# 5. Show one full phishing email
print("\nPhishing example:")
print(df[df["label"] == 1]["text_combined"].iloc[0])

# 6. Show one full legitimate email
print("\nLegitimate example:")
print(df[df["label"] == 0]["text_combined"].iloc[0])