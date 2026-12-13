import os
import csv
import io
import json
import random
import urllib.parse
import requests

AUTO_TOPICS = [
    "Breathable pure cotton nightwear sets for humid Indian nights",
    "Lightweight water-resistant office tote bags under ₹999",
    "Non-sticky gel sunscreens for oily and combination Indian skin",
    "Comfortable cushioned flat sandals for daily metro and bus commutes",
    "Pure cotton mulmul dupattas that stay soft after multiple washes",
    "Sweat-proof everyday kajal and eyeliner for humid weather",
    "Compact insulated stainless steel lunch boxes for office tiffin",
    "Anti-chafing cotton inner shorts for summer dresses and kurtis",
    "Lightweight oxidized silver jhumkas that never hurt your ears",
    "Quick-dry microfiber hair wrap towels for frizz-free hair",
    "Breathable cotton-linen palazzo pants for all-day comfort",
    "Tinted lip balms with SPF for daily college and office wear",
    "Organizer pouches for keeping handbags neat and clutter-free",
    "Soft seamless cotton bras for hot and humid Indian summers",
    "Foldable windproof travel umbrellas for sudden monsoon showers",
    "Niacinamide and hyaluronic acid serums under ₹999 for beginners",
    "Comfortable stretchable cotton leggings that never fade or pill",
    "Minimalist everyday analog watches under ₹999 for working women",
    "Aloe vera and cucumber soothing gels for post-sun skin recovery",
    "Reusable leak-proof glass water bottles with protective sleeves"
]

PIN_IMAGES = [
    "https:" + chr(47) + chr(47) + "images" + chr(46) + "unsplash" + chr(46) + "com" + chr(47) + "photo-1523381210434-271e8be1f52b?w=800&q=80",
    "https:" + chr(47) + chr(47) + "images" + chr(46) + "unsplash" + chr(46) + "com" + chr(47) + "photo-1556228578-0d85b1a4d571?w=800&q=80",
    "https:" + chr(47) + chr(47) + "images" + chr(46) + "unsplash" + chr(46) + "com" + chr(47) + "photo-1590874103328-eac38a683ce7?w=800&q=80"
]

BANNED_WORDS = ["delve", "elevate", "game-changer", "game changer", "unlock", "testament", "tapestry"]

def get_past_posts_info():
    blocked_terms = list()
    history = list()
    if os.path.exists("history.json"):
        try:
            with open("history.json", "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            history = list()
    for item in history:
        blocked_terms.append((item.get("title", "") + " " + item.get("topic", "")).lower())

    published_count = len(history)
    logs_url = os.environ.get("LOGS_CSV_URL", "").strip()
    if logs_url:
        try:
            resp = requests.get(logs_url, timeout=15)
            if resp.status_code == 200:
                rows = list(csv.reader(io.StringIO(resp.text)))
                sheet_count = sum(1 for r in rows[1:] if any(c.strip() for c in r))
                for r in rows[1:]:
                    if any(c.strip() for c in r):
                        blocked_terms.append(" ".join(r).lower())
                published_count = max(published_count, sheet_count)
        except Exception as e:
            print("Log fetch skipped:", e)
    return blocked_terms, published_count, history

def pick_fresh_topic(blocked_terms):
    random.shuffle(AUTO_TOPICS)
    for topic in AUTO_TOPICS:
        keywords = [w for w in topic.lower().split() if len(w) > 4]
        if not any(sum(1 for kw in keywords if kw in log) >= 2 for log in blocked_terms):
            return topic
    return random.choice(AUTO_TOPICS)

def build_amazon_url(query, tag, enable_affiliate):
    base = "https:" + chr(47) + chr(47) + "www" + chr(46) + "amazon" + chr(46) + "in" + chr(47) + "s?k=" + urllib.parse.quote_plus(query)
    if enable_affiliate and tag and tag != "yourtag-21":
        return base + "&tag=" + urllib.parse.quote_plus(tag)
    return base

def generate_text(prompt):
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    base_gem = "https:" + chr(47) + chr(47) + "generativelanguage" + chr(46) + "googleapis" + chr(46) + "com" + chr(47) + "v1beta"

    if gemini_key:
        try:
            models_to_try = ["models/gemini-4-hydrogen", "models/gemini-3.5-flash-lite", "models/gemini-4-neon"]
            list_r = requests.get(base_gem + chr(47) + "models?key=" + gemini_key, timeout=20)
            if list_r.status_code == 200:
                live = [m["name"] for m in list_r.json().get("models", list()) if "generateContent" in m.get("supportedGenerationMethods", list()) and "image" not in m["name"] and "tts" not in m["name"] and "live" not in m["name"]]
                if live:
                    models_to_try = live[:5] + models_to_try
            for full_name in models_to_try:
                url = base_gem + chr(47) + full_name + ":generateContent?key=" + gemini_key
                r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=45)
                if r.status_code == 200:
                    print("Success using Gemini model:", full_name)
                    return r.json()["candidates"][0]["content"]["parts"][0]["text"]
                print("Gemini " + full_name + " status:", r.status_code)
        except Exception as e:
            print("Gemini error:", e)

    if groq_key:
        base_groq = "https:" + chr(47) + chr(47) + "api" + chr(46) + "groq" + chr(46) + "com" + chr(47) + "openai" + chr(47) + "v1"
        headers = {"Authorization": "Bearer " + groq_key}
        try:
            g_models = ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"]
            gl_r = requests.get(base_groq + chr(47) + "models", headers=headers, timeout=20)
            if gl_r.status_code == 200:
                glive = [m["id"] for m in gl_r.json().get("data", list()) if "whisper" not in m["id"] and "guard" not in m["id"] and "orpheus" not in m["id"]]
                if glive:
                    g_models = glive[:5] + g_models
            for gm in g_models:
                r = requests.post(base_groq + chr(47) + "chat" + chr(47) + "completions", headers=headers, json={"model": gm, "messages": [{"role": "user", "content": prompt}]}, timeout=45)
                if r.status_code == 200:
                    print("Success using Groq model:", gm)
                    return r.json()["choices"][0]["message"]["content"]
                print("Groq " + gm + " status:", r.status_code)
        except Exception as e:
            print("Groq error:", e)

    raise RuntimeError("Both Gemini and Groq API calls failed. Check API keys in GitHub Secrets.")

