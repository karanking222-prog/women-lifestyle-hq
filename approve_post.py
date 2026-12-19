import os
import sys
import subprocess
import json
import smtplib
import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "requests"])
import requests

def send_to_blogger(title, html_body):
    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_pass = os.environ.get("SMTP_PASS", "").strip()
    smtp_from = os.environ.get("SMTP_FROM", "").strip()
    blogger_email = os.environ.get("BLOGGER_DRAFT_EMAIL", "").strip()

    msg = MIMEMultipart("alternative")
    msg["Subject"] = title
    msg["From"] = smtp_from
    msg["To"] = blogger_email
    msg.attach(MIMEText(html_body, "html"))

    smtp_host = "smtp-relay" + chr(46) + "brevo" + chr(46) + "com"
    with smtplib.SMTP(smtp_host, 587, timeout=30) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.sendmail(smtp_from, [blogger_email], msg.as_string())

def send_telegram_msg(text):
    token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TG_CHAT_ID", "").strip()
    url = "https:" + chr(47) + chr(47) + "api" + chr(46) + "telegram" + chr(46) + "org" + chr(47) + "bot" + token + chr(47) + "sendMessage"
    resp = requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=20)
    print("Telegram reply status:", resp.status_code)

def check_telegram_approved(prompt_message_id):
    token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat_id = str(os.environ.get("TG_CHAT_ID", "")).strip()
    url = "https:" + chr(47) + chr(47) + "api" + chr(46) + "telegram" + chr(46) + "org" + chr(47) + "bot" + token + chr(47) + "getUpdates"
    resp = requests.get(url, timeout=20).json()
    for update in resp.get("result", list()):
        msg = update.get("message", dict())
        if str(msg.get("chat", dict()).get("id", "")) == chat_id:
            if msg.get("message_id", 0) > prompt_message_id:
                text = msg.get("text", "").strip().lower()
                if text in ["yes", "approve", "ok", "publish", "y"]:
                    return True
    return False

def record_in_history(title, topic, image_url):
    history = list()
    if os.path.exists("history.json"):
        try:
            with open("history.json", "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            history = list()

    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    today_ist = datetime.datetime.now(ist).strftime("%Y-%m-%d")

    history.append({
        "date": today_ist,
        "title": title,
        "topic": topic,
        "image_url": image_url
    })
    with open("history.json", "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    return len(history)

def main():
    print("Checking for pending post approval...")
    if not os.path.exists("pending_post.json"):
        print("No pending post file found.")
        return

    with open("pending_post.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    if data.get("status") != "pending":
        print("Post already published.")
        return

    if check_telegram_approved(data.get("prompt_message_id", 0)):
        send_to_blogger(data["title"], data["html_body"])
        data["status"] = "published"
        with open("pending_post.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        total_posts = record_in_history(
            data["title"],
            data.get("topic", ""),
            data.get("image_url", "")
        )
        msg_lines = [
            "Published Live! (Post #" + str(total_posts) + ")",
            "",
            data["title"] + " is now live on Blogger and queued for Pinterest!",
            "(Saved to memory so this topic and image will never repeat.)"
        ]
        send_telegram_msg("\n".join(msg_lines))
        print("Approved, published, and saved to history!")
    else:
        print("Still waiting for YES reply in Telegram.")

main()
