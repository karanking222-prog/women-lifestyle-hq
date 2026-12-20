import os
import json
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
TODAY = datetime.now(IST).strftime("%Y-%m-%d")

GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GROQ_KEY = os.environ.get("GROQ_API_KEY", "").strip()
TG_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "").strip()

DOT = chr(46)
SLASH = chr(47)
NL = chr(10)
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


def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def http_json(url, payload=None, headers=None):
    hdrs = {"User-Agent": "PothigaiEditBot/1.0"}
    if payload is not None:
        hdrs["Content-Type"] = "application/json"
    if headers:
        hdrs.update(headers)
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"HTTP {e.code}: {err_body[:300]}")


def extract_json(text):
    clean = text.strip()
    if clean.startswith("```"):
        lines = [ln for ln in clean.splitlines() if not ln.strip().startswith("```")]
        clean = NL.join(lines).strip()
    start = clean.find("{")
    end = clean.rfind("}")
    if start != -1 and end != -1:
        clean = clean[start:end + 1]
    return json.loads(clean)


def pick_topic(history):
    used = {item.get("topic", "").lower() for item in history if isinstance(item, dict)}
    for t in TOPICS:
        if t.lower() not in used:
            return t
    return f"practical everyday Indian women wardrobe and lifestyle essentials under Rs 999 ({TODAY})"


def get_wikimedia_image(query, history):
    used_imgs = {item.get("image_url", "") for item in history if isinstance(item, dict)}
    words = [w for w in query.split() if len(w) > 3 and w.lower() not in {"under", "indian", "women", "daily", "with"}][:3]
    search_q = " ".join(words) if words else "cotton textile fashion"
    api = (
        HTTPS + "commons" + DOT + "wikimedia" + DOT + "org" + SLASH + "w" + SLASH + "api" + DOT + "php"
        + "?action=query&generator=search&gsrsearch=" + urllib.parse.quote(search_q)
        + "&gsrnamespace=6&gsrlimit=10&prop=imageinfo&iiprop=url&iiurlwidth=900&format=json"
    )
    try:
        res = http_json(api)
        pages = res.get("query", {}).get("pages", {})
        for p in pages.values():
            info = p.get("imageinfo", [{}])[0]
            thumb = info.get("thumburl") or info.get("url", "")
            if thumb and thumb.lower().endswith((".jpg", ".jpeg", ".png")) and thumb not in used_imgs:
                return thumb
    except Exception as e:
        print("Wikimedia lookup note:", e)
    return HTTPS + "images" + DOT + "pexels" + DOT + "com" + SLASH + "photos" + SLASH + "1078973" + SLASH + "pexels-photo-1078973" + DOT + "jpeg?auto=compress&cs=tinysrgb&w=900"


