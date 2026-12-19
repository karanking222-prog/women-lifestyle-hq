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
WIKI_API = host("gro.aidemikiw.snommoc") + "/w/api.php"
FALLBACK_IMG = host("gro.aidemikiw.daolpu") + "/wikipedia/commons/thumb/a/a3/Cotton_fabric.jpg/900px-Cotton_fabric.jpg"

TOPICS = [
    ("Breathable cotton-linen dupattas for daily office commutes under 999", "cotton dupatta", "cotton scarf"),
    ("Lightweight block-print cotton tote bags for everyday work carry under 999", "tote bag", "tote bag"),
    ("Sweat-wicking cotton ankle socks for long walking commutes under 499", "cotton socks", "socks"),
    ("Wide-brim foldable cotton sun hats for harsh Indian afternoon commutes", "sun hat", "sun hat"),
    ("Soft mulmul cotton scarves for sun and dust protection on two-wheelers", "cotton scarf", "scarf"),
    ("Minimalist sweat-resistant everyday watch straps for humid weather", "watch strap", "wristwatch"),
    ("Breathable bamboo-cotton handkerchiefs and face towels for oily skin", "face towel", "towel"),
    ("Pure cotton nightsuits with pockets for hot Indian summer nights under 999", "cotton nightsuit", "cotton pajamas"),
    ("Lightweight canvas crossbody slings for hands-free errands under 799", "sling bag", "handbag"),
    ("Handloom cotton straight-fit office kurtas under 999 for all-day comfort", "cotton kurta", "cotton kurta"),
    ("Breathable cotton palazzo pants with deep pockets under 799", "cotton palazzo", "wide leg trousers"),
    ("Compact UV-protection foldable umbrellas for sudden monsoon showers under 699", "folding umbrella", "umbrella"),
    ("Non-tarnish minimalist daily-wear stud earrings for sensitive ears under 499", "stud earrings", "earrings"),
    ("Leak-proof insulated stainless steel water bottles for office bags under 799", "steel water bottle", "water bottle"),
    ("Soft cotton hair scrunchies and claw clips that prevent breakage under 399", "hair scrunchies", "hair scrunchie")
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

def is_url_alive(url):
    if not url or not url.startswith("http"):
        return False
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "PothigaiEditBot/1.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status == 200
    except Exception:
        return False

def find_unique_image(primary_q, fallback_q, used_images):
    bad_tokens = [".svg", ".pdf", ".tif", "logo", "icon", "map", "flag", "coat_of_arms", "diagram", "chart", "portrait", "headshot"]
    for q in [primary_q, fallback_q, primary_q.split()[-1]]:
        if not q:
            continue
        try:
            params = urllib.parse.urlencode({
                "action": "query",
                "generator": "search",
                "gsrsearch": f"filetype:bitmap {q}",
                "gsrnamespace": "6",
                "gsrlimit": "15",
                "prop": "imageinfo",
                "iiprop": "url|size",
                "iiurlwidth": "900",
                "format": "json"
            })
            req = urllib.request.Request(f"{WIKI_API}?{params}", headers={"User-Agent": "PothigaiEditBot/1.0"})
            data = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())
            pages = data.get("query", {}).get("pages", {})
            for p in pages.values():
                ii = (p.get("imageinfo") or [{}])[0]
                thumb = ii.get("thumburl") or ii.get("url", "")
                w = int(ii.get("width", 0))
                h = int(ii.get("height", 0))
                low = thumb.lower()
                if not thumb or thumb in used_images:
                    continue
                if any(b in low for b in bad_tokens):
                    continue
                if w < 500 or h < 300:
                    continue
                if is_url_alive(thumb):
                    return thumb
        except Exception as e:
            print("Wiki search skip:", q, e)
    return FALLBACK_IMG

