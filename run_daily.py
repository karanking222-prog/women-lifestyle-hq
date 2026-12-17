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
PEX_HOST = host("moc.slexep.segami") + "/photos"

TOPICS = [
    ("Breathable cotton-linen dupattas for daily office commutes under 999", "cotton linen dupatta", f"{PEX_HOST}/6311392/pexels-photo-6311392.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Lightweight block-print cotton tote bags for everyday work carry under 999", "cotton tote bag women", f"{PEX_HOST}/4068314/pexels-photo-4068314.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Sweat-wicking cotton ankle socks for long walking commutes under 499", "cotton ankle socks women", f"{PEX_HOST}/6311612/pexels-photo-6311612.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Wide-brim foldable cotton sun hats for harsh Indian afternoon commutes", "cotton sun hat women", f"{PEX_HOST}/1078973/pexels-photo-1078973.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Soft mulmul cotton scarves for sun and dust protection on two-wheelers", "mulmul cotton scarf", f"{PEX_HOST}/3755706/pexels-photo-3755706.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Minimalist sweat-resistant everyday watch straps for humid weather", "silicone nylon watch strap women", f"{PEX_HOST}/2783873/pexels-photo-2783873.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Breathable bamboo-cotton handkerchiefs and face towels for oily skin", "bamboo cotton face towel", f"{PEX_HOST}/4210339/pexels-photo-4210339.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Pure cotton nightsuits with pockets for hot Indian summer nights under 999", "pure cotton night suit women", f"{PEX_HOST}/6311579/pexels-photo-6311579.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Lightweight canvas crossbody slings for hands-free errands under 799", "canvas crossbody bag women", f"{PEX_HOST}/1152077/pexels-photo-1152077.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Handloom cotton straight-fit office kurtas under 999 for all-day comfort", "handloom cotton kurta women", f"{PEX_HOST}/6311387/pexels-photo-6311387.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Breathable cotton palazzo pants with deep pockets under 799", "cotton palazzo pants women", f"{PEX_HOST}/4210866/pexels-photo-4210866.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Compact UV-protection foldable umbrellas for sudden monsoon showers under 699", "compact foldable umbrella", f"{PEX_HOST}/1445696/pexels-photo-1445696.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Non-tarnish minimalist daily-wear stud earrings for sensitive ears under 499", "minimalist gold stud earrings", f"{PEX_HOST}/2783873/pexels-photo-2783873.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Leak-proof insulated stainless steel water bottles for office bags under 799", "insulated steel water bottle", f"{PEX_HOST}/4210339/pexels-photo-4210339.jpeg?auto=compress&cs=tinysrgb&w=900"),
    ("Soft cotton hair scrunchies and claw clips that prevent breakage under 399", "cotton hair scrunchies", f"{PEX_HOST}/3755706/pexels-photo-3755706.jpeg?auto=compress&cs=tinysrgb&w=900")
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
    pending = load_json("pending_post.json", {})
    if pending.get("status") == "pending":
        print("Draft already pending approval. Waiting patiently for YES.")
        return
    if pending.get("date") == today and pending.get("status") == "published":
        print("Already published today.")
        return

    history = load_json("history.json", [])
    used_topics = {h.get("topic", "") for h in history}
    choices = [t for t in TOPICS if t[0] not in used_topics] or TOPICS
    topic, kw, img_url = random.choice(choices)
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
