# ============================================================
# app/services/email_service.py
# Email sending logic using fastapi-mail.
#
# Two emails are sent on every contact form submission:
#   1. Notification email  → YOU (the portfolio owner) with full message details
#   2. Confirmation email  → the person who contacted you (auto-reply)
# ============================================================

import logging
from typing import Optional

from fastapi_mail import FastMail, MessageSchema, MessageType, ConnectionConfig

from app.core.config import settings

logger = logging.getLogger(__name__)


# ── Build the FastMail ConnectionConfig from settings ─────────
def _get_mail_config() -> ConnectionConfig:
    """
    Creates a ConnectionConfig from .env values.
    Called lazily so the app can start even if email is not configured.
    """
    return ConnectionConfig(
        MAIL_USERNAME=settings.MAIL_USERNAME,
        MAIL_PASSWORD=settings.MAIL_PASSWORD,
        MAIL_FROM=settings.MAIL_FROM,
        MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
        MAIL_PORT=settings.MAIL_PORT,
        MAIL_SERVER=settings.MAIL_SERVER,
        MAIL_STARTTLS=settings.MAIL_STARTTLS,
        MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
        USE_CREDENTIALS=True,
        VALIDATE_CERTS=True,
    )


# ── HTML email templates ──────────────────────────────────────

def _owner_notification_html(
    name: str,
    email: str,
    subject: Optional[str],
    message: str,
    ip: Optional[str],
) -> str:
    """
    Rich HTML email sent to the portfolio owner (YOU).
    Shows all submitted form details.
    """
    subject_row = f"<tr><td style='padding:8px 0;color:#888;font-family:monospace;'>Subject</td><td style='padding:8px 16px;color:#f0f0f5;font-family:monospace;'>{subject or '—'}</td></tr>"
    return f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#0A0A0F;font-family:'DM Sans',sans-serif;">
  <div style="max-width:600px;margin:40px auto;background:#16161F;border-radius:16px;overflow:hidden;border:1px solid #1E1E2E;">

    <!-- Header bar -->
    <div style="height:4px;background:linear-gradient(90deg,#00FFC2,#9B5DE5,#FF6B35);"></div>

    <div style="padding:40px;">
      <!-- Title -->
      <div style="display:flex;align-items:center;gap:12px;margin-bottom:32px;">
        <div style="width:40px;height:40px;background:#00FFC2;border-radius:8px;display:flex;align-items:center;justify-content:center;">
          <span style="font-size:20px;">✉️</span>
        </div>
        <div>
          <h1 style="margin:0;font-size:22px;color:#F0F0F5;font-family:monospace;letter-spacing:2px;">NEW CONTACT MESSAGE</h1>
          <p style="margin:4px 0 0;font-size:12px;color:#44445A;font-family:monospace;">// portfolio.backend.notification</p>
        </div>
      </div>

      <!-- Details table -->
      <table style="width:100%;border-collapse:collapse;margin-bottom:24px;">
        <tr style="border-bottom:1px solid #1E1E2E;">
          <td style="padding:8px 0;color:#888;font-family:monospace;font-size:13px;width:120px;">From</td>
          <td style="padding:8px 16px;color:#00FFC2;font-family:monospace;font-size:13px;font-weight:bold;">{name}</td>
        </tr>
        <tr style="border-bottom:1px solid #1E1E2E;">
          <td style="padding:8px 0;color:#888;font-family:monospace;font-size:13px;">Email</td>
          <td style="padding:8px 16px;font-size:13px;"><a href="mailto:{email}" style="color:#9B5DE5;font-family:monospace;">{email}</a></td>
        </tr>
        {subject_row}
        <tr>
          <td style="padding:8px 0;color:#888;font-family:monospace;font-size:13px;">IP</td>
          <td style="padding:8px 16px;color:#44445A;font-family:monospace;font-size:13px;">{ip or 'unknown'}</td>
        </tr>
      </table>

      <!-- Message body -->
      <div style="background:#111118;border-radius:12px;padding:24px;border-left:3px solid #00FFC2;margin-bottom:32px;">
        <p style="margin:0 0 8px;font-family:monospace;font-size:11px;color:#44445A;letter-spacing:2px;">MESSAGE</p>
        <p style="margin:0;color:#F0F0F5;line-height:1.7;font-size:14px;">{message}</p>
      </div>

      <!-- Reply button -->
      <a href="mailto:{email}?subject=Re: {subject or 'Your message'}"
         style="display:inline-block;padding:12px 28px;background:#00FFC2;color:#0A0A0F;font-family:monospace;font-weight:bold;font-size:13px;border-radius:8px;text-decoration:none;letter-spacing:1px;">
        REPLY TO {name.upper()} →
      </a>
    </div>

    <!-- Footer -->
    <div style="padding:20px 40px;border-top:1px solid #1E1E2E;background:#111118;">
      <p style="margin:0;font-family:monospace;font-size:11px;color:#44445A;">
        This notification was sent by your Portfolio Backend · {settings.APP_NAME}
      </p>
    </div>
  </div>