def call_ai(topic, blocked_titles):
    avoid_note = ""
    if blocked_titles:
        avoid_note = " Do NOT repeat or closely imitate these recent titles: " + "; ".join(blocked_titles[-15:]) + "."
    prompt = (
        f"Write a warm, practical 450-word blog post by Meera Krishnan for Indian women on: {topic}. "
        "Focus on humid Indian weather, fabric breathability, skin safety, wash care, return windows, and value under Rs 999. "
        "Return strict JSON with keys: title, search_kw (STRICTLY 2 simple words for Amazon/Myntra search, e.g. 'stud earrings' or 'cotton kurta'), "
        "image_query (2 concrete English nouns for the exact physical item photo, e.g. 'stud earrings' or 'water bottle'), "
        "intro, tip1_h, tip1_b, tip2_h, tip2_b, tip3_h, tip3_b, caveat, checklist (list of 4 short items). "
        "No markdown, no banned AI buzzwords." + avoid_note
    )
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gem_key:
        c = genai.Client(api_key=gem_key)
        for m in ["gemini-2.5-flash", "gemini-2.5-flash-lite"]:
            try:
                r = c.models.generate_content(model=m, contents=prompt, config={"response_mime_type": "application/json"})
                return json.loads(r.text)
            except Exception as e:
                print(m, "skipped:", e)
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        g = Groq(api_key=groq_key)
        r = g.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        return json.loads(r.choices[0].message.content)
    raise RuntimeError("All AI models failed")

def generate_fresh_topic(blocked_topics):
    prompt = (
        "Suggest 1 fresh, practical everyday lifestyle, skincare, haircare, home organization, or cotton fashion topic "
        "under Rs 999 for Indian women in warm/humid cities. Return strict JSON with keys: "
        "topic (12-16 words), search_kw (STRICTLY 2 simple words for shopping search), image_query (2 concrete nouns for a clean object photo). "
        "Avoid these already-covered topics: " + "; ".join(blocked_topics[-30:])
    )
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gem_key:
        try:
            c = genai.Client(api_key=gem_key)
            r = c.models.generate_content(model="gemini-2.5-flash", contents=prompt, config={"response_mime_type": "application/json"})
            d = json.loads(r.text)
            return d["topic"], d["search_kw"], d["image_query"]
        except Exception as e:
            print("Fresh topic Gemini skip:", e)
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        g = Groq(api_key=groq_key)
        r = g.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        d = json.loads(r.choices[0].message.content)
        return d["topic"], d["search_kw"], d["image_query"]
    return ("Breathable organic cotton headbands for humid city commutes under 499", "cotton headband", "headband")

def build_links(kw, post_num):
    short_kw = " ".join(kw.strip().split()[:2])
    q = urllib.parse.quote_plus(short_kw)
    myntra = f"{MYN_HOST}/{short_kw.replace(' ', '-')}"
    nykaa = f"{NYK_HOST}/catalogsearch/result?q={q}"
    flipkart = f"{FLP_HOST}/search?q={q}"
    tag = os.environ.get("AMAZON_TAG", "").strip()
    if post_num >= 11 and tag and "yourtag" not in tag:
        amz = f"{AMZ_HOST}/s?k={q}&tag={tag}"
        html = (
            f'<p><strong>Compare prices under ₹999:</strong> '
            f'<a href="{amz}">Check on Amazon India</a> | '
            f'<a href="{myntra}">Browse on Myntra</a> | '
            f'<a href="{nykaa}">Explore on Nykaa Fashion</a></p>'
            f'<p><em>Disclosure: As an Amazon Associate I earn from qualifying purchases.</em></p>'
        )
        return html, f"Amazon India ({tag}), Myntra, Nykaa"
    html = (
        f'<p><strong>Compare prices under ₹999:</strong> '
        f'<a href="{myntra}">Browse on Myntra</a> | '
        f'<a href="{nykaa}">Explore on Nykaa Fashion</a> | '
        f'<a href="{flipkart}">Check on Flipkart</a></p>'
    )
    return html, "Myntra, Nykaa, Flipkart"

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

    if os.environ.get("CAN_GENERATE", "true").strip().lower() != "true":
        print("Outside IST schedule window.")
        return

    history = load_json("history.json", [])
    used_topics = [h.get("topic", "") for h in history]
    used_titles = [h.get("title", "") for h in history]
    used_images = {h.get("image_url", "") for h in history if h.get("image_url")}

    choices = [t for t in TOPICS if t[0] not in set(used_topics)]
    if choices:
        topic, kw, fallback_img_q = random.choice(choices)
    else:
