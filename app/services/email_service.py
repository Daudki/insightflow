"""Email service for verification, notifications, and newsletters."""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config.settings import settings


class EmailService:
    """Handles all outgoing email communication."""

    @staticmethod
    def _send_email(to_email: str, subject: str, html_body: str) -> bool:
        """Core email sending method using SMTP."""
        if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
            # In development, save email to file for inspection
            import os
            from datetime import datetime
            log_dir = "email_logs"
            os.makedirs(log_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_email = to_email.replace("@", "_at_").replace(".", "_")
            filename = f"{log_dir}/{timestamp}_{safe_email}.html"
            with open(filename, "w") as f:
                f.write(html_body)
            print(f"[DEV EMAIL] To: {to_email}, Subject: {subject} -> saved to {filename}")
            return True
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = settings.EMAIL_FROM
            msg["To"] = to_email
            msg.attach(MIMEText(html_body, "html"))

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.sendmail(settings.EMAIL_FROM, to_email, msg.as_string())
            return True
        except Exception as e:
            print(f"Email sending failed: {e}")
            return False

    @staticmethod
    def send_verification_email(email: str, token: str, otp: str = "") -> bool:
        """Send email verification link and OTP."""
        verify_url = f"{settings.APP_URL}/auth/verify?token={token}"
        otp_block = ""
        if otp:
            otp_block = f"""
            <div style="background:#f3f4f6;border-radius:8px;padding:20px;text-align:center;margin:20px 0;">
                <p style="color:#6b7280;font-size:14px;margin:0 0 8px;">Or enter this verification code:</p>
                <div style="font-size:36px;font-weight:bold;color:#1a1a2e;letter-spacing:8px;font-family:monospace;">{otp}</div>
                <p style="color:#6b7280;font-size:12px;margin:8px 0 0;">Expires in 1 hour</p>
            </div>
            """
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;padding:20px;">
            <h2 style="color:#1a1a2e;">Verify Your Email</h2>
            <p>Thank you for registering on {settings.APP_NAME}. Please verify your email address to get started:</p>
            <div style="text-align:center;margin:24px 0;">
                <a href="{verify_url}" style="background:#3b82f6;color:white;padding:12px 24px;text-decoration:none;border-radius:8px;display:inline-block;font-size:16px;">
                    Verify Email
                </a>
            </div>
            {otp_block}
            <p style="color:#6b7280;font-size:14px;border-top:1px solid #e5e7eb;padding-top:16px;">
                If you didn't create an account on {settings.APP_NAME}, you can ignore this email.
            </p>
        </div>
        """
        return EmailService._send_email(email, f"Verify Your Email - {settings.APP_NAME}", html)

    @staticmethod
    def send_password_reset_email(email: str, token: str) -> bool:
        """Send password reset link."""
        reset_url = f"{settings.APP_URL}/auth/reset-password?token={token}"
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;padding:20px;">
            <h2 style="color:#1a1a2e;">Reset Your Password</h2>
            <p>We received a request to reset your password. Click the button below:</p>
            <a href="{reset_url}" style="background:#3b82f6;color:white;padding:12px 24px;text-decoration:none;border-radius:8px;display:inline-block;">
                Reset Password
            </a>
            <p style="color:#666;font-size:14px;margin-top:20px;">
                This link expires in 1 hour. If you didn't request this, ignore this email.
            </p>
        </div>
        """
        return EmailService._send_email(email, f"Reset Your Password - {settings.APP_NAME}", html)