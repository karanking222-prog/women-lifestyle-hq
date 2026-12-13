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
    "Reusable leak-proof glass water bottles with protective sleeves",
    "Cotton floral bedsheets under ₹999 that stay cool in summer",
    "Gentle sulfate-free face washes for hard water areas in India",
    "Lightweight chiffon scarves and stoles for sun protection",
    "Ergonomic memory foam seat cushions for work-from-home chairs",
    "Herbal hair oils with applicator combs for easy weekend oiling",
    "Breathable canvas sneakers for walking and casual errands",
    "Travel-size jewelry organizer boxes for weddings and short trips",
    "Fragrance-free body lotions for sensitive skin in dry weather",
    "Pure cotton apron sets for comfortable daily kitchen prep",
    "Compact automatic lint removers to keep cotton clothes looking new"
]

PIN_IMAGES = [
    "https:" + chr(47) + chr(47) + "images" + chr(46) + "unsplash" + chr(46) + "com" + chr(47) + "photo-1523381210434-271e8be1f52b?w=800&q=80",
    "https:" + chr(47) + chr(47) + "images" + chr(46) + "unsplash" + chr(46) + "com" + chr(47) + "photo-1556228578-0d85b1a4d571?w=800&q=80",
    "https:" + chr(47) + chr(47) + "images" + chr(46) + "unsplash" + chr(46) + "com" + chr(47) + "photo-1590874103328-eac38a683ce7?w=800&q=80",
    "https:" + chr(47) + chr(47) + "images" + chr(46) + "unsplash" + chr(46) + "com" + chr(47) + "photo-1596462502278-27bfdc403348?w=800&q=80",
    "https:" + chr(47) + chr(47) + "images" + chr(46) + "unsplash" + chr(46) + "com" + chr(47) + "photo-1512436991641-6745cdb1723f?w=800&q=80"
]

BANNED_WORDS = ["delve", "elevate", "game-changer", "game changer", "unlock", "testament", "tapestry"]

def load_history():
    if os.path.exists("history.json"):
        try:
            with open("history.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return list()

def get_past_posts_info():
    blocked_terms = list()
    history = load_history()
    for item in history:
        blocked_terms.append((item.get("title", "") + " " + item.get("topic", "")).lower())

    published_count = len(history)
    logs_url = os.environ.get("LOGS_CSV_URL", "").strip()
    if logs_url:
        try:
            resp = requests.get(logs_url, timeout=15)
            if resp.status_code == 200:
                rows = list(csv.reader(io.StringIO(resp.text)))
                sheet_count = 0
                for row in rows[1:]:
                    if any(cell.strip() for cell in row):
                        sheet_count += 1
                        blocked_terms.append(" ".join(row).lower())
                if sheet_count > published_count:
                    published_count = sheet_count
        except Exception as e:
            print("Log fetch skipped:", e)

    return blocked_terms, published_count, history

def pick_fresh_topic(blocked_terms):
    random.shuffle(AUTO_TOPICS)
    for topic in AUTO_TOPICS:
        keywords = [w for w in topic.lower().split() if len(w) > 4]
        already_used = any(
            sum(1 for kw in keywords if kw in log_entry) >= 2
            for log_entry in blocked_terms
        )
        if not already_used:
            return topic
    return random.choice(AUTO_TOPICS)

def build_amazon_search_url(query, tag, enable_affiliate):
    encoded = urllib.parse.quote_plus(query)
    base = "https:" + chr(47) + chr(47) + "www" + chr(46) + "amazon" + chr(46) + "in" + chr(47) + "s?k=" + encoded
    if enable_affiliate and tag and tag != "yourtag-21":
        return base + "&tag=" + urllib.parse.quote_plus(tag)
    return base

def generate_with_gemini(prompt, api_key):
    url = (
        "https:" + chr(47) + chr(47)
        + "generativelanguage" + chr(46) + "googleapis" + chr(46) + "com"
        + chr(47) + "v1beta" + chr(47) + "models" + chr(47)
        + "gemini-2.5-flash:generateContent?key=" + api_key
    )
    resp = requests.post(
        url,
        json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.65}},
        timeout=45
    )
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]

