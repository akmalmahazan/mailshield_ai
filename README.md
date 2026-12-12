# MailShield AI

Explainable AI-based phishing email detection for Gmail.
Final Year Project (PSM), BSc Computer Science (Computer Systems & Networking), UMPSA.

**Author:** Akmal Arif

## What it does

- Signs in with Google (read-only Gmail access, it can never send, delete or change emails)
- Scans the 20 newest emails in the inbox
- Classifies each email as **Likely phishing**, **Be careful** or **Looks safe** using a Random Forest model
- Explains every decision with LIME and SHAP, showing the words that pushed the email towards phishing or safe
- Raises a "safe" email to **Be careful** when Gmail's own DMARC check says the sender is faked
- Gives clear advice on what to do next, including the NSRC 997 hotline for scam victims in Malaysia
- Saves scan history in PostgreSQL, with personal data encrypted (Fernet)
- Interface in English and Bahasa Melayu

## Tech stack

| Part | Tools |
|---|---|
| Web app | Python, Flask, Jinja2 |
| Sign-in & email | Google OAuth 2.0, Gmail API |
| AI model | scikit-learn (TF-IDF + Random Forest) |
| Explanation | LIME, SHAP |
| Database | PostgreSQL, SQLAlchemy, Fernet encryption |

## Running it locally

1. Create and activate a virtual environment, then install packages:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python -m nltk.downloader stopwords
   ```
2. Create a PostgreSQL database `mailshield` and a user `mailshield_app`.
3. Put your Google OAuth `client_secret.json` in the project folder.
4. Create a `.env` file with these keys (values not shown here):
   ```
   FLASK_SECRET_KEY=
   DATABASE_URL=
   FERNET_KEY=
   OAUTHLIB_INSECURE_TRANSPORT=1
   OAUTHLIB_RELAX_TOKEN_SCOPE=1
   ```
5. Train the model (creates `models/mailshield_model.joblib`). The datasets go in `data/`, which is
   not in this repository; `ml/retrain.py` lists the files it needs at the top:
   ```
   python ml/retrain.py
   ```
6. Start the app and open http://localhost:5000:
   ```
   python app.py
   ```

> The app is in Google's Testing mode, so only registered test users can sign in.

## Tests

```
python -m unittest discover tests
```

`python ml/evaluate.py` compares the original and retrained models and writes `reports/evaluation.txt`.

## Running it on a server

Set `HTTPS=1` in `.env`, plus `BEHIND_PROXY=1` when Nginx sits in front. Leave out `FLASK_DEBUG` and
`OAUTHLIB_INSECURE_TRANSPORT`.

Start Gunicorn with `--timeout 120`, and give Nginx a `proxy_read_timeout` of at least the same.
Reading the inbox stops after about 25 seconds at most, but explaining 20 new emails takes about
1 second each on a laptop, so a first scan can pass Gunicorn's default limit of 30 seconds.

## Known limits

- The model was trained on English emails. The Malay words in `ml/advice.py` only name the type of a
  word the model already flagged; they do not change the verdict. Most are not in the model's
  vocabulary yet, so they will rarely appear until it is retrained with Malay emails.

## Security

- Read-only Gmail scope, checked on every sign-in
- Google ID token verified on the server
- No long-lived Google access: the app never asks for a refresh token, and the Gmail token is revoked on sign-out
- Signed out after 30 minutes idle, and always after 1 hour
- Email address, Gmail token, subject, sender and indicator words encrypted in the database
- CSRF token on the scan form, users can only see their own results
- Secrets kept in `.env` and never committed

## Credits

- Phishing dataset: [Phishing Email Dataset](https://www.kaggle.com/datasets/naserabdullahalam/phishing-email-dataset) on Kaggle
- UI polish guided by [unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky, licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Colour palette and design checks from [Oxfords](https://github.com/arhamhi/oxfords) (MIT)
- UI elements adapted from [Uiverse.io](https://uiverse.io) (MIT), with changes to colours, size and motion:
  - Scanning loader by alexruix
  - Google sign-in button by Yaya12085
  - Sign-in spinner by Clemix37
  - Icon button by Peary74
  - Arrow link by CodeGame2010

## Licence

The code is under the [MIT licence](LICENSE). The adapted parts listed under Credits keep their own
licences; the Uiverse.io notice is in [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
