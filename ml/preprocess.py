import re
import html
from nltk.corpus import stopwords

# Load the English stop words once
STOP_WORDS = set(stopwords.words("english"))

# Common website endings, used to find where a split-up URL ends
TLDS = {
    "com", "net", "org", "edu", "gov", "my", "io", "co", "uk", "info", "biz",
    "us", "ru", "cn", "de", "jp", "me", "app", "ai", "ly", "tk", "xyz",
    "online", "site", "html", "htm", "php", "asp",
}


def _join_url_pieces(words):
    """Turn split-up URLs like 'http www shop com' (or glued ones like
    'httpwwwshopcom') into the single token 'url'. The Kaggle dataset already
    had punctuation removed, so its URLs look like this."""
    result = []
    i = 0
    while i < len(words):
        if words[i] in ("http", "https", "www"):
            result.append("url")
            j = i + 1
            # skip the URL pieces, up to and including the website ending
            while j < len(words) and j <= i + 6:
                if words[j] in TLDS:
                    j += 1
                    break
                j += 1
            else:
                j = i + 1  # no website ending found, only drop "http"/"www"
            i = j
        elif words[i].startswith(("http", "www")) and len(words[i]) > 6:
            # URL glued into one word, like "httpwwwshopcom"
            result.append("url")
            i += 1
        else:
            result.append(words[i])
            i += 1
    return result


def clean_text(text):
    """Turn a raw email into clean text, same style as the dataset."""
    if not isinstance(text, str):
        return ""

    # 1. HTML removal
    text = re.sub(r"<(script|style).*?</\1>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)

    # 2. Lowercase
    text = text.lower()

    # 3. URL normalisation: every full URL becomes the token "url"
    text = re.sub(r"(https?://|www\.)\S+", " url ", text)

    # 4. Remove punctuation and numbers (years, phone, IC and account numbers)
    text = re.sub(r"[^a-z\s]", " ", text)

    # 5. Tokenisation (split into words)
    words = text.split()

    # 6. URLs that were already split into pieces also become "url"
    words = _join_url_pieces(words)

    # 7. Stop-word removal
    words = [w for w in words if w not in STOP_WORDS]

    return " ".join(words)


# Quick test, only runs when you run this file directly
if __name__ == "__main__":
    samples = [
        "<p>Dear Customer,</p><p>Your Maybank account has been <b>SUSPENDED</b>! "
        "Click https://maybank2u-verify.com/login?id=123 to restore it &amp; avoid closure.</p>",
        "visit http www computron com deals link dwl g 510",
        "track your order at www.shopee.com.my today",
    ]
    for s in samples:
        print(clean_text(s))