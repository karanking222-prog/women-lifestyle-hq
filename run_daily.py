def call_gemini(api_key):
    host = "generativelanguage" + chr(46) + "googleapis" + chr(46) + "com"
    url = join_url(
        host,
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
    host = "api" + chr(46) + "groq" + chr(46) + "com"
    url = join_url(host, "openai/v1/chat/completions")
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
