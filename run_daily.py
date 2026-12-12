import csv, datetime as dt, io, json, os, re, urllib.error, urllib.parse, urllib.request

DOT, SLASH = chr(46), chr(47)
SCHEME = "https:" + SLASH + SLASH
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-3.5-flash-lite", "gemini-3-flash-preview"]
GROQ_MODELS = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "openai/gpt-oss-120b", "openai/gpt-oss-20b"]
BANNED = ["delve", "elevate", "game-changer", "unlock", "testament", "in today's fast-paced world"]

def fetch_csv(url):
    u = (url or "").strip()
    if not u:
        return []
    req = urllib.request.Request(u, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        return list(csv.DictReader(io.StringIO(r.read().decode("utf-8-sig", errors="replace"))))

def parse_date(s):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y"):
        try:
            return dt.datetime.strptime((s or "").strip()[:10], fmt).date()
        except ValueError:
            pass
    return None

def load_state():
    status = "COMPANY_RUNNING"
    tag = os.environ.get("AMAZON_TAG", "").strip() or "yourtag-21"
    ctrl = fetch_csv(os.environ.get("CONTROL_CSV_URL", ""))
    if ctrl:
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in ctrl[0].items()}
        status = (row.get("status") or status).upper()
        tag = row.get("amazon_tag") or tag
    cutoff = dt.date.today() - dt.timedelta(days=30)
    blocked, seen = [], set()
    for raw in fetch_csv(os.environ.get("LOGS_CSV_URL", "")):
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in raw.items()}
        d = parse_date(row.get("date", ""))
        if d is not None and d < cutoff:
            continue
        for part in row.get("keywords_csv", "").split(","):
            t = re.sub(r"\s+", " ", part.strip().lower())
            if t and t not in seen:
                seen.add(t)
                blocked.append(t)
    return status, tag, blocked

def strip_banned(text):
    out = text or ""
    for w in BANNED:
        out = re.sub(re.escape(w), "", out, flags=re.IGNORECASE)
    return re.sub(r"[ \t]{2,}", " ", out).strip()

def amazon_url(q, tag):
    words = re.findall(r"[A-Za-z0-9]+", q or "")[:4]
    host = "www" + DOT + "amazon" + DOT + "in"
    return SCHEME + host + SLASH + "s?" + urllib.parse.urlencode({"k": " ".join(words) or "cotton workwear women", "tag": tag})

def ask_ai(blocked):
    prompt = (
        "Write one blog post draft for Pothigai Edit, an Indian women's everyday shopping blog (Rs 299 to Rs 999).\n"
        "Warm Indian English: cover breathability, wash care, return window, and honest caveats.\n"
        "Pick a fresh everyday category (not kurtis). Avoid blocked 30d terms: " + (", ".join(blocked) or "none") + ".\n"
        "No invented brand names, star ratings, or exact rupee prices. Avoid: " + ", ".join(BANNED) + ".\n"
        'Return strict JSON: {"headline": str, "niche": str, "keywords": [3 short lowercase phrases], "body": str, "search_queries": [3 four-word phrases]}'
    )
    gkey = os.environ.get("GEMINI_API_KEY", "").strip()
    if gkey:
        host = "generativelanguage" + DOT + "googleapis" + DOT + "com"
        body = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json"}}).encode()
        for m in GEMINI_MODELS:
            url = SCHEME + host + SLASH + "v1beta" + SLASH + "models" + SLASH + m + ":generateContent?key=" + urllib.parse.quote(gkey, safe="")
            try:
                req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "User-Agent": UA})
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = json.loads(r.read().decode())
                return json.loads(data["candidates"][0]["content"]["parts"][0]["text"]), "Gemini"
            except Exception:
                pass
    qkey = os.environ.get("GROQ_API_KEY", "").strip()
    host = "api" + DOT + "groq" + DOT + "com"
    url = SCHEME + host + SLASH + "openai" + SLASH + "v1" + SLASH + "chat" + SLASH + "completions"
    last = None
    for m in GROQ_MODELS:
        body = json.dumps({"model": m, "response_format": {"type": "json_object"}, "messages": [{"role": "user", "content": prompt}]}).encode()
        try:
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "Authorization": "Bearer " + qkey, "User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode())
            return json.loads(data["choices"][0]["message"]["content"]), "Groq"
        except Exception as e:
            last = e
    raise RuntimeError(f"AI failed: {last}")

def tg_post(token, chat_id, text):
    host = "api" + DOT + "telegram" + DOT + "org"
    url = SCHEME + host + SLASH + "bot" + token + SLASH + "sendMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text, "disable_web_page_preview": "true"}).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/x-www-form-urlencoded", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", errors="replace")

def tg_find_chat(token):
    host = "api" + DOT + "telegram" + DOT + "org"
    url = SCHEME + host + SLASH + "bot" + token + SLASH + "getUpdates"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20) as r:
        updates = json.loads(r.read().decode("utf-8", errors="replace")).get("result", [])
    for upd in reversed(updates):
        for k in ("message", "edited_message", "channel_post", "my_chat_member"):
            cid = ((upd.get(k) or {}).get("chat") or {}).get("id")
            if cid is not None:
                return str(cid)
    return ""

def send_tg(text):
    token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TG_CHAT_ID", "").strip()
    clean = (text or "").strip()[:3900]
    try:
        raw = tg_post(token, chat_id, clean)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        if e.code == 400 and "chat not found" in detail.lower():
            cid = tg_find_chat(token)
            if cid and cid != chat_id:
                print("DETECTED_TG_CHAT_ID=" + cid)
                raw = tg_post(token, cid, clean)
            else:
                raise RuntimeError(f"Telegram HTTP {e.code}: {detail}") from e
        else:
            raise RuntimeError(f"Telegram HTTP {e.code}: {detail}") from e
    chat = (json.loads(raw).get("result") or {}).get("chat") or {}
    print("SENT_TO_CHAT=" + str(chat.get("username") or chat.get("title") or chat.get("first_name") or "unknown"))
    for line in [x for x in clean.splitlines() if x.strip()][-3:]:
        print("TAIL=" + line)

def main():
    status, tag, blocked = load_state()
    if status != "COMPANY_RUNNING":
        send_tg("PAUSED via Control sheet (status=" + status + ").")
        return
    draft, provider = ask_ai(blocked)
    kws = [re.sub(r"\s+", " ", strip_banned(k).lower()) for k in draft.get("keywords", []) if str(k).strip()]
    links = [amazon_url(strip_banned(q), tag) for q in draft.get("search_queries", [])[:3] if str(q).strip()]
    lines = [
        f"DRAFT READY ({provider})",
        "Headline: " + strip_banned(draft.get("headline", "Everyday pick")),
        "Niche: " + strip_banned(draft.get("niche", "everyday-wear")),
        "keywords_csv: " + ", ".join(kws),
        "",
        strip_banned(draft.get("body", "")),
    ]
    if links:
        lines += ["", "Private draft search links (keep off public post):"] + links
    lines += ["", "Blocked 30d terms: " + (", ".join(blocked) or "none")]
    send_tg("\n".join(lines))

main()
