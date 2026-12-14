import os, json, re, random, datetime, urllib.request, urllib.parse

DOT, SL = chr(46), chr(47)
HTTPS = "https:" + SL + SL
UA = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
TOPICS = [
    ("Breathable cotton-linen dupattas for daily office commutes under 999", "cotton linen dupatta"),
    ("Anti-chafing cotton thigh bands and shorts for humid Indian summers", "cotton anti chafing shorts"),
    ("Lightweight block-print cotton tote bags for everyday work carry under 999", "cotton tote bag women"),
    ("Sweat-wicking cotton ankle socks for long walking commutes under 499", "cotton ankle socks women"),
    ("Unlined breathable cotton camisoles for layering under sheer kurtis", "pure cotton camisole women"),
    ("Wide-brim foldable cotton sun hats for harsh Indian afternoon commutes", "cotton sun hat women"),
    ("Soft mulmul cotton scarves for sun and dust protection on two-wheelers", "mulmul cotton scarf"),
    ("Minimalist sweat-resistant everyday watch straps for humid weather", "silicone nylon watch strap women"),
    ("Breathable bamboo-cotton handkerchiefs and face towels for oily skin", "bamboo cotton face towel"),
    ("Comfortable cushioned flat sandals for monsoon and daily office walks under 999", "women flat sandals daily wear"),
    ("Pure cotton nightsuits with pockets for hot Indian summer nights under 999", "pure cotton night suit women"),
    ("Lightweight canvas crossbody slings for hands-free errands under 799", "canvas crossbody bag women")
]
BANNED = ["delve", "elevate", "game-changer", "game changer", "unlock", "tapestry", "testament"]

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def clean_text(t):
    for w in BANNED:
        t = re.sub(r"\b" + re.escape(w) + r"\b", "improve", t, flags=re.I)
    return t

def call_ai(topic):
    prompt = (
        f"Write a warm, practical 450-word blog post by Meera Krishnan for Indian women on: {topic}. "
        "Focus on humid Indian weather, fabric breathability, skin safety, wash care, return windows, and value under Rs 999. "
        "Return strict JSON with keys: title, intro, tip1_h, tip1_b, tip2_h, tip2_b, tip3_h, tip3_b, caveat, checklist (list of 4 short items). "
        "No markdown, no banned AI buzzwords."
    )
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        try:
            url = HTTPS + "api" + DOT + "groq" + DOT + "com" + SL + "openai" + SL + "v1" + SL + "chat" + SL + "completions"
            body = json.dumps({"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": prompt}], "response_format": {"type": "json_object"}}).encode()
            hdrs = dict(UA, Authorization=f"Bearer {groq_key}")
            req = urllib.request.Request(url, data=body, headers=hdrs)
            res = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
            return json.loads(res["choices"][0]["message"]["content"])
        except Exception as e:
            print("Groq skipped:", e)
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    for m in ["gemini-2.5-flash-lite", "gemini-2.5-flash", "gemini-2.0-flash"]:
        try:
            url = HTTPS + "generativelanguage" + DOT + "googleapis" + DOT + "com" + SL + "v1beta" + SL + "models" + SL + m + ":generateContent?key=" + gem_key
            body = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json"}}).encode()
            req = urllib.request.Request(url, data=body, headers=UA)
            res = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
            return json.loads(res["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e:
            print(m, "skipped:", e)
    raise RuntimeError("All AI models failed")

def build_links(kw, post_num):
    q = urllib.parse.quote_plus(kw)
    hy = kw.replace(" ", "-")
    myntra = HTTPS + "www" + DOT + "myntra" + DOT + "com" + SL + hy
    nykaa = HTTPS + "www" + DOT + "nykaafashion" + DOT + "com" + SL + "catalogsearch" + SL + "result?q=" + q
    flipkart = HTTPS + "www" + DOT + "flipkart" + DOT + "com" + SL + "search?q=" + q
    tag = os.environ.get("AMAZON_TAG", "").strip()
    if post_num >= 11 and tag and "yourtag" not in tag:
        amz = HTTPS + "www" + DOT + "amazon" + DOT + "in" + SL + "s?k=" + q + "&tag=" + tag
        return (
            f'<p><strong>Compare prices under ₹999:</strong> <a href="{amz}">Check on Amazon India</a> | '
            f'<a href="{myntra}">Browse on Myntra</a> | <a href="{nykaa}">Explore on Nykaa Fashion</a></p>'
            '<p><em>Disclosure: As an Amazon Associate I earn from qualifying purchases.</em></p>'
        )
    return (
        f'<p><strong>Compare prices under ₹999:</strong> <a href="{myntra}">Browse on Myntra</a> | '
        f'<a href="{nykaa}">Explore on Nykaa Fashion</a> | <a href="{flipkart}">Check on Flipkart</a></p>'
    )

def main():
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    today = datetime.datetime.now(ist).strftime("%Y-%m-%d")
    history = load_json("history.json", [])
    used = {h.get("topic", "") for h in history}
    choices = [t for t in TOPICS if t[0] not in used] or TOPICS
    topic, kw = random.choice(choices)
    data = call_ai(topic)
    post_num = len(history) + 1
    title = clean_text(data["title"])
    items = "".join(f"<li>{clean_text(i)}</li>" for i in data.get("checklist", []))
    html = (
        f"<p>{clean_text(data['intro'])}</p>"
        f"<h3>1. {clean_text(data['tip1_h'])}</h3><p>{clean_text(data['tip1_b'])}</p>"
        f"<h3>2. {clean_text(data['tip2_h'])}</h3><p>{clean_text(data['tip2_b'])}</p>"
        f"<h3>3. {clean_text(data['tip3_h'])}</h3><p>{clean_text(data['tip3_b'])}</p>"
        f"<h3>Care Caveat</h3><p>{clean_text(data['caveat'])}</p>"
        f'<div style="background:#fdf8f5;border-left:4px solid #c97a63;padding:12px 16px;margin:16px 0;">'
        f"<strong>Quick Before-You-Buy Checklist</strong><ul>{items}</ul></div>"
        + build_links(kw, post_num)
    )
    tok, cid = os.environ["TG_BOT_TOKEN"], os.environ["TG_CHAT_ID"]
    msg = f"📝 *Post #{post_num} Ready ({today})*\n\n*{title}*\n\nLinks: Myntra, Nykaa, Flipkart\n\nReply *YES* to publish live to Pothigai Edit."
    tg_url = HTTPS + "api" + DOT + "telegram" + DOT + "org" + SL + "bot" + tok + SL + "sendMessage"
    req = urllib.request.Request(tg_url, data=json.dumps({"chat_id": cid, "text": msg, "parse_mode": "Markdown"}).encode(), headers=UA)
    res = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
    with open("pending_post.json", "w", encoding="utf-8") as f:
        json.dump({"status": "pending", "date": today, "topic": topic, "title": title, "html": html, "prompt_message_id": res["result"]["message_id"]}, f, indent=2)

main()
