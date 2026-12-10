"""Minimal SMTP mailer used for email confirmation codes."""
import smtplib
import ssl
from email.message import EmailMessage

from flask import current_app


def mail_is_configured():
    return bool(current_app.config.get("MAIL_SERVER"))


def send_email(to_email, subject, body):
    """Send a plain-text email. Returns (sent, error_code_or_message)."""
    server = current_app.config.get("MAIL_SERVER")
    sender = current_app.config.get("MAIL_DEFAULT_SENDER") or current_app.config.get("MAIL_USERNAME")
    if not server or not sender:
        return False, "not_configured"

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = to_email
    message.set_content(body)

    port = int(current_app.config.get("MAIL_PORT") or 587)
    username = current_app.config.get("MAIL_USERNAME")
    password = current_app.config.get("MAIL_PASSWORD")
    use_tls = bool(current_app.config.get("MAIL_USE_TLS"))
    timeout = int(current_app.config.get("MAIL_TIMEOUT") or 10)

    try:
        if port == 465:
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(server, port, timeout=timeout, context=context) as smtp:
                if username:
                    smtp.login(username, password or "")
                smtp.send_message(message)
        else:
            with smtplib.SMTP(server, port, timeout=timeout) as smtp:
                smtp.ehlo()
                if use_tls:
                    smtp.starttls(context=ssl.create_default_context())
                    smtp.ehlo()
                if username:
                    smtp.login(username, password or "")
                smtp.send_message(message)
        return True, None
    except Exception as exc:  # SMTP failures must not crash the account page
        current_app.logger.warning("Email delivery failed for %s: %s", to_email, exc)
        return False, str(exc)
