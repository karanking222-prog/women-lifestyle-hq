import os
import csv
import io
import json
import random
import smtplib
import urllib.parse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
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

BANNED_WORDS = ["delve", "elevate", "game-changer", "game changer", "unlock", "testament", "tapestry"]


def get_logs_info():
    logs_url = os.environ.get("LOGS_CSV_URL", "").strip()
    blocked_terms = []
    published_count = 0

    if not logs_url:
        return blocked_terms, published_count

    try:
        resp = requests.get(logs_url, timeout=15)
        if resp.status_code == 200:
            reader = csv.reader(io.StringIO(resp.text))
            rows = list(reader)
            for row in rows[1:]:
                if any(cell.strip() for cell in row):
                    published_count += 1
                    row_text = " ".join(row).lower()
                    blocked_terms.append(row_text)
    except Exception as e:
        print("Log fetch skipped:", e)

    return blocked_terms, published_count


def pick_fresh_topic(blocked_terms):
    random.shuffle(AUTO_TOPICS)
    for topic in AUTO_TOPICS:
        keywords = [w for w in topic.lower().split() if len(w) > 4]
        already_used = any(
            sum(1 for kw in keywords if kw in log_entry) >= 3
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
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7}
    }
    resp = requests.post(url, json=payload, timeout=45)
    resp.raise_for_status()
    data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


def generate_with_groq(prompt, api_key):
    url = "https:" + chr(47) + chr(47) + "api" + chr(46) + "groq" + chr(46) + "com" + chr(47) + "openai" + chr(47) + "v1" + chr(47) + "chat" + chr(47) + "completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=45)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def clean_banned_words(text):
    for word in BANNED_WORDS:
        text = text.replace(word, "improve").replace(word.capitalize(), "Improve")
    return text


def generate_post_content(topic, link1, link2, link3, gumroad_link, enable_affiliate):
    link_instruction = (
        f'- Insert these exact HTML links naturally inside the 3 tips: '
        f'<a href="{link1}" target="_blank" rel="nofollow noopener">everyday option</a>, '
        f'<a href="{link2}" target="_blank" rel="nofollow noopener">skin-friendly pick</a>, and '
        f'<a href="{link3}" target="_blank" rel="nofollow noopener">budget find under ₹999</a>.'
        if enable_affiliate else
        '- Do NOT insert any shopping or Amazon links yet. Focus purely on helpful buying advice.'
    )

    gumroad_instruction = (
        f'- Near the end, add a helpful callout linking to <a href="{gumroad_link}" target="_blank" rel="nofollow noopener">our Smart Shopping Checklist</a>.'
        if gumroad_link else
        '- Near the end, add a warm closing tip on keeping a monthly shopping checklist to avoid impulse buys.'
    )

    prompt = f"""
You are Meera Krishnan, editor of Pothigai Edit, writing warm, practical lifestyle advice for Indian women.
Topic: {topic}

Return ONLY valid JSON with exact keys: "title", "html_body", "pinterest_description".
Rules:
1. "title": Catchy, helpful blog post title under 65 characters.
2. "html_body": Around 500 words in clean Blogger HTML (<p>, <h3>, <ul>, <li>, <strong> only—no <html>, <head>, or markdown backticks).
   - Include an engaging 2-paragraph intro tailored to daily life in India.
   - Include 3 practical buying tips with <h3> headings focusing on: (1) Indian weather/humidity, (2) fabric or skin type comfort, and (3) real value under ₹999.
   - Include 1 short caveat paragraph on care/returns.
   {link_instruction}
   {gumroad_instruction}
   {"- End with: <p><em>Disclosure: As an Amazon Associate I earn from qualifying purchases.</em></p>" if enable_affiliate else ""}
3. "pinterest_description": Exactly 2 sentences inviting Indian women to save this guide.
4. NEVER use the words: delve, elevate, game-changer, unlock, tapestry, or testament.
"""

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
    parsed["title"] = clean_banned_words(parsed["title"])
    parsed["html_body"] = clean_banned_words(parsed["html_body"])
    parsed["pinterest_description"] = clean_banned_words(parsed["pinterest_description"])
    return parsed


def send_to_blogger_via_brevo(title, html_body):
    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_pass = os.environ.get("SMTP_PASS", "").strip()
    smtp_from = os.environ.get("SMTP_FROM", "").strip()
    blogger_email = os.environ.get("BLOGGER_DRAFT_EMAIL", "").strip()

    msg = MIMEMultipart("alternative")
    msg["Subject"] = title
    msg["From"] = smtp_from
    msg["To"] = blogger_email
    msg.attach(MIMEText(html_body, "html"))

    smtp_host = "smtp-relay" + chr(46) + "brevo" + chr(46) + "com"
    with smtplib.SMTP(smtp_host, 587, timeout=30) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.sendmail(smtp_from, [blogger_email], msg.as_string())
    print("Sent draft to Blogger successfully!")


def send_telegram_alert(title, topic, pinterest_desc, published_count, enable_affiliate):
    token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TG_CHAT_ID", "").strip()
    if not token or not chat_id:
        return

    mode_text = "Affiliate Links ON" if enable_affiliate else f"Safe Mode ({published_count}/10 clean posts before affiliate links)"
    text = (
        f"✨ *New Pothigai Edit Draft Ready in Blogger!*\n\n"
        f"*Title:* {title}\n"
        f"*Topic:* {topic}\n"
        f"*Status:* {mode_text}\n\n"
        f"📌 *Pinterest Description (Copy & Paste):*\n{pinterest_desc}\n\n"
        f"👉 *Your Action:* Open Blogger -> Drafts -> Review & tap *Publish*!"
    )

    url = "https:" + chr(47) + chr(47) + "api" + chr(46) + "telegram" + chr(46) + "org" + chr(47) + "bot" + token + chr(47) + "sendMessage"
    requests.post(url, json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}, timeout=20)
    print("Sent Telegram notification!")


def main():
    blocked_terms, published_count = get_logs_info()
    topic = pick_fresh_topic(blocked_terms)
