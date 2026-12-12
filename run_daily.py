import csv
import datetime as dt
import io
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

DOT = chr(46)
SLASH = chr(47)
SCHEME = "https:" + SLASH + SLASH

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

GEMINI_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
]

GROQ_MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
]

BANNED_WORDS = [
    "delve",
    "elevate",
    "game-changer",
    "unlock",
    "testament",
    "in today's fast-paced world",
]

def fetch_csv_rows(url):
    clean_url = (url or "").strip()
    if not clean_url:
        return []
    req = urllib.request.Request(clean_url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as resp:
        text = resp.read().decode("utf-8-sig", errors="replace")
    return list(csv.DictReader(io.StringIO(text)))

def norm_key_map(row):
    return {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}

def parse_date(raw):
    text = (raw or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y"):
        try:
            return dt.datetime.strptime(text[:10], fmt).date()
        except ValueError:
            continue
    return None

def load_sheet_state():
    status = "COMPANY_RUNNING"
    tag = os.environ.get("AMAZON_TAG", "").strip() or "yourtag-21"

    ctrl_rows = fetch_csv_rows(os.environ.get("CONTROL_CSV_URL", ""))
    if ctrl_rows:
        first = norm_key_map(ctrl_rows[0])
        if first.get("status"):
            status = first["status"].upper()
        if first.get("amazon_tag"):
            tag = first["amazon_tag"]

    log_rows = fetch_csv_rows(os.environ.get("LOGS_CSV_URL", ""))
    cutoff = dt.date.today() - dt.timedelta(days=30)
    blocked = []
    seen = set()

    for row in log_rows:
        item = norm_key_map(row)
        row_date = parse_date(item.get("date", ""))
        if row_date is not None and row_date < cutoff:
            continue
        raw_terms = item.get("keywords_csv", "")
        for part in raw_terms.split(","):
            term = re.sub(r"\s+", " ", part.strip().lower())
            if term and term not in seen:
                seen.add(term)
                blocked.append(term)

    return status, tag, blocked

def amazon_search_url(query, tag):
    words = re.findall(r"[A-Za-z0-9]+", query or "")[:4]
    short_query = " ".join(words) if words else "cotton workwear women"
    host = "www" + DOT + "amazon" + DOT + "in"
    params = urllib.parse.urlencode({"k": short_query, "tag": tag})
    return SCHEME + host + SLASH + "s?" + params

def strip_banned(text):
    out = text or ""
    for phrase in BANNED_WORDS:
        out = re.sub(re.escape(phrase), "", out, flags=re.IGNORECASE)
    out = re.sub(r"[ \t]{2,}", " ", out)
    return out.strip()

def build_prompt(blocked):
    blocked_text = ", ".join(blocked) if blocked else "none"
    return (
        "Write one blog post draft for Pothigai Edit, an Indian women's everyday shopping blog.\n"
        "Audience: women in India shopping in the Rs 299 to Rs 999 bracket.\n"
        "Voice: warm Indian English. Cover breathability, wash care, return window, and honest caveats.\n"
        "Strict rules:\n"
        "- Pick a fresh everyday category (not kurtis).\n"
        "- Do NOT use any of these blocked 30-day terms: " + blocked_text + ".\n"
        "- No invented brand names, no star ratings, no exact rupee prices.\n"
        "- Avoid: delve, elevate, game-changer, unlock, testament, in today's fast-paced world.\n"
        "Return strict JSON with keys:\n"
        '{"headline": string, "niche": string, "keywords": [3 short lowercase phrases], '
        '"body": string, "search_queries": [3 four-word product search phrases]}'
    )

def call_gemini(prompt):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY missing")
    host = "generativelanguage" + DOT + "googleapis" + DOT + "com"
    payload = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
    ).encode("utf-8")

    last_err = None
    for model in GEMINI_MODELS:
        path = SLASH + "v1beta" + SLASH + "models" + SLASH + model + ":generateContent"
        url = SCHEME + host + path + "?key=" + urllib.parse.quote(api_key, safe="")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json", "User-Agent": UA},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(raw_text), "Gemini"
        except Exception as err:
            last_err = err
    raise RuntimeError(f"Gemini failed: {last_err}")

def call_groq(prompt):
    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY missing")
    host = "api" + DOT + "groq" + DOT + "com"
    url = SCHEME + host + SLASH + "openai" + SLASH + "v1" + SLASH + "chat" + SLASH + "completions"

    last_err = None
    for model in GROQ_MODELS:
        payload = json.dumps(
            {
                "model": model,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "user", "content": prompt}],
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + api_key,
                "User-Agent": UA,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw_text = data["choices"][0]["message"]["content"]
            return json.loads(raw_text), "Groq"
        except Exception as err:
            last_err = err
    raise RuntimeError(f"Groq failed: {last_err}")

def generate_draft(blocked):
    prompt = build_prompt(blocked)
    try:
        return call_gemini(prompt)
    except Exception:
        return call_groq(prompt)

def find_recent_chat_id(token):
    host = "api" + DOT + "telegram" + DOT + "org"
    url = SCHEME + host + SLASH + "bot" + token + SLASH + "getUpdates"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))
    for upd in reversed(data.get("result", [])):
        for key in ("message", "edited_message", "channel_post", "my_chat_member"):
            chat = (upd.get(key) or {}).get("chat") or {}
            if chat.get("id") is not None:
                return str(chat["id"])
    return ""

