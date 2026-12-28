import os, json, smtplib, urllib.request, urllib.parse, urllib.error
from datetime import datetime, timezone, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
IST = timezone(timedelta(hours=5, minutes=30))
TODAY = datetime.now(IST).strftime("%Y-%m-%d")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GROQ_KEY = os.environ.get("GROQ_API_KEY", "").strip()
SMTP_USER = os.environ.get("SMTP_USER", "").strip()
SMTP_PASS = os.environ.get("SMTP_PASS", "").strip()
SMTP_FROM = os.environ.get("SMTP_FROM", "").strip()
BLOGGER_EMAIL = os.environ.get("BLOGGER_DRAFT_EMAIL", "").strip()
TG_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "").strip()
AMAZON_TAG = os.environ.get("AMAZON_TAG", "").strip()
DOT, SLASH, NL = chr(46), chr(47), chr(10)
HTTPS = "https:" + SLASH + SLASH
BASE_IMG = HTTPS + "commons" + DOT + "wikimedia" + DOT + "org" + SLASH + "wiki" + SLASH + "Special:FilePath" + SLASH
TOPIC_CATALOG = [
    ("breathable pure cotton kurta sets under Rs 999 for humid Indian office commutes", "Cotton-kurta-pant-and-dupatta-set-made-in-khari-print.jpg"),
    ("lightweight anti-tarnish everyday jhumkas and studs under Rs 499 for college and work", "Jhumkas.jpg"),
    ("structured canvas and faux-leather tote bags under Rs 999 that fit a tiffin and umbrella", "Cotton_tote_bag.jpg"),
    ("soft modal and cotton nightwear sets under Rs 799 for hot Indian nights", "Blue_khadi_kurta.jpg"),
    ("sweat-proof tinted sunscreen and compact powder combos under Rs 699 for Indian weather", "Sunscreen_bottles.jpg"),
    ("ergonomic cushioned kolhapuri and mule flats under Rs 899 for long walking days", "Kolhapuri_chappals.jpg"),
    ("handloom cotton dupattas and stoles under Rs 599 to elevate plain daily kurtis", "HABASPURI_Kalahandi_Sari.jpg"),
    ("insulated leak-proof stainless steel lunch boxes and flasks under Rs 799 for office bags", "Tiffin_carrier.jpg"),
    ("gentle sulphate-free hair serums and frizz control creams under Rs 599 for monsoon humidity", "Cosmetic_bottles.jpg"),
    ("minimalist analog watches with comfortable straps under Rs 999 for daily wear", "Analog_wristwatch.jpg"),
    ("chandbali and oxidized silver earrings under Rs 499 for festive office days", "Chandbali_Earrings.jpg"),
    ("pure cotton handloom bedsheets and cushion covers under Rs 999 for instant room refresh", "Handloom.jpg")
]
BANNED = ["delve", "tapestry", "testament", "elevate your", "game-changer", "bustling", "realm", "symphony"]
def load_json(p, d):
    try:
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f: return json.load(f)
    except Exception: pass
    return d
def save_json(p, d):
    with open(p, "w", encoding="utf-8") as f: json.dump(d, f, indent=2, ensure_ascii=False)
def http_json(url, payload=None, headers=None):
    hdrs = {"User-Agent": "PothigaiEditBot/1.0"}
    if payload is not None: hdrs["Content-Type"] = "application/json"
    if headers: hdrs.update(headers)
    req = urllib.request.Request(url, data=(json.dumps(payload).encode("utf-8") if payload is not None else None), headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=45) as resp: return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', errors='ignore')[:250]}")
def extract_json(text):
    clean = NL.join(ln for ln in text.strip().splitlines() if not ln.strip().startswith("```")).strip()
    s, e = clean.find("{"), clean.rfind("}")
    return json.loads(clean[s:e+1] if s != -1 and e != -1 else clean)
