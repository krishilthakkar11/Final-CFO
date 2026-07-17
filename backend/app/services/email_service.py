import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings

def send_reset_email(to_email: str, username: str, reset_link: str) -> bool:
    """
    Sends a password reset email using Gmail SMTP.
    If SMTP_EMAIL or SMTP_PASSWORD is not configured, it falls back to console output.
    """
    smtp_email = settings.SMTP_EMAIL
    smtp_password = settings.SMTP_PASSWORD
    
    if not smtp_email or not smtp_password:
        print("\n" + "="*80)
        print("                 DEVELOPMENT PASSWORD RESET CONSOLE OUTPUT                 ")
        print("="*80)
        print(f"Target User : @{username} ({to_email})")
        print(f"Reset Link  : {reset_link}")
        print("="*80 + "\n")
        return True

    # Send actual email via Gmail SMTP
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "Reset Your Password - CFO Lens"
        msg["From"] = smtp_email
        msg["To"] = to_email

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
        msg.attach(MIMEText(html_content, "html"))

        # Connect to Gmail SMTP server
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(smtp_email, smtp_password)
        server.sendmail(smtp_email, to_email, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print(f"SMTP Error: Failed to send email to {to_email}. Error: {e}")
        return False
