"""
notification_service.py
-----------------------
Sends email notifications to the admin using Gmail SMTP.

Design:
- Uses Python's built-in smtplib — no extra dependency
- Reads config from .env (ADMIN_EMAIL, SMTP_USER, SMTP_PASSWORD)
- Degrades gracefully: if SMTP is not configured, logs to console instead
- One public function: notify_admin(subject, body)

Setup required in .env:
  ADMIN_EMAIL=your@email.com
  SMTP_USER=your@gmail.com
  SMTP_PASSWORD=your_app_password   ← Gmail App Password (not your real password)

To generate a Gmail App Password:
  Google Account → Security → 2-Step Verification → App Passwords
"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()


def notify_admin(subject: str, body: str) -> None:
    """
    Send an email notification to the admin.

    Falls back to console logging if SMTP credentials are not configured.
    This ensures the rest of the system never breaks due to missing email config.

    Args:
        subject: Email subject line
        body:    Plain text email body
    """
    admin_email = os.getenv("ADMIN_EMAIL")
    smtp_user = os.getenv("SMTP_USER")
    smtp_password = os.getenv("SMTP_PASSWORD")

    # Graceful degradation — log if SMTP not configured
    if not all([admin_email, smtp_user, smtp_password]):
        print(f"[Notification] (SMTP not configured — logging instead)")
        print(f"[Notification] TO: {admin_email or 'unset'}")
        print(f"[Notification] SUBJECT: {subject}")
        print(f"[Notification] BODY:\n{body}")
        return

    try:
        msg = MIMEMultipart()
        msg["From"] = smtp_user
        msg["To"] = admin_email
        msg["Subject"] = f"[Girl Geeks Event OS] {subject}"
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, admin_email, msg.as_string())

        print(f"[Notification] Email sent to {admin_email}: {subject}")

    except Exception as e:
        # Never crash the main flow because of a notification failure
        print(f"[Notification] Failed to send email: {e}")
