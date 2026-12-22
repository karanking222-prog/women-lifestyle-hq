import os, json, smtplib, urllib.request, urllib.parse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone, timedelta
TODAY = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
GEMINI_KEY, GROQ_KEY = os.environ.get("GEMINI_API_KEY", "").strip(), os.environ.get("GROQ_API_KEY", "").strip()
TG_TOKEN, TG_CHAT_ID = os.environ.get("TG_BOT_TOKEN", "").strip(), os.environ.get("TG_CHAT_ID", "").strip()
AMAZON_TAG = os.environ.get("AMAZON_TAG", "").strip()
DOT, SLASH, NL, LT, GT = chr(46), chr(47), chr(10), chr(60), chr(62)
HTTPS = "https:" + SLASH + SLASH
BASE_IMG = HTTPS + "commons" + DOT + "wikimedia" + DOT + "org" + SLASH + "wiki" + SLASH + "Special:FilePath" + SLASH
AMZ_SEARCH = HTTPS + "www" + DOT + "amazon" + DOT + "in" + SLASH + "s"
TOPICS = [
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
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f: return json.load(f)
    return d
def save_json(p, d):
    with open(p, "w", encoding="utf-8") as f: json.dump(d, f, indent=2, ensure_ascii=False)
def http_json(url, payload=None, headers=None):
    hdrs = {"User-Agent": "PothigaiEditBot/2.0"}
    if payload is not None: hdrs["Content-Type"] = "application/json"
    if headers: hdrs.update(headers)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=hdrs), timeout=45) as r: return json.loads(r.read().decode("utf-8"))
def extract_json(text):
    c = NL.join(ln for ln in text.strip().splitlines() if not ln.strip().startswith("```")).strip()
    s, e = c.find("{"), c.rfind("}")
    return json.loads(c[s:e+1] if s != -1 and e != -1 else c)
def call_llm_json(prompt, temp=0.5):
    if GEMINI_KEY:
        gbase = HTTPS + "generativelanguage" + DOT + "googleapis" + DOT + "com" + SLASH + "v1beta" + SLASH + "models"
        try:
            ml = http_json(gbase + "?key=" + GEMINI_KEY).get("models", list())
            disc = [m["name"].replace("models/", "") for m in ml if "generateContent" in m.get("supportedGenerationMethods", list()) and "flash" in m["name"].lower() and not any(x in m["name"].lower() for x in ("tts", "image", "audio", "embedding", "vision"))]
        except Exception: disc = list()
        for m in list(dict.fromkeys(["gemini-3.5-flash", "gemini-3-flash-preview", "gemini-2.5-flash"] + disc))[:5]:
            try:
                res = http_json(gbase + SLASH + m + ":generateContent?key=" + GEMINI_KEY, {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": temp, "responseMimeType": "application/json"}})
                return extract_json(res["candidates"][0]["content"]["parts"][0]["text"])
            except Exception as e: print(f"Gemini {m}:", e)
    if GROQ_KEY:
        qbase = HTTPS + "api" + DOT + "groq" + DOT + "com" + SLASH + "openai" + SLASH + "v1"
        try:
            gl = http_json(qbase + SLASH + "models", headers={"Authorization": "Bearer " + GROQ_KEY}).get("data", list())
            gdisc = [m["id"] for m in gl if not any(x in m["id"].lower() for x in ("whisper", "guard", "tts"))]
        except Exception: gdisc = list()
        for m in list(dict.fromkeys(["llama-3.3-70b-versatile"] + gdisc))[:4]:
            try:
                res = http_json(qbase + SLASH + "chat" + SLASH + "completions", {"model": m, "messages": [{"role": "user", "content": prompt}], "temperature": temp, "response_format": {"type": "json_object"}}, headers={"Authorization": "Bearer " + GROQ_KEY})
                return extract_json(res["choices"][0]["message"]["content"])
            except Exception as e: print(f"Groq {m}:", e)
    raise RuntimeError("Both Gemini and Groq failed.")
def clean(t):
    out = str(t)
    for b in BANNED: out = out.replace(b, "").replace(b.capitalize(), "")
    return out.strip()
def send_blogger_email(subject, html_body):
    msg = MIMEMultipart("alternative")
    msg["Subject"], msg["From"], msg["To"] = subject, os.environ["SMTP_FROM"], os.environ["BLOGGER_DRAFT_EMAIL"]
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    with smtplib.SMTP("smtp-relay" + DOT + "brevo" + DOT + "com", 587, timeout=30) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
        s.sendmail(os.environ["SMTP_FROM"], [os.environ["BLOGGER_DRAFT_EMAIL"]], msg.as_string())
def tg_notify(text):
    if TG_TOKEN and TG_CHAT_ID: http_json(HTTPS + "api" + DOT + "telegram" + DOT + "org" + SLASH + "bot" + TG_TOKEN + SLASH + "sendMessage", {"chat_id": TG_CHAT_ID, "text": text})
def main():
    print("Starting Autonomous Pothigai Edit for:", TODAY, flush=True)
    history = load_json("history" + DOT + "json", list())
    if any(isinstance(h, dict) and h.get("date") == TODAY for h in history): return print("Already published today:", TODAY, flush=True)
    used = {x.get("topic", "").lower() for x in history if isinstance(x, dict)}
    topic, fn, kw = next(((t, f, k) for t, f, k in TOPICS if t.lower() not in used), TOPICS[len(history) % len(TOPICS)])
    img, post_num = BASE_IMG + fn + "?width=900", len(history) + 1
    gp = f"You are Meera Krishnan, editor of Pothigai Edit, a practical Indian women's lifestyle blog. Write a grounded buying guide about: {topic}. Focus on Indian weather, daily commutes, durability, and value under Rs 999. No fake brand names or URLs. Return ONLY JSON: title, intro, sections (list of 3 objects with heading and body), care_caveat, checklist (4 short strings)."
    art = call_llm_json(gp, temp=0.5)
    aud = call_llm_json(f"Strict fact-checker for Pothigai Edit. Audit JSON for '{topic}': {json.dumps(art)}. Verify realistic Indian budget under Rs 999, no false claims/URLs. Return ONLY JSON: score (0-100 int), passed (bool, true if score>=90), reason (1 short sentence).", temp=0.1)
    score, passed, reason = int(aud.get("score", 0)), int(aud.get("score", 0)) >= 90, str(aud.get("reason", "Done."))
    title, intro = clean(art.get("title", "Smart Everyday Picks Under Rs 999")), clean(art.get("intro", ""))
    if not passed or len(intro) < 40: return tg_notify(f"[Pothigai Edit] Audit Held #{post_num} ({TODAY}) Score: {score}% - {reason}")
    caveat, checklist = clean(art.get("care_caveat", "Check fabric wash tags and return policies before ordering.")), [clean(c) for c in art.get("checklist", list())]
    parts = [f'{LT}p{GT}{LT}img src="{img}" alt="{title}" style="width:100%;max-width:900px;border-radius:10px;"/{GT}{LT}/p{GT}', f"{LT}p{GT}{intro}{LT}/p{GT}"]
    for i, s in enumerate(art.get("sections", list()), 1): parts.append(f"{LT}h3{GT}{i}. {clean(s.get('heading', f'Tip {i}'))}{LT}/h3{GT}{LT}p{GT}{clean(s.get('body', ''))}{LT}/p{GT}")
    parts.append(f"{LT}h3{GT}Care Caveat{LT}/h3{GT}{LT}p{GT}{caveat}{LT}/p{GT}")
    if checklist: parts.append(f'{LT}div style="background:#fdf6f0;padding:14px;border-radius:8px;margin-top:16px;"{GT}{LT}strong{GT}Quick Buyer Checklist:{LT}/strong{GT}{LT}ul{GT}' + "".join(f"{LT}li{GT}{x}{LT}/li{GT}" for x in checklist) + f"{LT}/ul{GT}{LT}/div{GT}")
    amz_active = bool(AMAZON_TAG and AMAZON_TAG != "yourtag-21")
    if amz_active: parts.append(f'{LT}div style="margin-top:18px;padding:14px;border:1px solid #e6d5c3;border-radius:8px;text-align:center;"{GT}{LT}a href="{AMZ_SEARCH}?k={urllib.parse.quote_plus(kw)}&tag={urllib.parse.quote_plus(AMAZON_TAG)}" target="_blank" rel="nofollow sponsored noopener" style="display:inline-block;background:#2c3e50;color:#ffffff;padding:10px 20px;border-radius:6px;text-decoration:none;font-weight:bold;"{GT}Check Top Picks on Amazon India{LT}/a{GT}{LT}p style="font-size:12px;color:#666;margin-top:8px;margin-bottom:0;"{GT}As an Amazon Associate, I earn from qualifying purchases.{LT}/p{GT}{LT}/div{GT}')
    send_blogger_email(title, NL.join(parts))
    history.append({"date": TODAY, "post_number": post_num, "title": title, "topic": topic, "audit_score": score, "affiliate": amz_active})
    save_json("history" + DOT + "json", history)
    save_json("pending_post" + DOT + "json", {"status": "published", "date": TODAY, "title": title, "audit_score": score})
    tg_notify(f"[Pothigai Edit] Auto-Published Live! (#{post_num}){NL}Headline: {title}{NL}Fact-Check & Audit: {score}% PASS{NL}Amazon Tag: {'Active' if amz_active else 'Off'}")
    print("Done:", title, flush=True)
main()

