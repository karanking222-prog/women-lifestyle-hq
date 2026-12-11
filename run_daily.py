import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

BANNED = [
    "delve",
    "elevate",
    "game-changer",
    "unlock",
    "testament",
    "in today's fast-paced world",
]

PROMPT = (
    "Pick 1 Indian women's everyday shopping sub-niche and 3 product types "
    "usually found under Rs 999. Use warm Indian English (cotton breathability, "
    "wash care, return checks). Never invent brand names, star ratings, or "
    "exact prices. Avoid banned buzzwords. Keep each field under 18 words. "
    "Return JSON only with keys: niche, headline, items (list of 3 objects "
    "with keyword, why, caveat), planner_idea."
)

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"

def join_url(host, path):
    slash = chr(47)
    return "https:" + slash + slash + host + slash + path

def call_gemini(api_key):
    host = "generativelanguage" + chr(46) + "googleapis" + chr(46) + "com"
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": PROMPT}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "maxOutputTokens": 1200,
                "temperature": 0.6,
            },
        }
    ).encode()
    models = (
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-3.5-flash-lite",
        "gemini-3-flash-preview",
    )
    last_err = None
    for model in models:
        url = join_url(host, f"v1beta/models/{model}:generateContent?key={api_key}")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json", "User-Agent": UA},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code != 404:
                raise
    raise last_err

def call_groq(api_key):
    host = "api" + chr(46) + "groq" + chr(46) + "com"
    url = join_url(host, "openai/v1/chat/completions")
    models = (
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
    )
    last_err = None
    for model in models:
        body = json.dumps(
            {
                "model": model,
                "messages": [{"role": "user", "content": PROMPT}],
                "response_format": {"type": "json_object"},
                "max_tokens": 1200,
            }
        ).encode()
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
                "User-Agent": UA,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
            return data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code != 404:
                raise
    raise last_err

def extract_json(raw):
    cleaned = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1:
        cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)

def scrub(text):
    out = text
    for word in BANNED:
        out = re.sub(re.escape(word), "", out, flags=re.I)
    return re.sub(r"\s{2,}", " ", out).strip()

def amazon_search_url(keyword, tag):
    short_kw = " ".join(keyword.split()[:4])
    q = urllib.parse.quote_plus(short_kw)
    host = "www" + chr(46) + "amazon" + chr(46) + "in"
    return join_url(host, f"s?k={q}&tag={tag}")

def post_tg(host, token, chat_id, text):
    url = join_url(host, f"bot{token}/sendMessage")
    body = json.dumps({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": UA},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode()).get("result", {})

def find_chat_id_from_updates(host, token):
    url = join_url(host, f"bot{token}/getUpdates")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        updates = json.loads(resp.read().decode()).get("result", [])
    for upd in reversed(updates):
        msg = upd.get("message") or upd.get("edited_message") or {}
        cid = msg.get("chat", {}).get("id")
        if cid is not None:
            return str(cid)
    return None

def send_telegram(token, chat_id, text):
    host = "api" + chr(46) + "telegram" + chr(46) + "org"
    me_url = join_url(host, f"bot{token}/getMe")
    me_req = urllib.request.Request(me_url, headers={"User-Agent": UA})
    with urllib.request.urlopen(me_req, timeout=20) as resp:
        me = json.loads(resp.read().decode()).get("result", {})

    used_id = chat_id
    try:
        res = post_tg(host, token, used_id, text)
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", "ignore")
        print("TG_FIRST_ERR", exc.code, err_body, flush=True)
        detected = find_chat_id_from_updates(host, token)
        if not detected:
            raise
        used_id = detected
        print("AUTO_CHAT_ID", used_id, flush=True)
        res = post_tg(host, token, used_id, text)

    chat = res.get("chat", {})
    print(
        "DELIVERED",
        "bot=@" + str(me.get("username")),
        "chat_type=" + str(chat.get("type")),
        "msg_id=" + str(res.get("message_id")),
        flush=True,
    )

def get_draft(gemini_key, groq_key):
    if gemini_key:
        try:
            return extract_json(call_gemini(gemini_key)), "Gemini"
        except urllib.error.HTTPError as exc:
            print("GEMINI_HTTP", exc.code, flush=True)
        except Exception as exc:
            print("GEMINI_PARSE_OR_ERR", type(exc).__name__, flush=True)

    if groq_key:
        try:
            return extract_json(call_groq(groq_key)), "Groq failover"
        except urllib.error.HTTPError as exc:
            print("GROQ_HTTP", exc.code, flush=True)
            raise

    raise RuntimeError("Set GEMINI_API_KEY or GROQ_API_KEY in GitHub Secrets.")

def main():
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    draft, used = get_draft(gemini_key, groq_key)
    tag = os.environ.get("AMAZON_TAG", "yourtag-21").strip() or "yourtag-21"

    lines = [
        f"DRAFT READY ({used})",
        f"Niche: {scrub(draft['niche'])}",
        f"Headline: {scrub(draft['headline'])}",
        "",
    ]
    for idx, item in enumerate(draft["items"][:3], 1):
        lines.append(f"{idx}. {scrub(item['keyword'])}")
        lines.append(f"   Why: {scrub(item['why'])}")
        lines.append(f"   Watch out: {scrub(item['caveat'])}")
        lines.append(f"   Link: {amazon_search_url(item['keyword'], tag)}")

    lines.extend(
        [
            "",
            f"Planner idea: {scrub(draft['planner_idea'])}",
            "Disclosure: Affiliate links may earn a small commission at no extra cost.",
            "Nothing published yet — reply APPROVE or STOP once auto-posting is wired.",
        ]
    )

    try:
        send_telegram(
            os.environ["TG_BOT_TOKEN"].strip(),
            os.environ["TG_CHAT_ID"].strip(),
            "\n".join(lines),
        )
    except urllib.error.HTTPError as exc:
        print("TELEGRAM_HTTP", exc.code, flush=True)
        raise

if __name__ == "__main__":
    main()
