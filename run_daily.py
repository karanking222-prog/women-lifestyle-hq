import os, json, re, random, datetime, base64, urllib.request, urllib.parse

def u(b):
    return base64.b64decode(b).decode()

UA = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
GROQ_URL = u("aHR0cHM6Ly9hcGkuZ3JvcS5jb20vb3BlbmFpL3YxL2NoYXQvY29tcGxldGlvbnM=")
GEM_BASE = u("aHR0cHM6Ly9nZW5lcmF0aXZlbGFuZ3VhZ2UuZ29vZ2xlYXBpcy5jb20vdjFiZXRhL21vZGVscy8=")
TG_BASE = u("aHR0cHM6Ly9hcGkudGVsZWdyYW0ub3JnL2JvdA==")
MYN_BASE = u("aHR0cHM6Ly93d3cubXludHJhLmNvbS8=")
NYK_BASE = u("aHR0cHM6Ly93d3cubnlrYWFmYXNoaW9uLmNvbS9jYXRhbG9nc2VhcmNoL3Jlc3VsdD9xPQ==")
FLP_BASE = u("aHR0cHM6Ly93d3cuZmxpcGthcnQuY29tL3NlYXJjaD9xPQ==")
AMZ_BASE = u("aHR0cHM6Ly93d3cuYW1hem9uLmluL3M/az0=")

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
            body = json.dumps({"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": prompt}], "response_format": {"type": "json_object"}}).encode()
            req = urllib.request.Request(GROQ_URL, data=body, headers=dict(UA, Authorization="Bearer " + groq_key))
            res = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
            return json.loads(res["choices"][0]["message"]["content"])
        except Exception as e:
            print("Groq skipped:", e)
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    for m in ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]:
        try:
            url = f"{GEM_BASE}{m}:generateContent?key={gem_key}"
            body = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json"}}).encode()
            req = urllib.request.Request(url, data=body, headers=UA)
            res = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
            return json.loads(res["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e:
            print(m, "skipped:", e)
    raise RuntimeError("All AI models failed")

def build_links(kw, post_num):
    q = urllib.parse.quote_plus(kw)
    myntra = MYN_BASE + kw.replace(" ", "-")
    nykaa = NYK_BASE + q
    flipkart = FLP_BASE + q
    tag = os.environ.get("AMAZON_TAG", "").strip()
    if post_num >= 11 and tag and "yourtag" not in tag:
        amz = f"{AMZ_BASE}{q}&tag={tag}"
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
    tok, cid = os.environ["TG_BOT_TOKEN"].strip(), os.environ["TG_CHAT_ID"].strip()
    msg = f"📝 *Post #{post_num} Ready ({today})*\n\n*{title}*\n\nLinks: Myntra, Nykaa, Flipkart\n\nReply *YES* to publish live to Pothigai Edit."
    req = urllib.request.Request(f"{TG_BASE}{tok}/sendMessage", data=json.dumps({"chat_id": cid, "text": msg, "parse_mode": "Markdown"}).encode(), headers=UA)
    res = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
    with open("pending_post.json", "w", encoding="utf-8") as f:
        json.dump({"status": "pending", "date": today, "topic": topic, "title": title, "html": html, "prompt_message_id": res["result"]["message_id"]}, f, indent=2)

main()