def generate_article(topic):
    prompt = (
        "You are Meera Krishnan, editor of Pothigai Edit, a practical Indian women's lifestyle and budget shopping blog. "
        f"Write a helpful, grounded buying guide about: {topic}. "
        "Focus on Indian weather, daily commutes, durability, and value under Rs 999. "
        "Do NOT include any affiliate links, URLs, or brand coupon codes. "
        f"Never use these words: {', '.join(BANNED)}. "
        "Return ONLY raw JSON (no markdown fences) with keys: title, intro, sections (list of 3 objects with heading and body), care_caveat, checklist (list of 4 short strings)."
    )

    if GEMINI_KEY:
        try:
            list_url = HTTPS + "generativelanguage" + DOT + "googleapis" + DOT + "com" + SLASH + "v1beta" + SLASH + "models?key=" + GEMINI_KEY
            mdata = http_json(list_url)
            flash_models = [
                m["name"].replace("models/", "")
                for m in mdata.get("models", [])
                if "generateContent" in m.get("supportedGenerationMethods", []) and "flash" in m["name"].lower()
            ]
            if not flash_models:
                flash_models = ["gemini-2.5-flash", "gemini-2.0-flash"]
            for model in flash_models[:3]:
                try:
                    url = HTTPS + "generativelanguage" + DOT + "googleapis" + DOT + "com" + SLASH + "v1beta" + SLASH + "models" + SLASH + model + ":generateContent?key=" + GEMINI_KEY
                    res = http_json(url, {
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"temperature": 0.7}
                    })
                    raw = res["candidates"][0]["content"]["parts"][0]["text"]
                    return extract_json(raw)
                except Exception as e:
                    print(f"Gemini {model} error:", e)
        except Exception as e:
            print("Gemini model list error:", e)

    if GROQ_KEY:
        try:
            models_url = HTTPS + "api" + DOT + "groq" + DOT + "com" + SLASH + "openai" + SLASH + "v1" + SLASH + "models"
            mres = http_json(models_url, headers={"Authorization": "Bearer " + GROQ_KEY})
            candidates = [
                m["id"] for m in mres.get("data", [])
                if any(k in m["id"].lower() for k in ["llama", "gemma", "qwen", "mixtral"]) and "guard" not in m["id"].lower() and "whisper" not in m["id"].lower()
            ]
            for model_id in candidates[:3]:
                try:
                    chat_url = HTTPS + "api" + DOT + "groq" + DOT + "com" + SLASH + "openai" + SLASH + "v1" + SLASH + "chat" + SLASH + "completions"
                    res = http_json(chat_url, {
                        "model": model_id,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.7
                    }, headers={"Authorization": "Bearer " + GROQ_KEY})
                    raw = res["choices"][0]["message"]["content"]
                    return extract_json(raw)
                except Exception as e:
                    print(f"Groq {model_id} error:", e)
        except Exception as e:
            print("Groq model list error:", e)

    raise RuntimeError("Both Gemini and Groq failed to generate content.")


def clean_text(text):
    out = str(text)
    for b in BANNED:
        out = out.replace(b, "").replace(b.capitalize(), "")
    return out.strip()


def send_telegram(text):
    url = HTTPS + "api" + DOT + "telegram" + DOT + "org" + SLASH + "bot" + TG_TOKEN + SLASH + "sendMessage"
    res = http_json(url, {"chat_id": TG_CHAT_ID, "text": text})
    return res.get("result", {}).get("message_id", 0)


def main():
    print("Starting Pothigai Edit generator for IST date:", TODAY)
    history = load_json("history.json", [])
    if any(isinstance(h, dict) and h.get("date") == TODAY for h in history):
        print("Post already logged for today:", TODAY)
        return

    topic = pick_topic(history)
    print("Selected topic:", topic)
    art = generate_article(topic)
    img_url = get_wikimedia_image(topic, history)

    title = clean_text(art.get("title", "Smart Everyday Picks Under Rs 999"))
    intro = clean_text(art.get("intro", ""))
    sections = art.get("sections", [])
    caveat = clean_text(art.get("care_caveat", "Always check fabric wash tags and seller return policies before ordering."))
    checklist = [clean_text(c) for c in art.get("checklist", [])]

    html_parts = [
        f'<p><img src="{img_url}" alt="{title}" style="width:100%;max-width:900px;border-radius:10px;"/></p>',
        f"<p>{intro}</p>"
    ]
    for idx, sec in enumerate(sections, 1):
        h = clean_text(sec.get("heading", f"Tip {idx}"))
        b = clean_text(sec.get("body", ""))
        html_parts.append(f"<h3>{idx}. {h}</h3><p>{b}</p>")

    html_parts.append(f"<h3>Care Caveat</h3><p>{caveat}</p>")
    if checklist:
        items = "".join(f"<li>{item}</li>" for item in checklist)
        html_parts.append(f'<div style="background:#fdf6f0;padding:14px;border-radius:8px;margin-top:16px;"><strong>Quick Buyer Checklist:</strong><ul>{items}</ul></div>')

    html_body = NL.join(html_parts)
    msg = (
        f"Pothigai Edit Draft Ready ({TODAY})" + NL + NL +
        f"Title: {title}" + NL +
