import csv
import datetime
import io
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

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"

def join_url(host, path):
    slash = chr(47)
    return "https:" + slash + slash + host + slash + path

def fetch_csv_rows(url):
    if not url:
        return []
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        text = resp.read().decode("utf-8-sig", "ignore")
    return list(csv.DictReader(io.StringIO(text)))

def load_sheet_state():
    control_rows = fetch_csv_rows(os.environ.get("CONTROL_CSV_URL", "").strip())
    log_rows = fetch_csv_rows(os.environ.get("LOGS_CSV_URL", "").strip())

    status = "COMPANY_RUNNING"
    tag = os.environ.get("AMAZON_TAG", "yourtag-21").strip() or "yourtag-21"
    if control_rows:
        row = {k.strip().lower(): (v or "").strip() for k, v in control_rows[0].items() if k}
        if row.get("status"):
            status = row["status"].upper()
        if row.get("amazon_tag"):
            tag = row["amazon_tag"]

    cutoff = datetime.date.today() - datetime.timedelta(days=30)
    blocked = []
    for raw_row in log_rows:
        row = {k.strip().lower(): (v or "").strip() for k, v in raw_row.items() if k}
        dt_str = row.get("date", "")[:10]
        try:
            row_dt = datetime.date.fromisoformat(dt_str)
        except ValueError:
            row_dt = datetime.date.today()
        if row_dt < cutoff:
            continue
        if row.get("headline"):
            blocked.append(row["headline"])
        for kw in row.get("keywords_csv", "").split(","):
            if kw.strip():
                blocked.append(kw.strip())

    seen = []
    for item in blocked:
        if item.lower() not in {x.lower() for x in seen}:
            seen.append(item)
    return status, tag, seen[:30]

def build_prompt(blocked):
    avoid = "; ".join(blocked) if blocked else "none yet"
    return (
        "Pick 1 Indian women's everyday shopping sub-niche and 3 product types "
        "usually found under Rs 999. Use warm Indian English (cotton breathability, "
        "wash care, return checks). Never invent brand names, star ratings, or "
        "exact prices. Avoid banned buzzwords. Do NOT repeat these recent topics or "
        f"keywords: {avoid}. Keep each field under 18 words. Return JSON only with "
        "keys: niche, headline, items (list of 3 objects with keyword, why, caveat), "
        "planner_idea."
    )

def call_gemini(api_key, prompt):
    host = "generativelanguage" + chr(46) + "googleapis" + chr(46) + "com"
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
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

def call_groq(api_key, prompt):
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
                "messages": [{"role": "user", "content": prompt}],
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

def send_telegram(token, chat_id, text):
    host = "api" + chr(46) + "telegram" + chr(46) + "org"
    url = join_url(host, f"bot{token}/sendMessage")
    body = json.dumps({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": UA},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        resp.read()

def get_draft(gemini_key, groq_key, prompt):
    if gemini_key:
        try:
            return extract_json(call_gemini(gemini_key, prompt)), "Gemini"
        except urllib.error.HTTPError as exc:
            print("GEMINI_HTTP", exc.code, flush=True)
        except Exception as exc:
            print("GEMINI_PARSE_OR_ERR", type(exc).__name__, flush=True)

    if groq_key:
        return extract_json(call_groq(groq_key, prompt)), "Groq failover"

    raise RuntimeError("Set GEMINI_API_KEY or GROQ_API_KEY in GitHub Secrets.")

def main():
    status, tag, blocked = load_sheet_state()
    if status != "COMPANY_RUNNING":
        print("HALTED_BY_CONTROL", status, flush=True)
        return

    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    draft, used = get_draft(gemini_key, groq_key, build_prompt(blocked))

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
            f"Blocked 30d terms: {len(blocked)}",
            "Disclosure: Affiliate links may earn a small commission at no extra cost.",
        ]
    )

    send_telegram(
        os.environ["TG_BOT_TOKEN"].strip(),
        os.environ["TG_CHAT_ID"].strip(),
        "\n".join(lines),
    )

if __name__ == "__main__":
    main()
