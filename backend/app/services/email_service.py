import os
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings

def send_reset_email(to_email: str, username: str, reset_link: str) -> bool:
    """
    Sends a password reset email using Resend API (HTTP POST over port 443).
    Falls back to Gmail SMTP if RESEND_API_KEY is missing, or console output if neither is configured.
    """
    resend_api_key = settings.RESEND_API_KEY
    smtp_email = settings.SMTP_EMAIL
    smtp_password = settings.SMTP_PASSWORD

    html_content = f"""
    <html>
      <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e2e8f0; border-radius: 8px;">
          <h2 style="color: #0d9488; margin-bottom: 20px;">CFO Lens Password Reset</h2>
          <p>Hello <strong>@{username}</strong>,</p>
          <p>We received a request to reset your password. Click the button below to set a new password. This link is valid for 15 minutes.</p>
          <div style="margin: 30px 0; text-align: center;">
            <a href="{reset_link}" style="background-color: #0d9488; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: bold; display: inline-block;">Reset Password</a>
          </div>
          <p>If you did not request a password reset, you can safely ignore this email.</p>
          <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 20px 0;" />
          <p style="font-size: 11px; color: #666;">CFO Lens V2 Dashboard Security System</p>
        </div>
      </body>
    </html>
    """

    # 1. Primary Method: Resend HTTP API (Port 443 - Cloud and Local safe)
    if resend_api_key:
        try:
            url = "https://api.resend.com/emails"
            headers = {
                "Authorization": f"Bearer {resend_api_key}",
                "Content-Type": "application/json",
            }
            payload = {
                "from": "CFO Lens Security <onboarding@resend.dev>",
                "to": [to_email],
                "subject": "Reset Your Password - CFO Lens",
                "html": html_content,
            }
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            
            if response.status_code in (200, 201):
                print(f"[Resend API] Password reset email successfully sent to {to_email}. Response: {response.json()}")
                return True
            else:
                print(f"[Resend API Error] Failed to send email to {to_email}. Status: {response.status_code}, Response: {response.text}")
                # Fallthrough to try SMTP or console output if Resend fails
        except Exception as e:
            print(f"[Resend Exception] Error sending email to {to_email} via Resend API: {e}")

    # 2. Secondary Fallback: Direct Gmail SMTP
    if smtp_email and smtp_password:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = "Reset Your Password - CFO Lens"
            msg["From"] = smtp_email
            msg["To"] = to_email
            msg.attach(MIMEText(html_content, "html"))

            server = smtplib.SMTP("smtp.gmail.com", 587, timeout=10)
            server.starttls()
            server.login(smtp_email, smtp_password)
            server.sendmail(smtp_email, to_email, msg.as_string())
            server.quit()
            print(f"[SMTP] Password reset email successfully sent to {to_email}")
            return True
        except Exception as e:
            print(f"[SMTP Error] Failed to send email to {to_email}. Error: {e}")

    # 3. Tertiary Development Fallback: Console Output
    print("\n" + "="*80)
    print("                 DEVELOPMENT PASSWORD RESET CONSOLE OUTPUT                 ")
    print("="*80)
    print(f"Target User : @{username} ({to_email})")
    print(f"Reset Link  : {reset_link}")
    print("="*80 + "\n")
    return True

