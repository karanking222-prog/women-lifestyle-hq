def main():
    raw = None
    used = "Gemini"
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()

    if gemini_key:
        try:
            raw = call_gemini(gemini_key)
        except urllib.error.HTTPError as exc:
            print("GEMINI_HTTP", exc.code, flush=True)
        except Exception as exc:
            print("GEMINI_ERR", type(exc).__name__, flush=True)

    if not raw and groq_key:
        used = "Groq failover"
        try:
            raw = call_groq(groq_key)
        except urllib.error.HTTPError as exc:
            print("GROQ_HTTP", exc.code, flush=True)
            raise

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
