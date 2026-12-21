import os, json, smtplib, urllib.request
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
DOT = chr(46)
SLASH = chr(47)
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
    if not os.path.exists("pending_post" + DOT + "json"):
        return
    with open("pending_post" + DOT + "json", "r", encoding="utf-8") as f:
        pending = json.load(f)
    if pending.get("status") != "pending":
        return
    token = os.environ["TG_BOT_TOKEN"]
    chat_id = str(os.environ["TG_CHAT_ID"]).strip()
    prompt_msg_id = int(pending.get("prompt_message_id", 0))
    updates = tg_api(token, "getUpdates", {"limit": 50})
    approved = False
    for u in updates.get("result", []):
        msg = u.get("message") or {}
        if str(msg.get("chat", {}).get("id", "")) != chat_id:
            continue
        if int(msg.get("message_id", 0)) <= prompt_msg_id:
            continue
        txt = (msg.get("text") or "").strip().upper()
        if txt in ("YES", "Y", "APPROVE", "PUBLISH"):
            approved = True
            break
    if not approved:
        return
    send_blogger_email(pending["title"], pending["html"])
    pending["status"] = "published"
    with open("pending_post" + DOT + "json", "w", encoding="utf-8") as f:
        json.dump(pending, f, indent=2)
    hist_file = "history" + DOT + "json"
    hist = []
    if os.path.exists(hist_file):
        with open(hist_file, "r", encoding="utf-8") as f:
            hist = json.load(f)
    hist.append({"date": pending.get("date", ""), "title": pending["title"], "topic_id": pending.get("topic_id", "")})
    with open(hist_file, "w", encoding="utf-8") as f:
        json.dump(hist, f, indent=2)
    tg_api(token, "sendMessage", {"chat_id": chat_id, "text": "Published Live! " + pending["title"]})
main()
