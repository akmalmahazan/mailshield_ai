"""Rule-based caution advice and indicator types (no AI, just if-else rules)."""

CAUTION_ADVICE = {
    "Phishing": (
        "Do not click any links or open any attachments in this email. "
        "Do not reply or share personal information such as passwords, OTP codes "
        "or bank details. If it claims to be from a company you use, contact them "
        "through their official app or website instead. Report it as phishing in "
        "Gmail and delete it. If you already shared bank details or lost money, call your "
        "bank and the National Scam Response Centre (NSRC) at 997 immediately."
    ),
    "Suspicious": (
        "Be careful with this email. Check the sender's address closely and do not "
        "click any links until you are sure it is genuine. If it asks for personal "
        "information or urgent action, confirm with the sender through an official "
        "channel first. If you already shared bank details or lost money, call your bank "
        "and the National Scam Response Centre (NSRC) at 997 immediately."
    ),
    "Legitimate": (
        "No strong phishing signs were found. Still, never share passwords or OTP "
        "codes by email, and stay alert if an email pushes you to act urgently."
    ),
}

# Word groups for the indicator type (checked in this order), English then Malay.
# Only single a-z words: clean_text() removes numbers, so "maybank2u" arrives as "maybank"
INDICATOR_TYPES = [
    ("Suspicious URL", {
        "url", "click", "link", "links", "http", "https", "www", "domain", "site",
        "website", "redirect",
        "pautan", "klik", "tekan", "laman", "sesawang", "layari",
    }),
    ("Credential harvesting", {
        "password", "passwords", "verify", "verification", "account", "accounts",
        "login", "log", "signin", "sign", "confirm", "update", "credential",
        "credentials", "bank", "banking", "otp", "pin", "billing", "payment",
        "card", "details", "identity", "security", "username", "ssn",
        "tac", "akaun", "laluan", "sahkan", "pengesahan", "kemaskini", "maklumat",
        "butiran", "kad", "pengenalan", "perbankan", "pembayaran",
    }),
    ("Urgency language", {
        "urgent", "urgently", "immediately", "immediate", "suspended", "suspend",
        "expire", "expires", "expired", "expiring", "limited", "now", "today",
        "final", "warning", "alert", "deadline", "act", "hours", "closure",
        "closed", "locked", "restricted", "unusual", "unauthorized", "asap",
        "segera", "digantung", "disekat", "dibekukan", "amaran", "terakhir", "tamat",
        "tempoh", "notis", "saman", "tunggakan", "mahkamah", "waran",
    }),
    ("Reward or prize bait", {
        "congratulations", "winner", "won", "win", "prize", "reward", "rewards",
        "gift", "voucher", "free", "claim", "bonus", "cash", "lottery", "selected",
        "tahniah", "pemenang", "menang", "hadiah", "ganjaran", "baucar", "percuma",
        "tebus", "tuntut", "tunai", "peraduan", "terpilih", "bantuan",
    }),
    # Malaysian agencies, banks and services scammers pretend to be
    ("Often impersonated name", {
        "pdrm", "lhdn", "bnm", "kwsp", "epf", "perkeso", "socso", "jpj", "sprm", "macc",
        "mcmc", "skmm", "maybank", "cimb", "rhb", "bsn", "duitnow", "tng", "poslaju",
        "shopee", "lazada", "tnb", "unifi", "mysejahtera",
    }),
]


def get_caution_advice(label):
    return CAUTION_ADVICE.get(label, CAUTION_ADVICE["Suspicious"])


def get_indicator_type(word, weight):
    """Name the kind of signal a LIME word represents."""
    if weight <= 0:
        return "Safe signal"
    for type_name, words in INDICATOR_TYPES:
        if word in words:
            return type_name
    return "Suspicious keyword"
