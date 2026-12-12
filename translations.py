"""Interface text in English (en) and Bahasa Melayu (ms).
The AI model still reads English emails; only the interface language changes."""

TEXT = {
    # navigation
    "nav_scan": ("Scan inbox", "Imbas peti masuk"),
    "nav_history": ("History", "Sejarah"),
    "sign_out": ("Sign out", "Log keluar"),
    "language": ("Language", "Bahasa"),
    "dark_mode": ("Dark mode", "Mod gelap"),
    "received": ("Received: {when}", "Diterima: {when}"),
    "open_gmail": ("Open in Gmail", "Buka dalam Gmail"),
    "strip_scam_tag": ("Stop · Likely phishing", "Berhenti · Mungkin phishing"),
    "strip_scam_say": (
        "Don't click any link or reply until you've read why.",
        "Jangan tekan sebarang pautan atau balas sebelum anda baca sebabnya.",
    ),
    "strip_care_tag": ("Check first", "Semak dahulu"),
    "strip_care_say": (
        "This email has suspicious elements. Read why before you act.",
        "Emel ini mempunyai elemen yang mencurigakan. Baca sebabnya sebelum bertindak.",
    ),
    "open_gmail_hint": (
        "Opens this exact email in Gmail, in a new tab",
        "Buka emel ini dalam Gmail, dalam tab baharu",
    ),
    "to_light": ("Switch to light mode", "Tukar ke mod cerah"),
    "to_dark": ("Switch to dark mode", "Tukar ke mod gelap"),

    # sign in
    "login_button": ("Sign in with Google", "Log masuk dengan Google"),
    "opening_google": ("Opening Google…", "Membuka Google…"),
    "how_title": ("How it works", "Cara ia berfungsi"),
    "step1_t": ("You sign in with Google", "Anda log masuk dengan Google"),
    "step1_d": (
        "MailShield only gets permission to read. It can never send, delete or change your emails.",
        "MailShield hanya mendapat kebenaran untuk membaca. Ia tidak boleh menghantar, memadam atau mengubah emel anda.",
    ),
    "step2_t": ("AI checks your {n} newest emails", "AI menyemak {n} emel terbaru anda"),
    "step2_d": (
        "It looks for the warning signs phishing emails use, such as urgent threats, requests for passwords and suspicious links",
        "Ia mencari tanda amaran yang biasa ada dalam emel phishing, seperti ugutan segera, permintaan kata laluan dan pautan mencurigakan",
    ),
    "step3_t": ("You see the result and what to do", "Anda melihat keputusan dan langkah seterusnya"),
    "step3_d": (
        "Each email is marked Likely phishing, Be careful or Looks safe, with the reasons and clear advice",
        "Setiap emel ditanda Mungkin phishing, Berhati-hati atau Nampak selamat, berserta sebab dan nasihat yang jelas",
    ),
    "privacy_line": (
        "Email content is checked and then discarded. Saved results are encrypted and only visible to you.",
        "Kandungan emel disemak kemudian dibuang. Keputusan yang disimpan disulitkan dan hanya boleh dilihat oleh anda.",
    ),

    # home
    "home_title": ("Scan inbox", "Imbas peti masuk"),
    "signed_in_as": ("Signed in as {email}", "Log masuk sebagai {email}"),
    "panel_title": ("Check your {n} newest emails", "Semak {n} emel terbaru anda"),
    "panel_desc": (
        "MailShield reads each email, decides whether it looks like phishing, and shows you the words that led to that decision. It takes about 30 seconds.",
        "MailShield membaca setiap emel, menentukan sama ada ia kelihatan seperti phishing, dan menunjukkan perkataan yang membawa kepada keputusan itu. Ia mengambil masa kira-kira 30 saat.",
    ),
    "scan_button": ("Scan my inbox", "Imbas peti masuk saya"),
    "scanning": ("Scanning…", "Sedang mengimbas…"),
    "scan_status": (
        "Reading and checking your emails. Please keep this page open.",
        "Membaca dan menyemak emel anda. Sila kekal di halaman ini.",
    ),
    "last_scan": (
        "Last scan, {when}: {total} emails, {scam} likely phishing, {careful} to be careful with.",
        "Imbasan terakhir, {when}: {total} emel, {scam} mungkin phishing, {careful} perlu berhati-hati.",
    ),
    "view_last": ("View last results", "Lihat keputusan terakhir"),

    # results
    "results_none": ("No phishing emails found", "Tiada emel phishing ditemui"),
    "results_one": ("1 email needs your attention", "1 emel perlu perhatian anda"),
    "results_many": ("{n} emails need your attention", "{n} emel perlu perhatian anda"),
    "results_sub": (
        "{when} · {n} emails checked. Click an email to see why.",
        "{when} · {n} emel disemak. Klik pada emel untuk melihat sebabnya.",
    ),
    "scan_again": ("Scan again", "Imbas semula"),
    "filter_all": ("All", "Semua"),
    "v_Phishing": ("Likely phishing", "Mungkin phishing"),
    "v_Suspicious": ("Be careful", "Berhati-hati"),
    "v_Legitimate": ("Looks safe", "Nampak selamat"),
    "sure": ("{p}% sure", "{p}% pasti"),
    "scam_score": ("Phishing score", "Skor phishing"),
    "scam_score_inline": ("Phishing score {p}%", "Skor phishing {p}%"),
    "classified_score": (
        "Classified as {label} · phishing score {p}%",
        "Dikelaskan sebagai {label} · skor phishing {p}%",
    ),
    "legend_toggle": ("What do the labels and phishing score mean?", "Apa maksud label dan skor phishing?"),
    "legend_scam": ("Very likely phishing. Don't click links or reply.", "Sangat mungkin phishing. Jangan tekan pautan atau balas."),
    "legend_care": ("Has suspicious elements. Read why before you act.", "Ada elemen yang mencurigakan. Baca sebabnya sebelum bertindak."),
    "legend_safe": ("No strong phishing signs found.", "Tiada tanda phishing yang kuat."),
    "legend_note": (
        "The phishing score is the share of the AI's 100 decision trees that voted \"phishing\".",
        "Skor phishing ialah peratusan daripada 100 pokok keputusan AI yang mengundi \"phishing\".",
    ),
    # sender check (Q9)
    "sc_ok_a": ("Sent from ", "Dihantar dari "),
    "sc_ok_b": (" (confirmed by Gmail)", " (disahkan oleh Gmail)"),
    "sc_bad_a": ("Not really from ", "Bukan dihantar dari "),
    "sc_bad_b": (". Failed Gmail's sender check.", ". Gagal semakan pengirim Gmail."),
    "sc_none_a": ("From ", "Daripada "),
    "sc_none_b": (" (Gmail could not fully confirm the sender)", " (Gmail tidak dapat mengesahkan pengirim sepenuhnya)"),
    "sc_title": ("Sender check", "Semakan pengirim"),
    "sc_from_ok": ("Really sent from ", "Benar-benar dihantar dari "),
    "sc_from_bad": ("Claims to be from ", "Mendakwa dihantar dari "),
    "sc_from_none": ("From ", "Daripada "),
    "sc_hint_ok": (
        "This only proves who sent it, not that they are honest. Check the address is the company's real one.",
        "Ini hanya membuktikan siapa yang menghantar, bukan bahawa mereka jujur. Pastikan alamat itu milik syarikat yang sebenar.",
    ),
    "sc_hint_bad": (
        "Gmail could not confirm this email came from this address. Someone may be pretending to be this company.",
        "Gmail tidak dapat mengesahkan emel ini datang dari alamat ini. Mungkin ada pihak yang menyamar sebagai syarikat ini.",
    ),
    "sc_hint_none": (
        "This sender has no DMARC record, so Gmail could not fully confirm who sent it.",
        "Pengirim ini tiada rekod DMARC, jadi Gmail tidak dapat mengesahkan sepenuhnya siapa yang menghantarnya.",
    ),
    "sc_raised": (
        "Raised to Be careful because the sender check failed. The AI alone rated it Looks safe.",
        "Dinaikkan ke Berhati-hati kerana semakan pengirim gagal. AI sahaja menilainya Nampak selamat.",
    ),
    "auth_ok": ("pass", "lulus"),
    "auth_bad": ("fail", "gagal"),
    "auth_none": ("none", "tiada"),
    "legend_raise": (
        "A failed sender check also moves a Looks safe email up to Be careful.",
        "Semakan pengirim yang gagal juga menaikkan emel Nampak selamat ke Berhati-hati.",
    ),
    "why_flagged": ("Why did MailShield flag this?", "Kenapa MailShield menandakan emel ini?"),
    "why_safe": ("Why does it look safe?", "Kenapa ia nampak selamat?"),
    "classified": (
        "Classified as {label} with {p}% confidence",
        "Dikelaskan sebagai {label} dengan keyakinan {p}%",
    ),
    "signs_scam": ("Signs of phishing", "Tanda phishing"),
    "signs_safe": ("Signs it is genuine", "Tanda ia tulen"),
    "no_signs": ("No clear signs were found in this email", "Tiada tanda yang jelas ditemui dalam emel ini"),
    "xai_note": (
        "Checked with two methods, LIME and SHAP. Words found by both are the strongest signs.",
        "Disemak dengan dua kaedah, LIME dan SHAP. Perkataan yang dijumpai oleh kedua-duanya ialah tanda paling kuat.",
    ),
    "what_to_do": ("What should I do?", "Apa yang perlu saya buat?"),
    "empty_none_t": ("No emails were checked", "Tiada emel disemak"),
    "empty_none_d": (
        "Your inbox was empty, or none of the emails could be read",
        "Peti masuk anda kosong, atau tiada emel yang dapat dibaca",
    ),
    "empty_filter_t": ("No emails marked “{name}” in this scan", "Tiada emel bertanda “{name}” dalam imbasan ini"),
    "empty_filter_d": (
        "Every email in this scan landed in a different group",
        "Semua emel dalam imbasan ini berada dalam kumpulan lain",
    ),
    "show_all": ("Show all emails", "Tunjuk semua emel"),
    "web_link": ("web link", "pautan web"),

    # example result and last-scan card
    "example_tag": ("Example result", "Contoh keputusan"),
    "example_subject": ("Your account will be suspended in 24 hours", "Akaun anda akan digantung dalam 24 jam"),
    "example_advice": ("Do not click the link. Log in through the bank's own app instead", "Jangan klik pautan itu. Log masuk melalui aplikasi rasmi bank"),
    "moment_last": ("Your last scan", "Imbasan terakhir anda"),

    # sign-in demo
    "si_lede": (
        "MailShield checks your 20 newest emails and underlines the exact words that gave each phishing email away",
        "MailShield menyemak 20 emel terbaru anda dan menggariskan perkataan tepat yang mendedahkan setiap emel phishing",
    ),
    "si_facts": (
        "Read-only access · Results encrypted · English and Bahasa Melayu",
        "Akses baca sahaja · Keputusan disulitkan · Bahasa Inggeris dan Bahasa Melayu",
    ),
    "demo_title": ("Try it on an example", "Cuba pada contoh"),
    "demo_section": ("See how MailShield explains a result", "Lihat cara MailShield menerangkan keputusan"),
    "demo_section_d": (
        "Pick an example email and tap an underlined word. Your real results look like this",
        "Pilih contoh emel dan tekan perkataan bergaris. Keputusan sebenar anda kelihatan seperti ini",
    ),
    "d1_a": ("Every email, checked", "Setiap emel, disemak"),
    "d1_b": ("before you trust it", "sebelum anda mempercayainya"),
    "demo_hint": ("Tap an underlined word to see why it matters", "Tekan perkataan bergaris untuk melihat sebabnya"),
    "demo_from": ("From", "Daripada"),
    "demo_subject": ("Subject", "Subjek"),
    "tab_bank": ("Bank alert", "Amaran bank"),
    "tab_parcel": ("Parcel", "Bungkusan"),
    "tab_class": ("Class update", "Makluman kelas"),
    "r_urgent": ("Urgency language: pushes you to act before you think", "Bahasa mendesak: memaksa anda bertindak sebelum berfikir"),
    "r_cred": ("Credential harvesting: asks you to hand over your details", "Mencuri maklumat log masuk: meminta anda menyerahkan butiran anda"),
    "r_url": ("Suspicious URL: the link does not belong to the real company", "Pautan mencurigakan: pautan itu bukan milik syarikat sebenar"),
    "r_fee": ("Suspicious keyword: a small fee is a common bait for card details", "Kata kunci mencurigakan: bayaran kecil ialah umpan biasa untuk butiran kad"),
    "r_safe": ("Safe signal: a normal word in genuine everyday messages", "Tanda selamat: perkataan biasa dalam mesej harian yang tulen"),
    "adv_bank": ("Don't click the link. Open your bank's own app instead", "Jangan klik pautan itu. Buka aplikasi rasmi bank anda"),
    "adv_parcel": ("Check the courier's own app before paying anything", "Semak aplikasi rasmi kurier sebelum membuat sebarang bayaran"),
    "adv_class": ("Nothing to worry about. This one is safe to read", "Tiada apa yang perlu dirisaukan. Emel ini selamat dibaca"),

    # history
    "history_title": ("History", "Sejarah"),
    "history_sub": ("Every scan you have run, newest first", "Semua imbasan anda, yang terbaru dahulu"),
    "emails_checked": ("{n} emails checked", "{n} emel disemak"),
    "view_results": ("View results", "Lihat keputusan"),
    "no_scans_t": ("No scans yet", "Belum ada imbasan"),
    "no_scans_d": (
        "Your scans will appear here, so you can come back to old results.",
        "Imbasan anda akan dipaparkan di sini supaya anda boleh melihat keputusan lama.",
    ),
    "scan_your_inbox": ("Scan your inbox", "Imbas peti masuk anda"),

    # messages
    "busy_t": ("Gmail is busy", "Gmail sedang sibuk"),
    "busy_d": (
        "Gmail could not return your emails right now. Please try again in a minute.",
        "Gmail tidak dapat memberikan emel anda sekarang. Sila cuba lagi dalam seminit.",
    ),
    "perm_t": ("Permission needed", "Kebenaran diperlukan"),
    "perm_d": (
        "MailShield needs read-only access to your Gmail inbox to scan it. Please sign in again and tick the Gmail box.",
        "MailShield memerlukan akses baca sahaja ke peti masuk Gmail anda untuk mengimbasnya. Sila log masuk semula dan tandakan kotak Gmail.",
    ),
    "expired_t": ("Sign-in expired", "Log masuk tamat tempoh"),
    "expired_d": (
        "This sign-in link has already been used or has expired. Please sign in again.",
        "Pautan log masuk ini telah digunakan atau tamat tempoh. Sila log masuk semula.",
    ),
    "ended_idle_t": ("You were signed out", "Anda telah dilog keluar"),
    "ended_idle_d": (
        "For your safety, MailShield signs you out after {idle} minutes with no activity. Your past results are still saved. Please sign in again to continue.",
        "Untuk keselamatan anda, MailShield akan log keluar secara automatik selepas {idle} minit tanpa aktiviti. Keputusan lepas anda masih disimpan. Sila log masuk semula untuk meneruskan.",
    ),
    "ended_max_t": ("Your sign-in has ended", "Sesi log masuk anda telah tamat"),
    "ended_max_d": (
        "Each sign-in lasts up to {hours} hour, the same as Google's permission to read your Gmail. Your past results are still saved. Please sign in again to continue.",
        "Setiap log masuk hanya sah sehingga {hours} jam, sama seperti tempoh kebenaran Google untuk membaca Gmail anda. Keputusan lepas anda masih disimpan. Sila log masuk semula untuk meneruskan.",
    ),
    "banner_idle": (
        "For your safety, you'll be signed out in {time} because there has been no activity.",
        "Untuk keselamatan anda, anda akan dilog keluar dalam {time} kerana tiada aktiviti.",
    ),
    "banner_max": (
        "Your sign-in ends in {time} (each sign-in lasts up to 1 hour). Sign in again afterwards to keep scanning.",
        "Sesi log masuk anda tamat dalam {time} (setiap log masuk sah sehingga 1 jam). Sila log masuk semula selepas itu untuk terus mengimbas.",
    ),
    "stay_signed_in": ("Stay signed in", "Kekal log masuk"),
    "too_many_t": ("Slow down a little", "Perlahan sedikit"),
    "too_many_d": (
        "You have scanned many times in a short while. Please wait a few minutes and try again.",
        "Anda telah mengimbas terlalu banyak kali dalam masa singkat. Sila tunggu beberapa minit dan cuba lagi.",
    ),
    "failed_t": ("Sign-in failed", "Log masuk gagal"),
    "failed_d": ("Google's sign-in token could not be verified.", "Token log masuk Google tidak dapat disahkan."),
    "back": ("Back", "Kembali"),
    "try_again": ("Try again", "Cuba lagi"),
    "sign_in_again": ("Sign in again", "Log masuk semula"),

    # dates
    "today": ("Today", "Hari ini"),
    "yesterday": ("Yesterday", "Semalam"),
}