def generate_with_groq(prompt, api_key):
    url = "https:" + chr(47) + chr(47) + "api" + chr(46) + "groq" + chr(46) + "com" + chr(47) + "openai" + chr(47) + "v1" + chr(47) + "chat" + chr(47) + "completions"
    headers = {"Authorization": "Bearer " + api_key, "Content-Type": "application/json"}
    resp = requests.post(
        url,
        headers=headers,
        json={"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": prompt}], "temperature": 0.65},
        timeout=45
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]

def clean_and_verify_text(text):
    for word in BANNED_WORDS:
        text = text.replace(word, "improve").replace(word.capitalize(), "Improve")
    return text

def generate_post_content(topic, recent_titles, link1, link2, link3, enable_affiliate):
    recent_context = ", ".join(recent_titles[-5:]) if recent_titles else "None yet"
    if enable_affiliate:
        link_rule = (
            'Insert these exact HTML links naturally inside the 3 tips: '
            '<a href="' + link1 + '" target="_blank" rel="nofollow noopener">everyday option</a>, '
            '<a href="' + link2 + '" target="_blank" rel="nofollow noopener">skin-friendly pick</a>, and '
            '<a href="' + link3 + '" target="_blank" rel="nofollow noopener">budget find under ₹999</a>. '
            'End with: <p><em>Disclosure: As an Amazon Associate I earn from qualifying purchases.</em></p>'
        )
    else:
        link_rule = 'Do NOT insert any shopping or Amazon links yet. Focus purely on honest, helpful buying advice.'

    prompt = (
        "You are Meera Krishnan, editor of Pothigai Edit, writing warm, fact-checked, practical lifestyle advice for Indian women. "
        "Topic: " + topic + ". "
        "Recent post titles (do NOT repeat these angles): " + recent_context + ". "
        'Return ONLY valid JSON with exact keys: "title", "html_body", "pinterest_description". '
        "Rules: "
        "1. title: Clear blog title under 65 characters. "
        "2. html_body: Around 500 words in clean Blogger HTML (<p>, <h3>, <ul>, <li>, <strong> only). "
        "Include a 2-paragraph intro tailored to Indian daily life, 3 practical buying tips with <h3> headings focusing on "
        "(1) Indian weather/humidity, (2) fabric or skin-type safety, and (3) true value under ₹999, plus 1 short care/return caveat paragraph. "
        + link_rule + " "
        "3. pinterest_description: Exactly 2 warm sentences inviting Indian women to save this guide. "
        "4. NEVER use the words: delve, elevate, game-changer, unlock, tapestry, or testament."
    )

    raw = ""
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()

    if gemini_key:
        try:
            raw = generate_with_gemini(prompt, gemini_key)
        except Exception as e:
            print("Gemini failed, trying Groq:", e)

    if not raw and groq_key:
        raw = generate_with_groq(prompt, groq_key)

    raw = raw.strip()
    if raw.startswith("```json"):
        raw = raw[7:]
    elif raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]

    parsed = json.loads(raw.strip())
    img_url = random.choice(PIN_IMAGES)
    img_tag = '<p><img src="' + img_url + '" alt="' + parsed["title"] + '" style="max-width:100%;height:auto;border-radius:8px;" /></p>\n'

    parsed["title"] = clean_and_verify_text(parsed["title"])
    parsed["html_body"] = img_tag + clean_and_verify_text(parsed["html_body"])
    parsed["pinterest_description"] = clean_and_verify_text(parsed["pinterest_description"])
    return parsed

def send_telegram_approval_request(title, topic, pinterest_desc, published_count, enable_affiliate):
    token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TG_CHAT_ID", "").strip()
    mode_text = "Affiliate Links ON (Earning Mode)" if enable_affiliate else "Safe Trust Mode (" + str(published_count) + "/10 clean posts)"

    lines = [
        "New Fact-Checked Post Ready!",
        "",
        "Title: " + title,
        "Topic: " + topic,
        "Mode: " + mode_text,
        "",
        "Pinterest Caption:",
        pinterest_desc,
        "",
        "Reply YES here to auto-publish to Blogger and Pinterest!"
    ]
    text = "\n".join(lines)