def pick_topic_and_image(history):
    used = {x.get("topic", "").lower() for x in history if isinstance(x, dict)}
    for topic, fn in TOPIC_CATALOG:
        if topic.lower() not in used:
            return topic, BASE_IMG + fn + "?width=900"
    idx = len(history) % len(TOPIC_CATALOG)
    topic, fn = TOPIC_CATALOG[idx]
    return f"{topic} ({TODAY})", BASE_IMG + fn + "?width=900"
def generate_article(topic):
    prompt = f"You are Meera Krishnan, editor of Pothigai Edit, a practical Indian women's lifestyle blog. Write a grounded buying guide about: {topic}. Focus on Indian weather, daily commutes, durability, and value under Rs 999. Do NOT include any URLs or coupon codes. Never use: {', '.join(BANNED)}. Return ONLY raw JSON with keys: title, intro, amazon_query (short 3-5 word Amazon India search phrase), sections (list of 3 objects with heading and body), care_caveat, checklist (list of 4 short strings)."
    if GEMINI_KEY:
        try:
            mdata = http_json(HTTPS + "generativelanguage" + DOT + "googleapis" + DOT + "com" + SLASH + "v1beta" + SLASH + "models?key=" + GEMINI_KEY)
            models = [m["name"].replace("models/", "") for m in mdata.get("models", list()) if "generateContent" in m.get("supportedGenerationMethods", list()) and "flash" in m["name"].lower()] or ["gemini-2.5-flash", "gemini-2.0-flash"]
            for m in models[:3]:
                try:
                    res = http_json(HTTPS + "generativelanguage" + DOT + "googleapis" + DOT + "com" + SLASH + "v1beta" + SLASH + "models" + SLASH + m + ":generateContent?key=" + GEMINI_KEY, {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7}})
                    return extract_json(res["candidates"][0]["content"]["parts"][0]["text"])
                except Exception as e: print(f"Gemini {m} error:", e)
        except Exception as e: print("Gemini list error:", e)
    if GROQ_KEY:
        try:
            mres = http_json(HTTPS + "api" + DOT + "groq" + DOT + "com" + SLASH + "openai" + SLASH + "v1" + SLASH + "models", headers={"Authorization": "Bearer " + GROQ_KEY})
            models = [m["id"] for m in mres.get("data", list()) if any(k in m["id"].lower() for k in ["llama", "gemma", "qwen", "mixtral"]) and "guard" not in m["id"].lower() and "whisper" not in m["id"].lower()]
            for m in models[:3]:
                try:
                    res = http_json(HTTPS + "api" + DOT + "groq" + DOT + "com" + SLASH + "openai" + SLASH + "v1" + SLASH + "chat" + SLASH + "completions", {"model": m, "messages": [{"role": "user", "content": prompt}], "temperature": 0.7}, headers={"Authorization": "Bearer " + GROQ_KEY})
                    return extract_json(res["choices"][0]["message"]["content"])
                except Exception as e: print(f"Groq {m} error:", e)
        except Exception as e: print("Groq list error:", e)
    raise RuntimeError("Both Gemini and Groq failed.")
def clean(t):
    out = str(t)
    for b in BANNED: out = out.replace(b, "").replace(b.capitalize(), "")
    return out.strip()