# Rule-based caution advice in Bahasa Melayu (English lives in ml/advice.py)
ADVICE_MS = {
    "Phishing": (
        "Jangan tekan sebarang pautan atau buka lampiran dalam emel ini. Jangan balas "
        "atau kongsi maklumat peribadi seperti kata laluan, kod OTP atau butiran bank. "
        "Jika ia mendakwa daripada syarikat yang anda gunakan, hubungi mereka melalui "
        "aplikasi atau laman web rasmi. Laporkan sebagai phishing di Gmail dan padamkannya. "
        "Jika anda sudah berkongsi butiran bank atau kehilangan wang, segera hubungi bank "
        "anda dan Pusat Respons Scam Kebangsaan (NSRC) di talian 997."
    ),
    "Suspicious": (
        "Berhati-hati dengan emel ini. Semak alamat pengirim dengan teliti dan jangan "
        "tekan sebarang pautan sehingga anda pasti ia tulen. Jika ia meminta maklumat "
        "peribadi atau tindakan segera, sahkan dahulu dengan pengirim melalui saluran rasmi. "
        "Jika anda sudah berkongsi butiran bank atau kehilangan wang, segera hubungi bank "
        "anda dan Pusat Respons Scam Kebangsaan (NSRC) di talian 997."
    ),
    "Legitimate": (
        "Tiada tanda phishing yang kuat ditemui. Namun, jangan sekali-kali kongsi kata "
        "laluan atau kod OTP melalui emel, dan berwaspada jika emel mendesak anda bertindak segera."
    ),
}

INDICATOR_TYPES_MS = {
    "Suspicious URL": "Pautan mencurigakan",
    "Credential harvesting": "Mencuri maklumat log masuk",
    "Urgency language": "Bahasa mendesak",
    "Reward or prize bait": "Umpan hadiah",
    "Often impersonated name": "Nama yang sering disamar",
    "Suspicious keyword": "Kata kunci mencurigakan",
    "Safe signal": "Tanda selamat",
}

MONTHS_MS = ["Jan", "Feb", "Mac", "Apr", "Mei", "Jun", "Jul", "Ogo", "Sep", "Okt", "Nov", "Dis"]

LANGUAGES = ("en", "ms")


def translate(lang, key, **values):
    pair = TEXT.get(key)
    if pair is None:
        return key
    text = pair[1] if lang == "ms" else pair[0]
    return text.format(**values) if values else text
