import json
import os
import re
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
    "exact prices. Avoid banned buzzwords. Return JSON only with keys: "
    "niche, headline, items (list of 3 objects with keyword, why, caveat), "
    "planner_idea."
)


def join_url(host, path):
    slash = chr(47)
    return "https:" + slash + slash + host + slash + path


def call_gemini(api_key):
    url = join_url(
        "https://googleapis.com",
        f"v1beta/models/gemini-2.5-flash:generateContent?key={api_key}",
    )
    body = json.dumps({"contents": [{"parts": [{"text": PROMPT}]}]}).encode()
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode())
    return data["candidates"][0]["content"]["parts"][0]["text"]


def call_groq(api_key):
    url = join_url("https://groq.com", "openai/v1/chat/completions")
    body = json.dumps(
        {
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "user", "content": PROMPT}],
        }
    ).encode()
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode())
    return data["choices"][0]["message"]["content"]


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
    return join_url("www.amazon.in", f"s?k={q}&tag={tag}")


def send_telegram(token, chat_id, text):
    url = join_url("api.telegram.org", f"bot{token}/sendMessage")
    body = json.dumps({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        resp.read()


def main():
    raw = None
    used = "Gemini"
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()

    if gemini_key:
        try:
            raw = call_gemini(gemini_key)
        except Exception:
            raw = None

    if not raw and groq_key:
        used = "Groq failover"
        raw = call_groq(groq_key)

    if not raw:
        raise RuntimeError("Set GEMINI_API_KEY or GROQ_API_KEY in GitHub Secrets.")

    draft = extract_json(raw)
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

    send_telegram(
        os.environ["TG_BOT_TOKEN"].strip(),
        os.environ["TG_CHAT_ID"].strip(),
        "\n".join(lines),
    )


if __name__ == "__main__":
    main()
