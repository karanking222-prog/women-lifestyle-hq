import os, json, time, smtplib, urllib.request
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
DOT, SLASH = chr(46), chr(47)
HTTPS = "https:" + SLASH + SLASH
def tg_api(token, method, payload=None):
    url = HTTPS + "api" + DOT + "telegram" + DOT + "org" + SLASH + "bot" + token + SLASH + method
    data = json.dumps(payload).encode("utf-8") if payload else None
    headers = {"Content-Type": "application/json"} if payload else {}
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))
def send_blogger_email(subject, html_body):
    host = "smtp-relay" + DOT + "brevo" + DOT + "com"
    port = 587
    user = os.environ["SMTP_USER"]
    pwd = os.environ["SMTP_PASS"]
    sender = os.environ["SMTP_FROM"]
    to_addr = os.environ["BLOGGER_DRAFT_EMAIL"]
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_addr
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    with smtplib.SMTP(host, port, timeout=30) as s:
        s.starttls()
        s.login(user, pwd)
        s.sendmail(sender, [to_addr], msg.as_string())
def main():
    pfile = "pending_post" + DOT + "json"
    if not os.path.exists(pfile):
        print("No pending_post.json found")
        return
    with open(pfile, "r", encoding="utf-8") as f:
        pending = json.load(f)
    print("Status:", pending.get("status"), "PromptID:", pending.get("prompt_message_id"))
    if pending.get("status") != "pending":
        return
    token = os.environ["TG_BOT_TOKEN"]
    chat_id = str(os.environ["TG_CHAT_ID"]).strip()
    force = os.environ.get("FORCE_PUBLISH", "").strip().lower() == "true"
    approved = force
    if not approved:
        prompt_msg_id = int(pending.get("prompt_message_id", 0))
        updates = tg_api(token, "getUpdates", {"offset": -20, "limit": 20})
        results = updates.get("result", [])
        print("Updates fetched:", len(results))
        now_ts = int(time.time())
        for u in results:
            cb = u.get("callback_query") or {}
            if cb:
                cb_cid = str(cb.get("message", {}).get("chat", {}).get("id", ""))
                if cb_cid == chat_id and cb.get("data") == "APPROVE_POST":
                    approved = True
                    try:
                        tg_api(token, "answerCallbackQuery", {"callback_query_id": cb["id"], "text": "Publishing now..."})
                    except Exception:
                        pass
                    break
            msg = u.get("message") or u.get("edited_message") or {}
            cid = str(msg.get("chat", {}).get("id", ""))
            mid = int(msg.get("message_id", 0))
            txt = (msg.get("text") or "").strip().upper()
            mdate = int(msg.get("date", 0))
            if cid == chat_id and txt in ("YES", "Y", "APPROVE", "PUBLISH") and (mid > prompt_msg_id or (now_ts - mdate) < 21600):
                approved = True
                print("Matched approval msg_id:", mid)
                break
    if not approved:
        print("No matching YES found yet")
        return
    html_content = pending.get("html_body") or pending.get("html") or ""
    send_blogger_email(pending["title"], html_content)
    pending["status"] = "published"
    with open(pfile, "w", encoding="utf-8") as f:
        json.dump(pending, f, indent=2, ensure_ascii=False)
    hfile = "history" + DOT + "json"
    hist = []
    if os.path.exists(hfile):
        with open(hfile, "r", encoding="utf-8") as f:
            hist = json.load(f)
    hist.append({"date": pending.get("date", ""), "title": pending["title"], "topic": pending.get("topic", "")})
    with open(hfile, "w", encoding="utf-8") as f:
        json.dump(hist, f, indent=2, ensure_ascii=False)
    tg_api(token, "sendMessage", {"chat_id": chat_id, "text": "Published Live! " + pending["title"]})
    print("Published Live!")
main()
