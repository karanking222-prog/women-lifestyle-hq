import os, json, urllib.request, urllib.parse, urllib.error
from datetime import datetime, timezone, timedelta
IST = timezone(timedelta(hours=5, minutes=30))
TODAY = datetime.now(IST).strftime("%Y-%m-%d")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GROQ_KEY = os.environ.get("GROQ_API_KEY", "").strip()
TG_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "").strip()
DOT, SLASH, NL = chr(46), chr(47), chr(10)
HTTPS = "https:" + SLASH + SLASH
TOPICS = [
    "breathable pure cotton kurta sets under Rs 999 for humid Indian office commutes",
    "lightweight anti-tarnish everyday jhumkas and studs under Rs 499 for college and work",
    "structured canvas and faux-leather tote bags under Rs 999 that fit a tiffin and umbrella",
    "soft modal and cotton nightwear sets under Rs 799 for hot Indian nights",
    "sweat-proof tinted sunscreen and compact powder combos under Rs 699 for Indian weather",
    "ergonomic cushioned kolhapuri and mule flats under Rs 899 for long walking days",
    "handloom cotton dupattas and stoles under Rs 599 to elevate plain daily kurtis",
    "insulated leak-proof stainless steel lunch boxes and flasks under Rs 799 for office bags",
    "gentle sulphate-free hair serums and frizz control creams under Rs 599 for monsoon humidity",
    "minimalist analog watches with comfortable straps under Rs 999 for daily wear",
    "organizer pouches and jewelry travel cases under Rs 499 to declutter handbags",
    "pure cotton block-print bedsheets and cushion covers under Rs 999 for instant room refresh"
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
def pick_topic(history):
    used = {x.get("topic", "").lower() for x in history if isinstance(x, dict)}
    return next((t for t in TOPICS if t.lower() not in used), f"practical everyday Indian women wardrobe essentials under Rs 999 ({TODAY})")
def get_image(query, history):
    used = {x.get("image_url", "") for x in history if isinstance(x, dict)}
    q_low = query.lower()
    if "kurta" in q_low or "dupatta" in q_low or "cotton" in q_low: kw = "salwar kameez kurta cotton"
    elif "jhumka" in q_low or "earring" in q_low or "jewelry" in q_low: kw = "indian gold jhumka earrings"
    elif "tote" in q_low or "bag" in q_low or "pouch" in q_low: kw = "canvas tote handbag"
    elif "kolhapuri" in q_low or "flat" in q_low or "mule" in q_low: kw = "kolhapuri chappal leather sandals"
    elif "sunscreen" in q_low or "serum" in q_low: kw = "skincare bottle cosmetic"
    elif "lunch" in q_low or "flask" in q_low: kw = "stainless steel tiffin lunch box"
    elif "watch" in q_low: kw = "analog wristwatch leather strap"
    else: kw = "indian handloom textile"
    api = HTTPS + "commons" + DOT + "wikimedia" + DOT + "org" + SLASH + "w" + SLASH + "api" + DOT + "php?action=query&generator=search&gsrsearch=" + urllib.parse.quote(kw) + "&gsrnamespace=6&gsrlimit=15&prop=imageinfo&iiprop=url&iiurlwidth=900&format=json"
    try:
        for p in http_json(api).get("query", {}).get("pages", {}).values():
            thumb = p.get("imageinfo", [{}]).get("thumburl", "")
            if thumb and thumb.lower().endswith((".jpg", ".jpeg", ".png")) and thumb not in used: return thumb
    except Exception as e: print("Image lookup note:", e)
    return HTTPS + "upload" + DOT + "wikimedia" + DOT + "org" + SLASH + "wikipedia" + SLASH + "commons" + SLASH + "thumb" + SLASH + "8" + SLASH + "8c" + SLASH + "Chanderi_silk_fabric" + DOT + "jpg" + SLASH + "900px-Chanderi_silk_fabric" + DOT + "jpg"
def generate_article(topic):
    prompt = f"You are Meera Krishnan, editor of Pothigai Edit, a practical Indian women's lifestyle blog. Write a grounded buying guide about: {topic}. Focus on Indian weather, daily commutes, durability, and value under Rs 999. Do NOT include any affiliate links, URLs, or coupon codes. Never use: {', '.join(BANNED)}. Return ONLY raw JSON with keys: title, intro, sections (list of 3 objects with heading and body), care_caveat, checklist (list of 4 short strings)."
    if GEMINI_KEY:
        try:
            mdata = http_json(HTTPS + "generativelanguage" + DOT + "googleapis" + DOT + "com" + SLASH + "v1beta" + SLASH + "models?key=" + GEMINI_KEY)
            models = [m["name"].replace("models/", "") for m in mdata.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", []) and "flash" in m["name"].lower()] or ["gemini-2.5-flash", "gemini-2.0-flash"]
            for m in models[:3]:
                try:
                    res = http_json(HTTPS + "generativelanguage" + DOT + "googleapis" + DOT + "com" + SLASH + "v1beta" + SLASH + "models" + SLASH + m + ":generateContent?key=" + GEMINI_KEY, {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7}})
                    return extract_json(res["candidates"][0]["content"]["parts"][0]["text"])
                except Exception as e: print(f"Gemini {m} error:", e)
        except Exception as e: print("Gemini list error:", e)
    if GROQ_KEY:
        try:
            mres = http_json(HTTPS + "api" + DOT + "groq" + DOT + "com" + SLASH + "openai" + SLASH + "v1" + SLASH + "models", headers={"Authorization": "Bearer " + GROQ_KEY})
            models = [m["id"] for m in mres.get("data", []) if any(k in m["id"].lower() for k in ["llama", "gemma", "qwen", "mixtral"]) and "guard" not in m["id"].lower() and "whisper" not in m["id"].lower()]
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
    print("Starting Pothigai Edit for:", TODAY)
    history = load_json("history.json", [])
    if any(isinstance(h, dict) and h.get("date") == TODAY for h in history):
        print("Already logged today:", TODAY)
        return
    topic = pick_topic(history)
    art = generate_article(topic)
    img = get_image(topic, history)
    title, intro = clean(art.get("title", "Smart Everyday Picks Under Rs 999")), clean(art.get("intro", ""))
    caveat = clean(art.get("care_caveat", "Check fabric wash tags and return policies before ordering."))
    checklist = [clean(c) for c in art.get("checklist", [])]
    parts = [f'<p><img src="{img}" alt="{title}" style="width:100%;max-width:900px;border-radius:10px;"/></p>', f"<p>{intro}</p>"]
    for i, s in enumerate(art.get("sections", []), 1): parts.append(f"<h3>{i}. {clean(s.get('heading', f'Tip {i}'))}</h3><p>{clean(s.get('body', ''))}</p>")
    parts.append(f"<h3>Care Caveat</h3><p>{caveat}</p>")
    if checklist: parts.append('<div style="background:#fdf6f0;padding:14px;border-radius:8px;margin-top:16px;"><strong>Quick Buyer Checklist:</strong><ul>' + "".join(f"<li>{x}</li>" for x in checklist) + "</ul></div>")
    msg = "Pothigai Edit Draft (" + TODAY + ")" + NL + "Headline - " + title + NL + "Reply YES to publish!"
    res = http_json(HTTPS + "api" + DOT + "telegram" + DOT + "org" + SLASH + "bot" + TG_TOKEN + SLASH + "sendMessage", {"chat_id": TG_CHAT_ID, "text": msg})
    msg_id = res.get("result", {}).get("message_id", 0)
    save_json("pending_post.json", {"status": "pending", "date": TODAY, "topic": topic, "title": title, "image_url": img, "html_body": NL.join(parts), "prompt_message_id": msg_id})
    print("Sent Telegram preview:", msg_id)
main()
