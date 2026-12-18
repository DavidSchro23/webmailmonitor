import os
import smtplib
import time
import urllib.request
from datetime import datetime, timezone
from email.message import EmailMessage

URL = "https://webmail.xxx.gruenewirtschaft.at"
STATUS_FILE = "status.txt"
RETRIES = 3
RETRY_DELAY = 20  # Sekunden zwischen den Versuchen


def check_server():
    last_error = ""
    for attempt in range(1, RETRIES + 1):
        try:
            req = urllib.request.Request(
                URL, headers={"User-Agent": "UptimeMonitor/1.0"}
            )
            with urllib.request.urlopen(req, timeout=15) as response:
                if response.status < 400:
                    return True, f"HTTP {response.status}"
                last_error = f"HTTP {response.status}"
        except Exception as e:
            last_error = str(e)

        if attempt < RETRIES:
            time.sleep(RETRY_DELAY)

    return False, last_error


def send_email(subject, body):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = os.environ["SMTP_USER"]
    msg["To"] = os.environ["ALERT_TO"]
    msg.set_content(body)

    with smtplib.SMTP_SSL(os.environ["SMTP_HOST"], 465) as smtp:
        smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
        smtp.send_message(msg)


def main():
    previous_status = "UP"
    if os.path.exists(STATUS_FILE):
        with open(STATUS_FILE, "r") as f:
            previous_status = f.read().strip()

    is_up, detail = check_server()
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    if not is_up and previous_status == "UP":
        subject = "ALARM: webmail.gruenewirtschaft.at nicht erreichbar!"
        body = f"""Der Server {URL} war bei {RETRIES} Versuchen in Folge nicht erreichbar.

Zeitpunkt: {timestamp}
Fehler: {detail}

Direktlink zum IceWarp-Formular:
https://www.icewarp.de/support/cloud-support/

--- KOPIERFERTIGER TICKET-TEXT (Severity 1) ---
Cloud Domain: webmail.gruenewirtschaft.at
Subject: Outage / Server unreachable - webmail.gruenewirtschaft.at

Description:
Our IceWarp Cloud instance (webmail.gruenewirtschaft.at) is currently unreachable for all users.
Automated monitoring failed {RETRIES} consecutive checks.
Timestamp: {timestamp}
Observed error: {detail}

Please investigate urgently.
----------------------------------------------
"""
        send_email(subject, body)
        with open(STATUS_FILE, "w") as f:
            f.write("DOWN")

    elif is_up and previous_status == "DOWN":
        send_email(
            "ENTWARNUNG: webmail.gruenewirtschaft.at wieder online",
            f"Der Server {URL} ist seit {timestamp} wieder erreichbar ({detail}).",
        )
        with open(STATUS_FILE, "w") as f:
            f.write("UP")


if __name__ == "__main__":
    main()