</body>
</html>
"""


def _visitor_confirmation_html(name: str, owner_name: str = "the developer") -> str:
    """
    Auto-reply confirmation email sent to the visitor.
    Professional and friendly — reassures them their message was received.
    """
    return f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#0A0A0F;font-family:'DM Sans',sans-serif;">
  <div style="max-width:600px;margin:40px auto;background:#16161F;border-radius:16px;overflow:hidden;border:1px solid #1E1E2E;">

    <div style="height:4px;background:linear-gradient(90deg,#00FFC2,#9B5DE5,#FF6B35);"></div>

    <div style="padding:40px;">
      <h1 style="font-family:monospace;font-size:28px;letter-spacing:3px;color:#F0F0F5;margin:0 0 8px;">
        GOT YOUR MESSAGE
      </h1>
      <p style="font-family:monospace;font-size:12px;color:#44445A;margin:0 0 32px;">// auto_reply.confirmation</p>

      <p style="color:#8888A8;line-height:1.8;font-size:15px;">
        Hey <strong style="color:#00FFC2;">{name}</strong>, 👋
      </p>
      <p style="color:#8888A8;line-height:1.8;font-size:15px;">
        Thanks for reaching out! Your message has been received and I'll get back to you
        as soon as possible — usually within <strong style="color:#F0F0F5;">24 hours</strong>.
      </p>
      <p style="color:#8888A8;line-height:1.8;font-size:15px;">
        In the meantime, feel free to check out my projects on GitHub or connect on LinkedIn.
      </p>

      <div style="margin:32px 0;padding:20px;background:#111118;border-radius:12px;border:1px solid #1E1E2E;">
        <p style="margin:0;font-family:monospace;font-size:12px;color:#44445A;letter-spacing:2px;">WHAT HAPPENS NEXT</p>
        <ul style="color:#8888A8;font-size:14px;line-height:2;padding-left:20px;margin:12px 0 0;">
          <li>Your message is saved in my portfolio database</li>
          <li>I received an instant notification</li>
          <li>I'll reply directly to this email address</li>
        </ul>
      </div>

      <p style="color:#44445A;font-family:monospace;font-size:13px;">
        Cheers,<br>
        <span style="color:#00FFC2;">{owner_name}</span>
      </p>
    </div>

    <div style="padding:20px 40px;border-top:1px solid #1E1E2E;background:#111118;">
      <p style="margin:0;font-family:monospace;font-size:11px;color:#44445A;">
        You're receiving this because you submitted a contact form on my portfolio.
      </p>
    </div>
  </div>
</body>
</html>
"""


# ── Public email-sending functions ────────────────────────────

async def send_contact_notification(
    name: str,
    email: str,
    message: str,
    subject: Optional[str] = None,
    ip: Optional[str] = None,
) -> bool:
    """
    Sends TWO emails:
      1. Notification → OWNER_EMAIL (you)
      2. Confirmation → visitor's email

    Returns True on success, False on failure (so the API
    still returns 200 even if email is misconfigured).
    """
    # Guard: skip if email is not configured
    if not settings.MAIL_USERNAME or not settings.OWNER_EMAIL:
        logger.warning(
            "Email not configured (MAIL_USERNAME or OWNER_EMAIL missing). "
            "Skipping email send."
        )
        return False

    try:
        mail = FastMail(_get_mail_config())

        # ── Email 1: Notify the portfolio owner ──────────────
        owner_msg = MessageSchema(
            subject=f"🔔 New Portfolio Contact from {name}",
            recipients=[settings.OWNER_EMAIL],
            body=_owner_notification_html(name, email, subject, message, ip),
            subtype=MessageType.html,
        )
        await mail.send_message(owner_msg)
        logger.info(f"Owner notification email sent to {settings.OWNER_EMAIL}")

        # ── Email 2: Auto-reply to the visitor ───────────────
        reply_msg = MessageSchema(
            subject="Thanks for reaching out! 👋",
            recipients=[email],
            body=_visitor_confirmation_html(name),
            subtype=MessageType.html,
        )
        await mail.send_message(reply_msg)
        logger.info(f"Confirmation email sent to {email}")

        return True

    except Exception as exc:
        # Log the error but don't crash the API endpoint
        logger.error(f"Failed to send email: {exc}", exc_info=True)
        return False
