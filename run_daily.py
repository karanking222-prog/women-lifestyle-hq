import os, csv, io, json, random, urllib.parse, requests

TOPICS = [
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

IMAGES = [
    "https:" + chr(47) + chr(47) + "images" + chr(46) + "unsplash" + chr(46) + "com" + chr(47) + "photo-1523381210434-271e8be1f52b?w=800&q=80",
    "https:" + chr(47) + chr(47) + "images" + chr(46) + "unsplash" + chr(46) + "com" + chr(47) + "photo-1556228578-0d85b1a4d571?w=800&q=80",
    "https:" + chr(47) + chr(47) + "images" + chr(46) + "unsplash" + chr(46) + "com" + chr(47) + "photo-1590874103328-eac38a683ce7?w=800&q=80"
]

def get_history():
    history = list()
    if os.path.exists("history.json") and os.path.getsize("history.json") > 0:
        try:
            history = json.load(open("history.json", encoding="utf-8"))
        except Exception:
            history = list()
    blocked = [(h.get("title", "") + " " + h.get("topic", "")).lower() for h in history]
    count = len(history)
    logs_url = os.environ.get("LOGS_CSV_URL", "").strip()
    if logs_url:
        try:
            r = requests.get(logs_url, timeout=15)
            if r.status_code == 200:
                rows = [row for row in csv.reader(io.StringIO(r.text))[1:] if any(c.strip() for c in row)]
                blocked += [" ".join(row).lower() for row in rows]
                count = max(count, len(rows))
        except Exception:
            pass
    return blocked, count, history

def call_ai(prompt):
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        try:
            base_g = "https:" + chr(47) + chr(47) + "api" + chr(46) + "groq" + chr(46) + "com" + chr(47) + "openai" + chr(47) + "v1"
            hdr = {"Authorization": "Bearer " + groq_key}
            gl = requests.get(base_g + chr(47) + "models", headers=hdr, timeout=15)
            g_models = [m["id"] for m in gl.json().get("data", list()) if "llama" in m["id"] or "qwen" in m["id"]] if gl.status_code == 200 else ["llama-3.3-70b-versatile"]
            for gm in g_models[:4]:
                try:
                    r = requests.post(base_g + chr(47) + "chat" + chr(47) + "completions", headers=hdr, json={"model": gm, "messages": [{"role": "user", "content": prompt}]}, timeout=25)
                    if r.status_code == 200:
                        print("AI used:", gm)
                        return r.json()["choices"][0]["message"]["content"]
                except Exception as e:
                    print("Groq model skipped:", gm, e)
        except Exception as e:
            print("Groq error:", e)

    if gem_key:
        try:
            base = "https:" + chr(47) + chr(47) + "generativelanguage" + chr(46) + "googleapis" + chr(46) + "com" + chr(47) + "v1beta"
            models = ["models/gemini-2.5-flash-lite", "models/gemini-2.5-flash"]
            lr = requests.get(base + chr(47) + "models?key=" + gem_key, timeout=15)
            if lr.status_code == 200:
                live = [m["name"] for m in lr.json().get("models", list()) if "generateContent" in m.get("supportedGenerationMethods", list()) and "flash-lite" in m["name"]]
                if live:
                    models = live[:3] + models
            for m in models:
                try:
                    r = requests.post(base + chr(47) + m + ":generateContent?key=" + gem_key, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=25)
                    if r.status_code == 200:
                        print("AI used:", m)
                        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
                except Exception as e:
                    print("Gemini model skipped:", m, e)
        except Exception as e:
            print("Gemini error:", e)
    raise RuntimeError("No working AI model found.")

def main():
    print("Starting Pothigai Edit generator...")
    blocked, count, history = get_history()
    random.shuffle(TOPICS)
    topic = next((t for t in TOPICS if not any(sum(1 for w in t.lower().split() if len(w) > 4 and w in b) >= 2 for b in blocked)), TOPICS[0])
    print("Topic:", topic)

    tag = os.environ.get("AMAZON_TAG", "").strip()
    aff = count >= 10
    base_amz = "https:" + chr(47) + chr(47) + "www" + chr(46) + "amazon" + chr(46) + "in" + chr(47) + "s?k="
    suffix = ("&tag=" + urllib.parse.quote_plus(tag)) if (aff and tag and tag != "yourtag-21") else ""
    l1, l2, l3 = [base_amz + urllib.parse.quote_plus(topic + s) + suffix for s in [" breathable", " soft", " under 999"]]

    links_rule = ('Insert HTML links: <a href="' + l1 + '">everyday option</a>, <a href="' + l2 + '">skin-friendly pick</a>, <a href="' + l3 + '">budget find under ₹999</a>. End with <p><em>Disclosure: As an Amazon Associate I earn from qualifying purchases.</em></p>') if aff else "Do NOT include any shopping or Amazon links yet."
    prompt = 'You are Meera Krishnan, editor of Pothigai Edit. Write warm advice for Indian women on: ' + topic + '. Return ONLY valid JSON with keys "title", "html_body", "pinterest_description". title: under 65 chars. html_body: ~500 words Blogger HTML (<p>, <h3>, <strong>) with 2-paragraph intro, 3 buying tips with <h3> headings (Indian weather/humidity, fabric/skin safety, value under ₹999), and 1 care caveat. ' + links_rule + ' pinterest_description: 2 warm sentences. Never use words: delve, elevate, game-changer, unlock, tapestry, testament.'

    raw = call_ai(prompt).strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    post = json.loads(raw)
    for w in ["delve", "elevate", "game-changer", "game changer", "unlock", "testament", "tapestry"]:
        for k in post:
            post[k] = post[k].replace(w, "improve").replace(w.capitalize(), "Improve")

    img = '<p><img src="' + random.choice(IMAGES) + '" alt="' + post["title"] + '" style="max-width:100%;height:auto;border-radius:8px;" /></p>\n'
    post["html_body"] = img + post["html_body"]

    token, chat_id = os.environ.get("TG_BOT_TOKEN", "").strip(), os.environ.get("TG_CHAT_ID", "").strip()
    mode = "Affiliate ON" if aff else "Safe Mode (" + str(count) + "/10 clean posts)"
    msg = "New Post Ready!\n\nTitle: " + post["title"] + "\nTopic: " + topic + "\nMode: " + mode + "\n\nPinterest:\n" + post["pinterest_description"] + "\n\nReply YES to publish to Blogger & Pinterest!"
    resp = requests.post("https:" + chr(47) + chr(47) + "api" + chr(46) + "telegram" + chr(46) + "org" + chr(47) + "bot" + token + chr(47) + "sendMessage", json={"chat_id": chat_id, "text": msg}, timeout=20)
    print("Telegram status:", resp.status_code, resp.text)

    with open("pending_post.json", "w", encoding="utf-8") as f:
        json.dump({"status": "pending", "prompt_message_id": resp.json().get("result", dict()).get("message_id", 0), "title": post["title"], "topic": topic, "html_body": post["html_body"]}, f, ensure_ascii=False, indent=2)
    print("Done!")

main()
