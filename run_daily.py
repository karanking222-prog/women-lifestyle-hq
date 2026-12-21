import os, json, urllib.request, urllib.parse, urllib.error
from datetime import datetime, timezone, timedelta
IST = timezone(timedelta(hours=5, minutes=30))
TODAY = datetime.now(IST).strftime("%Y-%m-%d")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GROQ_KEY = os.environ.get("GROQ_API_KEY", "").strip()
TG_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "").strip()
AMAZON_TAG = os.environ.get("AMAZON_TAG", "").strip()
DOT, SLASH, NL = chr(46), chr(47), chr(10)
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
    for topic, fn, kw in TOPIC_CATALOG:
        if topic.lower() not in used:
            return topic, BASE_IMG + fn + "?width=900", kw
    idx = len(history) % len(TOPIC_CATALOG)
    topic, fn, kw = TOPIC_CATALOG[idx]
    return f"{topic} ({TODAY})", BASE_IMG + fn + "?width=900", kw
def generate_article(topic):
    prompt = f"You are Meera Krishnan, editor of Pothigai Edit, a practical Indian women's lifestyle blog. Write a grounded buying guide about: {topic}. Focus on Indian weather, daily commutes, durability, and value under Rs 999. Do NOT include any affiliate links, URLs, or coupon codes. Never use: {', '.join(BANNED)}. Return ONLY valid JSON with keys: title, intro, sections (list of 3 objects with heading and body), care_caveat, checklist (list of 4 short strings)."
    if GEMINI_KEY:
        try:
            mdata = http_json(HTTPS + "generativelanguage" + DOT + "googleapis" + DOT + "com" + SLASH + "v1beta" + SLASH + "models?key=" + GEMINI_KEY)
            skip = ("tts", "image", "audio", "embedding", "vision", "lite")
            models = [m["name"].replace("models/", "") for m in mdata.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", []) and "flash" in m["name"].lower() and not any(x in m["name"].lower() for x in skip)]
            models = list(dict.fromkeys(["gemini-2.5-flash", "gemini-2.0-flash"] + models))
            for m in models[:4]:
                try:
                    res = http_json(HTTPS + "generativelanguage" + DOT + "googleapis" + DOT + "com" + SLASH + "v1beta" + SLASH + "models" + SLASH + m + ":generateContent?key=" + GEMINI_KEY, {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.6, "responseMimeType": "application/json"}})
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
                    res = http_json(HTTPS + "api" + DOT + "groq" + DOT + "com" + SLASH + "openai" + SLASH + "v1" + SLASH + "chat" + SLASH + "completions", {"model": m, "messages": [{"role": "user", "content": prompt}], "temperature": 0.6, "response_format": {"type": "json_object"}}, headers={"Authorization": "Bearer " + GROQ_KEY})
                    return extract_json(res["choices"][0]["message"]["content"])
                except Exception as e: print(f"Groq {m} error:", e)
        except Exception as e: print("Groq list error:", e)
    raise RuntimeError("Both Gemini and Groq failed.")
def clean(t):
    out = str(t)
    for b in BANNED: out = out.replace(b, "").replace(b.capitalize(), "")
    return out.strip()
def main():
    print("Starting Pothigai Edit for:", TODAY)
    pending = load_json("pending_post" + DOT + "json", {})
    if isinstance(pending, dict) and pending.get("status") == "pending" and pending.get("date") == TODAY:
        print("Draft already pending approval for today:", TODAY)
        return
    history = load_json("history" + DOT + "json", [])
    if any(isinstance(h, dict) and h.get("date") == TODAY for h in history):
        print("Already published today:", TODAY)
        return
    post_num = len(history) + 1
    topic, img, kw = pick_topic_and_image(history)
    art = generate_article(topic)
    title, intro = clean(art.get("title", "Smart Everyday Picks Under Rs 999")), clean(art.get("intro", ""))
    caveat = clean(art.get("care_caveat", "Check fabric wash tags and return policies before ordering."))
    checklist = [clean(c) for c in art.get("checklist", [])]
    parts = [f'<p><img src="{img}" alt="{title}" style="width:100%;max-width:900px;border-radius:10px;"/></p>', f"<p>{intro}</p>"]
    for i, s in enumerate(art.get("sections", []), 1): parts.append(f"<h3>{i}. {clean(s.get('heading', f'Tip {i}'))}</h3><p>{clean(s.get('body', ''))}</p>")
    parts.append(f"<h3>Care Caveat</h3><p>{caveat}</p>")
    if checklist: parts.append('<div style="background:#fdf6f0;padding:14px;border-radius:8px;margin-top:16px;"><strong>Quick Buyer Checklist:</strong><ul>' + "".join(f"<li>{x}</li>" for x in checklist) + "</ul></div>")
    if AMAZON_TAG and AMAZON_TAG != "yourtag-21":
        q = urllib.parse.quote_plus(kw)
        amz_url = f"{AMZ_SEARCH}?k={q}&tag={urllib.parse.quote_plus(AMAZON_TAG)}"
        parts.append(f'<div style="margin-top:18px;padding:14px;border:1px solid #e6d5c3;border-radius:8px;text-align:center;"><a href="{amz_url}" target="_blank" rel="nofollow sponsored noopener" style="display:inline-block;background:#2c3e50;color:#ffffff;padding:10px 20px;border-radius:6px;text-decoration:none;font-weight:bold;">Check Top Picks on Amazon India</a><p style="font-size:12px;color:#666;margin-top:8px;margin-bottom:0;">As an Amazon Associate, I earn from qualifying purchases.</p></div>')
    msg = f"Pothigai Edit Post #{post_num} Draft ({TODAY})" + NL + "Headline: " + title + NL + "Image: " + img + NL + "Reply YES to publish!"
    res = http_json(HTTPS + "api" + DOT + "telegram" + DOT + "org" + SLASH + "bot" + TG_TOKEN + SLASH + "sendMessage", {"chat_id": TG_CHAT_ID, "text": msg})
    msg_id = res.get("result", {}).get("message_id", 0)
    save_json("pending_post" + DOT + "json", {"status": "pending", "date": TODAY, "post_number": post_num, "topic": topic, "title": title, "image_url": img, "html_body": NL.join(parts), "prompt_message_id": msg_id})
    print(f"Sent Telegram preview for Post #{post_num}:", msg_id)
main()
