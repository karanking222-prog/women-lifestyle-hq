def send_telegram(token, chat_id, text):
    host = "api" + chr(46) + "telegram" + chr(46) + "org"
    me_url = join_url(host, f"bot{token}/getMe")
    with urllib.request.urlopen(me_url, timeout=20) as resp:
        me = json.loads(resp.read().decode()).get("result", {})

    url = join_url(host, f"bot{token}/sendMessage")
    body = json.dumps({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        res = json.loads(resp.read().decode()).get("result", {})

    chat = res.get("chat", {})
    print(
        "DELIVERED",
        "bot=@" + str(me.get("username")),
        "chat_type=" + str(chat.get("type")),
        "msg_id=" + str(res.get("message_id")),
    )
