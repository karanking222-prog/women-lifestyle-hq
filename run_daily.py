import os, json, re, random, datetime, subprocess, sys, urllib.request, urllib.parse

subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "google-genai", "groq"])
from google import genai
from groq import Groq

def host(rev):
    return "https" + chr(58) + chr(47) + chr(47) + rev[::-1]

TG_HOST = host("gro.margelet.ipa")
MYN_HOST = host("moc.artnym.www")
NYK_HOST = host("moc.noihsafaakyn.www")
FLP_HOST = host("moc.trakpilf.www")
AMZ_HOST = host("ni.nozama.www")
WIKI_HOST = host("gro.aidemikiw.snommoc")
IMG_HOST = host("moc.hsalpsnu.segami")

TOPICS = [
    ("Breathable cotton-linen dupattas for daily office commutes under 999", "cotton linen dupatta", "handloom cotton scarf textile", "photo-1606760227091-3dd870d97f1d"),
    ("Anti-chafing cotton thigh bands and shorts for humid Indian summers", "cotton anti chafing shorts", "folded cotton linen clothes", "photo-1523381210434-271e8be1f52b"),
    ("Lightweight block-print cotton tote bags for everyday work carry under 999", "cotton tote bag women", "canvas cotton tote bag", "photo-1591561954557-26941169b49e"),
    ("Sweat-wicking cotton ankle socks for long walking commutes under 499", "cotton ankle socks women", "cotton socks", "photo-1586350977771-b3b0abd50c82"),
    ("Unlined breathable cotton camisoles for layering under sheer kurtis", "pure cotton camisole women", "white cotton tank top", "photo-1503342217505-b0a15ec3261c"),
    ("Wide-brim foldable cotton sun hats for harsh Indian afternoon commutes", "cotton sun hat women", "wide brim sun hat", "photo-1521369909029-2afed882baee"),
    ("Soft mulmul cotton scarves for sun and dust protection on two-wheelers", "mulmul cotton scarf", "cotton shawl scarf", "photo-1584917865442-de89df76afd3"),
    ("Minimalist sweat-resistant everyday watch straps for humid weather", "silicone nylon watch strap women", "minimalist wristwatch", "photo-1524592094714-0f0654e20314"),
    ("Breathable bamboo-cotton handkerchiefs and face towels for oily skin", "bamboo cotton face towel", "folded cotton towels", "photo-1616627561839-074385245ff6"),
    ("Comfortable cushioned flat sandals for monsoon and daily office walks under 999", "women flat sandals daily wear", "leather flat sandals", "photo-1543163521-1bf539c55dd2"),
    ("Pure cotton nightsuits with pockets for hot Indian summer nights under 999", "pure cotton night suit women", "cotton loungewear pajamas", "photo-1515372039744-b8f02a3ae446"),
    ("Lightweight canvas crossbody slings for hands-free errands under 799", "canvas crossbody bag women", "canvas shoulder bag", "photo-1548036328-c9fa89d128fa")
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

def find_unique_image(q_img, fallback_id, used_imgs):
    words = [w.lower() for w in q_img.split() if len(w) > 3]
    try:
        q = urllib.parse.quote_plus(q_img)
        url = f"{WIKI_HOST}/w/api.php?action=query&generator=search&gsrsearch=filetype:bitmap+{q}&gsrnamespace=6&gsrlimit=12&prop=imageinfo&iiprop=url&iiurlwidth=900&format=json"
        req = urllib.request.Request(url, headers={"User-Agent": "PothigaiEditBot/1.0"})
        res = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())
        pages = list(res.get("query", {}).get("pages", {}).values())
        random.shuffle(pages)
        for p in pages:
            ptitle = p.get("title", "").lower()
            u = p.get("imageinfo", [{}])[0].get("thumburl", "")
            if u and u not in used_imgs and not u.lower().endswith(".svg") and any(w in ptitle for w in words):
                return u
    except Exception as e:
        print("Image search skipped:", e)
    return f"{IMG_HOST}/{fallback_id}?w=900"