def post_telegram(token, chat_id, clean_text):
    host = "api" + DOT + "telegram" + DOT + "org"
    url = SCHEME + host + SLASH + "bot" + token + SLASH + "sendMessage"
    payload = urllib.parse.urlencode(
        {
            "chat_id": chat_id,
            "text": clean_text,
            "disable_web_page_preview": "true",
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": UA,
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")

def log_delivery_summary(raw_response, clean_text):
    data = json.loads(raw_response)
    chat = (data.get("result") or {}).get("chat") or {}
    target = chat.get("username") or chat.get("title") or chat.get("first_name") or "unknown"
    print("SENT_TO_CHAT=" + str(target))
    print("SENT_CHAT_TYPE=" + str(chat.get("type") or "unknown"))
    lines = [line for line in clean_text.splitlines() if line.strip()]
    for line in lines[-3:]:
        print("TAIL=" + line)

def send_telegram(text):
    token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TG_CHAT_ID", "").strip()
    if not token or not chat_id:
        raise RuntimeError("TG_BOT_TOKEN or TG_CHAT_ID missing")

    clean_text = (text or "").strip()
    if len(clean_text) > 3900:
        clean_text = clean_text[:3897] + "..."

    try:
        raw = post_telegram(token, chat_id, clean_text)
        log_delivery_summary(raw, clean_text)
        return raw
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")
        if err.code == 400 and "chat not found" in detail.lower():
            detected_id = find_recent_chat_id(token)
            if detected_id and detected_id != chat_id:
                print("DETECTED_TG_CHAT_ID=" + detected_id)
                raw = post_telegram(token, detected_id, clean_text)
                log_delivery_summary(raw, clean_text)
                return raw
        raise RuntimeError(f"Telegram HTTP {err.code}: {detail}") from err

def format_message(draft, provider, tag, blocked):
    headline = strip_banned(draft.get("headline", "Everyday pick"))
    niche = strip_banned(draft.get("niche", "everyday-wear"))
    body = strip_banned(draft.get("body", ""))
    keywords = [
        re.sub(r"\s+", " ", strip_banned(k).lower())
        for k in draft.get("keywords", [])
        if str(k).strip()
    ]
    queries = [strip_banned(q) for q in draft.get("search_queries", []) if str(q).strip()]
    links = [amazon_search_url(q, tag) for q in queries[:3]]
    blocked_line = ", ".join(blocked) if blocked else "none"

    parts = [
        f"DRAFT READY ({provider})",
