import smtplib
from email.mime.text import MIMEText

from app.config import settings
from app.utils.logger import logger


def _send(recipient: str, subject: str, body: str) -> bool:
    if not settings.smtp_host:
        logger.warning("SMTP not configured, skipping email")
        return False

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = settings.smtp_user
    msg["To"] = recipient

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
            if settings.smtp_port == 587:
                server.starttls()
            if settings.smtp_user and settings.smtp_password:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
            logger.info("Email sent", extra={"to": recipient, "subject": subject})
            return True
    except Exception as e:
        logger.error("Failed to send email", extra={"to": recipient, "error": str(e)})
        return False


def send_owner_notification(
    name: str, email: str, phone: str, comment: str, sentiment: str, category: str
) -> bool:
    body = (
        f"New contact request\n\n"
        f"Name: {name}\nEmail: {email}\nPhone: {phone}\n\n"
        f"Message:\n{comment}\n\n"
        f"Sentiment: {sentiment}\nCategory: {category}"
    )
    return _send(settings.owner_email, f"[Contact Form] {name} — {category}", body)


def send_user_confirmation(name: str, user_email: str, reply: str) -> bool:
    body = (
        f"Hi {name},\n\n"
        f"Thank you for reaching out. Here is our response:\n\n"
        f"{reply}\n\n"
        f"Best regards\nThe Team"
    )
    return _send(user_email, "We received your message", body)