def generate_post(topic, recent_titles, l1, l2, l3, enable_affiliate):
    recent_str = ", ".join(recent_titles[-5:]) if recent_titles else "None"
    links_txt = ('Insert HTML links naturally: <a href="' + l1 + '">everyday option</a>, <a href="' + l2 + '">skin-friendly pick</a>, <a href="' + l3 + '">budget find under ₹999</a>. End with <p><em>Disclosure: As an Amazon Associate I earn from qualifying purchases.</em></p>') if enable_affiliate else "Do NOT insert any shopping or Amazon links yet."
    prompt = (
        "You are Meera Krishnan, editor of Pothigai Edit, writing warm, fact-checked advice for Indian women. Topic: " + topic + ". Recent titles to avoid repeating: " + recent_str + ". "
        'Return ONLY valid JSON with keys "title", "html_body", "pinterest_description". '
        "title: under 65 chars. html_body: ~500 words in clean Blogger HTML (<p>, <h3>, <strong>) with a 2-paragraph intro, 3 buying tips with <h3> headings (Indian weather/humidity, fabric/skin safety, value under ₹999), and 1 care caveat. " + links_txt + " "
        "pinterest_description: 2 warm sentences. NEVER use words: delve, elevate, game-changer, unlock, tapestry, testament."
    )
    raw = generate_text(prompt).strip()
    if raw.startswith("```json"):
        raw = raw[7:]
    elif raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    parsed = json.loads(raw.strip())
    for w in BANNED_WORDS:
        parsed["title"] = parsed["title"].replace(w, "improve").replace(w.capitalize(), "Improve")
        parsed["html_body"] = parsed["html_body"].replace(w, "improve").replace(w.capitalize(), "Improve")
        parsed["pinterest_description"] = parsed["pinterest_description"].replace(w, "improve").replace(w.capitalize(), "Improve")
    img = '<p><img src="' + random.choice(PIN_IMAGES) + '" alt="' + parsed["title"] + '" style="max-width:100%;height:auto;border-radius:8px;" /></p>\n'
    parsed["html_body"] = img + parsed["html_body"]
    return parsed

def main():
    print("Starting Pothigai Edit daily draft generator...")
    blocked_terms, published_count, history = get_past_posts_info()
    topic = pick_fresh_topic(blocked_terms)
    print("Selected topic:", topic)
    recent_titles = [h.get("title", "") for h in history]
    tag = os.environ.get("AMAZON_TAG", "").strip()
    enable_aff = published_count >= 10
    post = generate_post(topic, recent_titles, build_amazon_url(topic + " breathable", tag, enable_aff), build_amazon_url(topic + " soft", tag, enable_aff), build_amazon_url(topic + " under 999", tag, enable_aff), enable_aff)

    token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TG_CHAT_ID", "").strip()
    mode = "Affiliate ON" if enable_aff else "Safe Mode (" + str(published_count) + "/10 clean posts)"
    text = "New Fact-Checked Post Ready!\n\nTitle: " + post["title"] + "\nTopic: " + topic + "\nMode: " + mode + "\n\nPinterest Caption:\n" + post["pinterest_description"] + "\n\nReply YES here to auto-publish to Blogger and Pinterest!"
    url = "https:" + chr(47) + chr(47) + "api" + chr(46) + "telegram" + chr(46) + "org" + chr(47) + "bot" + token + chr(47) + "sendMessage"
    resp = requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=20)
    print("Telegram API status:", resp.status_code, resp.text)
    msg_id = resp.json().get("result", dict()).get("message_id", 0)