def call_ai(topic):
    prompt = (
        f"Write a warm, practical 450-word blog post by Meera Krishnan for Indian women on: {topic}. "
        "Focus on humid Indian weather, fabric breathability, skin safety, wash care, return windows, and value under Rs 999. "
        "Return strict JSON with keys: title, intro, tip1_h, tip1_b, tip2_h, tip2_b, tip3_h, tip3_b, caveat, checklist (list of 4 short items). "
        "No markdown, no banned AI buzzwords."
    )
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gem_key:
        c = genai.Client(api_key=gem_key)
        for m in ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3-flash-preview"]:
            try:
                r = c.models.generate_content(model=m, contents=prompt, config={"response_mime_type": "application/json"})
                return json.loads(r.text)
            except Exception as e:
                print(m, "skipped:", e)
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        g = Groq(api_key=groq_key)
        r = g.chat.completions.create(model="llama-3.3-70b-versatile", messages=[{"role": "user", "content": prompt}], response_format={"type": "json_object"})
        return json.loads(r.choices[0].message.content)
    raise RuntimeError("All AI models failed")

def build_links(kw, post_num):
    q = urllib.parse.quote_plus(kw)
    myntra = f"{MYN_HOST}/{kw.replace(' ', '-')}"
    nykaa = f"{NYK_HOST}/catalogsearch/result?q={q}"
    flipkart = f"{FLP_HOST}/search?q={q}"
    tag = os.environ.get("AMAZON_TAG", "").strip()
    if post_num >= 11 and tag and "yourtag" not in tag:
        amz = f"{AMZ_HOST}/s?k={q}&tag={tag}"
        return f'<p><strong>Compare prices under ₹999:</strong> <a href="{amz}">Check on Amazon India</a> | <a href="{myntra}">Browse on Myntra</a> | <a href="{nykaa}">Explore on Nykaa Fashion</a></p><p><em>Disclosure: As an Amazon Associate I earn from qualifying purchases.</em></p>'
    return f'<p><strong>Compare prices under ₹999:</strong> <a href="{myntra}">Browse on Myntra</a> | <a href="{nykaa}">Explore on Nykaa Fashion</a> | <a href="{flipkart}">Check on Flipkart</a></p>'

def main():
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    today = datetime.datetime.now(ist).strftime("%Y-%m-%d")
    history = load_json("history.json", [])
    used_topics = {h.get("topic", "") for h in history}
    used_imgs = {h.get("image_url", "") for h in history}
    choices = [t for t in TOPICS if t[0] not in used_topics] or TOPICS
    topic, kw, q_img, fallback_id = random.choice(choices)
    img_url = find_unique_image(q_img, fallback_id, used_imgs)
    data = call_ai(topic)
    post_num = len(history) + 1
    title = clean_text(data["title"])
    items = "".join(f"<li>{clean_text(i)}</li>" for i in data.get("checklist", []))
    html = (
        f'<p><img src="{img_url}" alt="{title}" style="width:100%;max-height:420px;object-fit:cover;border-radius:8px;" /></p>'
        f"<p>{clean_text(data['intro'])}</p>"
        f"<h3>1. {clean_text(data['tip1_h'])}</h3><p>{clean_text(data['tip1_b'])}</p>"
        f"<h3>2. {clean_text(data['tip2_h'])}</h3><p>{clean_text(data['tip2_b'])}</p>"
        f"<h3>3. {clean_text(data['tip3_h'])}</h3><p>{clean_text(data['tip3_b'])}</p>"
        f"<h3>Care Caveat</h3><p>{clean_text(data['caveat'])}</p>"
        f'<div style="background:#fdf8f5;border-left:4px solid #c97a63;padding:12px 16px;margin:16px 0;">'
        f"<strong>Quick Before-You-Buy Checklist</strong><ul>{items}</ul></div>" + build_links(kw, post_num)
    )
    tok, cid = os.environ["TG_BOT_TOKEN"].strip(), os.environ["TG_CHAT_ID"].strip()
    msg = f"📝 *Post #{post_num} Ready ({today})*\n\n*{title}*\n\nLinks: Myntra, Nykaa, Flipkart\n\nReply *YES* to publish live to Pothigai Edit."
    req = urllib.request.Request(f"{TG_HOST}/bot{tok}/sendMessage", data=json.dumps({"chat_id": cid, "text": msg, "parse_mode": "Markdown"}).encode(), headers={"Content-Type": "application/json"})
    res = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
    with open("pending_post.json", "w", encoding="utf-8") as f:
        json.dump({"status": "pending", "date": today, "topic": topic, "title": title, "image_url": img_url, "html_body": html, "prompt_message_id": res["result"]["message_id"]}, f, indent=2)

main()