def main():
    print("Starting Pothigai Edit Auto-Publish for:", TODAY)
    history = load_json("history.json", list())
    if not isinstance(history, list): history = list()
    if any(isinstance(h, dict) and h.get("date") == TODAY for h in history):
        print("Already published today:", TODAY)
        return
    topic, img = pick_topic_and_image(history)
    art = generate_article(topic)
    title, intro = clean(art.get("title", "Smart Everyday Picks Under Rs 999")), clean(art.get("intro", ""))
    amz_q = clean(art.get("amazon_query", topic[:40]))
    caveat = clean(art.get("care_caveat", "Check fabric wash tags and return policies before ordering."))
    checklist = [clean(c) for c in art.get("checklist", list())]
    parts = [f'<p><img src="{img}" alt="{title}" style="width:100%;max-width:900px;border-radius:10px;"/></p>', f"<p>{intro}</p>"]
    if AMAZON_TAG:
        amz_url = HTTPS + "www" + DOT + "amazon" + DOT + "in" + SLASH + "s?k=" + urllib.parse.quote_plus(amz_q) + "&tag=" + urllib.parse.quote_plus(AMAZON_TAG)
        parts.append('<p style="font-size:12px;color:#666;font-style:italic;">Disclosure: As an Amazon Associate, Pothigai Edit earns from qualifying purchases at no extra cost to you.</p>')
        parts.append(f'<p style="margin:16px 0;"><a href="{amz_url}" target="_blank" rel="nofollow sponsored noopener" style="display:inline-block;background:#ff9900;color:#111;font-weight:bold;padding:12px 20px;border-radius:6px;text-decoration:none;">Check Current Prices on Amazon India &rarr;</a></p>')
    for i, s in enumerate(art.get("sections", list()), 1):
        parts.append(f"<h3>{i}. {clean(s.get('heading', f'Tip {i}'))}</h3><p>{clean(s.get('body', ''))}</p>")
    parts.append(f"<h3>Care Caveat</h3><p>{caveat}</p>")
    if checklist:
        parts.append('<div style="background:#fdf6f0;padding:14px;border-radius:8px;margin-top:16px;"><strong>Quick Buyer Checklist:</strong><ul>' + "".join(f"<li>{x}</li>" for x in checklist) + "</ul></div>")
    if AMAZON_TAG:
        amz_url = HTTPS + "www" + DOT + "amazon" + DOT + "in" + SLASH + "s?k=" + urllib.parse.quote_plus(amz_q) + "&tag=" + urllib.parse.quote_plus(AMAZON_TAG)
        parts.append(f'<p style="margin:18px 0;"><a href="{amz_url}" target="_blank" rel="nofollow sponsored noopener" style="display:inline-block;background:#ff9900;color:#111;font-weight:bold;padding:12px 20px;border-radius:6px;text-decoration:none;">Browse Top Rated Picks Under Rs 999 on Amazon India &rarr;</a></p>')
    html_body = NL.join(parts)
    em = MIMEMultipart("alternative")
    em["Subject"] = title
    em["From"] = SMTP_FROM
    em["To"] = BLOGGER_EMAIL
    em.attach(MIMEText(html_body, "html", "utf-8"))
    with smtplib.SMTP("smtp-relay" + DOT + "brevo" + DOT + "com", 587, timeout=30) as srv:
        srv.starttls()
        srv.login(SMTP_USER, SMTP_PASS)
        srv.sendmail(SMTP_FROM, [BLOGGER_EMAIL], em.as_string())
    history.append({"date": TODAY, "topic": topic, "title": title, "image_url": img})
    save_json("history.json", history)
    save_json("pending_post.json", {"status": "published", "date": TODAY, "title": title, "image_url": img})
    amz_dash = HTTPS + "affiliate-program" + DOT + "amazon" + DOT + "in" + SLASH + "home"
    cue_dash = HTTPS + "www" + DOT + "cuelinks" + DOT + "com" + SLASH + "dashboard"
    ads_dash = HTTPS + "adsense" + DOT + "google" + DOT + "com"
    report = "Pothigai Edit Auto-Report (" + TODAY + ")" + NL + "Headline - " + title + NL + "Total Posts - " + str(len(history)) + NL + "Amazon Tag - " + (AMAZON_TAG or "Not Set") + NL + "Amazon - " + amz_dash + NL + "Cuelinks - " + cue_dash + NL + "AdSense - " + ads_dash
    http_json(HTTPS + "api" + DOT + "telegram" + DOT + "org" + SLASH + "bot" + TG_TOKEN + SLASH + "sendMessage", {"chat_id": TG_CHAT_ID, "text": report})
    print("Auto-published and sent daily report for:", TODAY)
main()
