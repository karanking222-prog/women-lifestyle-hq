import os, json, smtplib, urllib.request, urllib.parse, urllib.error
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone, timedelta
IST = timezone(timedelta(hours=5, minutes=30))
TODAY = datetime.now(IST).strftime("%Y-%m-%d")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GROQ_KEY = os.environ.get("GROQ_API_KEY", "").strip()
TG_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "").strip()
AMAZON_TAG = os.environ.get("AMAZON_TAG", "").strip()
DOT, SLASH, NL, LT, GT = chr(46), chr(47), chr(10), chr(60), chr(62)
HTTPS = "https:" + SLASH + SLASH
BASE_IMG = HTTPS + "commons" + DOT + "wikimedia" + DOT + "org" + SLASH + "wiki" + SLASH + "Special:FilePath" + SLASH
AMZ_SEARCH = HTTPS + "www" + DOT + "amazon" + DOT + "in" + SLASH + "s"
TOPIC_CATALOG = [
    ("breathable pure cotton kurta sets under Rs 999 for humid Indian office commutes", "Cotton-kurta-pant-and-dupatta-set-made-in-khari-print.jpg", "cotton kurta set for women"),
    ("lightweight anti-tarnish everyday jhumkas and studs under Rs 499 for college and work", "Jhumkas.jpg", "anti tarnish jhumka earrings"),
    ("structured canvas and faux-leather tote bags under Rs 999 that fit a tiffin and umbrella", "Cotton_tote_bag.jpg", "structured office tote bag women"),
    ("soft modal and cotton nightwear sets under Rs 799 for hot Indian nights", "Blue_khadi_kurta.jpg", "pure cotton night suit women"),
    ("sweat-proof tinted sunscreen and compact powder combos under Rs 699 for Indian weather", "Sunscreen_bottles.jpg", "matte sunscreen spf 50 india"),
    ("ergonomic cushioned kolhapuri and mule flats under Rs 899 for long walking days", "Kolhapuri_chappals.jpg", "cushioned kolhapuri flats women"),
    ("handloom cotton dupattas and stoles under Rs 599 to elevate plain daily kurtis", "HABASPURI_Kalahandi_Sari.jpg", "handloom cotton dupatta"),
    ("insulated leak-proof stainless steel lunch boxes and flasks under Rs 799 for office bags", "Tiffin_carrier.jpg", "insulated stainless steel tiffin box"),
    ("gentle sulphate-free hair serums and frizz control creams under Rs 599 for monsoon humidity", "Cosmetic_bottles.jpg", "anti frizz hair serum"),
    ("minimalist analog watches with comfortable straps under Rs 999 for daily wear", "Analog_wristwatch.jpg", "minimalist analog watch women"),
    ("chandbali and oxidized silver earrings under Rs 499 for festive office days", "Chandbali_Earrings.jpg", "oxidized chandbali earrings"),
    ("pure cotton handloom bedsheets and cushion covers under Rs 999 for instant room refresh", "Handloom.jpg", "pure cotton double bedsheet")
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
    hdrs = {"User-Agent": "PothigaiEditBot/2.0"}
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
def call_llm_json(prompt, temp=0.5):
    if GEMINI_KEY:
        try:
            mdata = http_json(HTTPS + "generativelanguage" + DOT + "googleapis" + DOT + "com" + SLASH + "v1beta" + SLASH + "models?key=" + GEMINI_KEY)
            skip = ("tts", "image", "audio", "embedding", "vision", "lite")
            models = [m["name"].replace("models/", "") for m in mdata.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", []) and "flash" in m["name"].lower() and not any(x in m["name"].lower() for x in skip)]
            models = list(dict.fromkeys(["gemini-2.5-flash", "gemini-2.0-flash"] + models))
            for m in models[:4]:
                try:
                    res = http_json(HTTPS + "generativelanguage" + DOT + "googleapis" + DOT + "com" + SLASH + "v1beta" + SLASH + "models" + SLASH + m + ":generateContent?key=" + GEMINI_KEY, {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": temp, "responseMimeType": "application/json"}})
                    return extract_json(res["candidates"][0]["content"]["parts"][0]["text"])
                except Exception as e: print(f"Gemini {m} error:", e)
        except Exception as e: print("Gemini list error:", e)
    if GROQ_KEY:
        try:
            mres = http_json(HTTPS + "api" + DOT + "groq" + DOT + "com" + SLASH + "openai" + SLASH + "v1" + SLASH + "models", headers={"Authorization": "Bearer " + GROQ_KEY})
            discovered = [m["id"] for m in mres.get("data", []) if "llama" in m["id"].lower() and "guard" not in m["id"].lower() and "whisper" not in m["id"].lower()]
            models = list(dict.fromkeys(["llama-3.3-70b-versatile", "llama-3.1-8b-instant"] + discovered))
            for m in models[:4]:
                try:
                    res = http_json(HTTPS + "api" + DOT + "groq" + DOT + "com" + SLASH + "openai" + SLASH + "v1" + SLASH + "chat" + SLASH + "completions", {"model": m, "messages": [{"role": "user", "content": prompt}], "temperature": temp, "response_format": {"type": "json_object"}}, headers={"Authorization": "Bearer " + GROQ_KEY})
                    return extract_json(res["choices"][0]["message"]["content"])
                except Exception as e: print(f"Groq {m} error:", e)
        except Exception as e: print("Groq list error:", e)
    raise RuntimeError("Both Gemini and Groq failed.")
def pick_topic_and_image(history):
    used = {x.get("topic", "").lower() for x in history if isinstance(x, dict)}
    for topic, fn, kw in TOPIC_CATALOG:
        if topic.lower() not in used: return topic, BASE_IMG + fn + "?width=900", kw
    idx = len(history) % len(TOPIC_CATALOG)
    topic, fn, kw = TOPIC_CATALOG[idx]
    return f"{topic} ({TODAY})", BASE_IMG + fn + "?width=900", kw
def clean(t):
    out = str(t)
    for b in BANNED: out = out.replace(b, "").replace(b.capitalize(), "")
    return out.strip()
def audit_article(topic, art):
    prompt = f"You are a strict fact-checker and editorial auditor for Pothigai Edit (Indian women's lifestyle blog). Audit this JSON article for topic '{topic}': {json.dumps(art)}. Verify: 1) No false medical/miracle claims or invented brand specs, 2) Accurate Indian weather/budget context (under Rs 999), 3) Clear practical buying tips and care caveat, 4) No raw URLs or spam. Return ONLY JSON with keys: score (integer 0 to 100), passed (boolean, true ONLY if score == 100), reason (one short sentence)."
    res = call_llm_json(prompt, temp=0.1)
    score = int(res.get("score", 0))
    passed = bool(res.get("passed", False)) and score == 100
    return score, passed, str(res.get("reason", "Audit check completed."))
def send_blogger_email(subject, html_body):
    host = "smtp-relay" + DOT + "brevo" + DOT + "com"
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = os.environ["SMTP_FROM"]
    msg["To"] = os.environ["BLOGGER_DRAFT_EMAIL"]
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    with smtplib.SMTP(host, 587, timeout=30) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
        s.sendmail(os.environ["SMTP_FROM"], [os.environ["BLOGGER_DRAFT_EMAIL"]], msg.as_string())
def tg_notify(text):
    if TG_TOKEN and TG_CHAT_ID:
        http_json(HTTPS + "api" + DOT + "telegram" + DOT + "org" + SLASH + "bot" + TG_TOKEN + SLASH + "sendMessage", {"chat_id": TG_CHAT_ID, "text": text})
def main():
    print("Starting Autonomous Pothigai Edit for:", TODAY)
    history = load_json("history" + DOT + "json", [])
    if any(isinstance(h, dict) and h.get("date") == TODAY for h in history):
        print("Already published today:", TODAY)
        return
    post_num = len(history) + 1
    topic, img, kw = pick_topic_and_image(history)
    gen_prompt = f"You are Meera Krishnan, editor of Pothigai Edit, a practical Indian women's lifestyle blog. Write a grounded, factual buying guide about: {topic}. Focus on Indian weather, daily commutes, fabric/material durability, and realistic value under Rs 999. Do NOT invent fake brand names, fake prices, or URLs. Never use: {', '.join(BANNED)}. Return ONLY valid JSON with keys: title, intro, sections (list of 3 objects with heading and body), care_caveat, checklist (list of 4 short strings)."
    art = call_llm_json(gen_prompt, temp=0.5)
    score, passed, reason = audit_article(topic, art)
    if not passed:
        art = call_llm_json(gen_prompt + f" Fix audit issue: {reason}", temp=0.3)
        score, passed, reason = audit_article(topic, art)
    title, intro = clean(art.get("title", "Smart Everyday Picks Under Rs 999")), clean(art.get("intro", ""))
    if not passed or len(intro) < 40:
        tg_notify(f"[Pothigai Edit] Audit Held Post #{post_num} ({TODAY})" + NL + f"Score: {score}%" + NL + f"Reason: {reason}")
        print("Audit failed:", score, reason)
        return
    caveat = clean(art.get("care_caveat", "Check fabric wash tags and return policies before ordering."))
    checklist = [clean(c) for c in art.get("checklist", [])]
