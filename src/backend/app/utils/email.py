"""Email sending utilities using SendGrid or other SMTP providers."""

import logging
from typing import Optional
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib

from app.config import settings

logger = logging.getLogger(__name__)


class EmailProvider:
    """Base class for email providers."""
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
    ) -> bool:
        """Send an email. Returns True if successful."""
        raise NotImplementedError


class SendGridProvider(EmailProvider):
    """SendGrid email provider using their Python library."""
    
    def __init__(self):
        """Initialize SendGrid provider."""
        try:
            from sendgrid import SendGridAPIClient
            from sendgrid.helpers.mail import Mail, Email, To
            
            self.sg = SendGridAPIClient(settings.sendgrid_api_key)
            self.Mail = Mail
            self.Email = Email
            self.To = To
        except ImportError:
            raise ImportError("sendgrid library not installed. Run: pip install sendgrid")
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
    ) -> bool:
        """Send email via SendGrid API."""
        try:
            message = self.Mail(
                from_email=settings.emails_from_email,
                to_emails=to_email,
                subject=subject,
                plain_text_content=text_content or "",
                html_content=html_content,
            )
            
            response = self.sg.send(message)
            
            if response.status_code in (200, 201, 202):
                logger.info(f"Email sent to {to_email}")
                return True
            else:
                logger.error(f"SendGrid error: {response.status_code} - {response.body}")
                return False
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {str(e)}")
            return False


class SMTPProvider(EmailProvider):
    """Generic SMTP email provider."""
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
    ) -> bool:
        """Send email via SMTP."""
        try:
            # Create message with both plain text and HTML
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = settings.emails_from_email
            message["To"] = to_email
            
            # Attach plain text version
            if text_content:
                text_part = MIMEText(text_content, "plain")
                message.attach(text_part)
            
            # Attach HTML version (preferred if both present)
            html_part = MIMEText(html_content, "html")
            message.attach(html_part)
            
            # Connect and send
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
                if settings.smtp_use_tls:
                    server.starttls()
                
                if settings.smtp_user and settings.smtp_password:
                    server.login(settings.smtp_user, settings.smtp_password)
                
                server.send_message(message)
            
            logger.info(f"Email sent to {to_email} via SMTP")
            return True
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {str(e)}")
            return False


class ConsoleEmailProvider(EmailProvider):
    """Development provider that logs emails to console instead of sending."""
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
    ) -> bool:
        """Log email to console (development only)."""
        logger.info(f"\n{'='*60}")
        logger.info(f"EMAIL TO: {to_email}")
        logger.info(f"SUBJECT: {subject}")
        logger.info(f"{'='*60}")
        logger.info(f"TEXT VERSION:\n{text_content or '(none)'}")
        logger.info(f"-" * 60)
        logger.info(f"HTML VERSION:\n{html_content}")
        logger.info(f"{'='*60}\n")
        return True


def get_email_provider() -> EmailProvider:
    """Get the configured email provider based on settings."""
    if settings.email_provider == "sendgrid":
        if not settings.sendgrid_api_key:
            raise ValueError("SendGrid API key not configured")
        return SendGridProvider()
    elif settings.email_provider == "smtp":
        return SMTPProvider()
    elif settings.email_provider == "console":
        return ConsoleEmailProvider()
    else:
        raise ValueError(f"Unknown email provider: {settings.email_provider}")


# Global email provider instance
_email_provider: Optional[EmailProvider] = None


async def get_email_client() -> EmailProvider:
    """Get or initialize the email provider."""
    global _email_provider
    if _email_provider is None:
        _email_provider = get_email_provider()
    return _email_provider


async def send_verification_email(to_email: str, verification_link: str) -> bool:
    """Send account verification email."""
    subject = "Verify your FamilyHub account"
    
    # Text version
    text_content = f"""
Welcome to FamilyHub!

Please verify your email address by clicking the link below:
{verification_link}

This link will expire in 1 hour.

If you didn't create this account, you can safely ignore this email.

—
FamilyHub Team
"""
    
    # HTML version
    html_content = f"""
<html>
<body style="font-family: Arial, sans-serif; color: #333;">
    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
        <h2>Welcome to FamilyHub! 👋</h2>
        
        <p>Please verify your email address to get started.</p>
        
        <div style="margin: 30px 0;">
            <a href="{verification_link}" 
               style="background-color: #4CAF50; color: white; padding: 12px 30px; 
                      text-decoration: none; border-radius: 4px; display: inline-block;">
                Verify Email
            </a>
        </div>
        
        <p style="color: #999; font-size: 12px;">
            Or copy and paste this link in your browser:<br>
            <code>{verification_link}</code>
        </p>
        
        <p style="color: #999; font-size: 12px;">
            This link will expire in 1 hour.
        </p>
        
        <p style="margin-top: 30px; color: #999; font-size: 12px;">
            If you didn't create this account, you can safely ignore this email.
        </p>
        
        <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
        <p style="color: #999; font-size: 12px;">
            © FamilyHub Team
        </p>
    </div>
</body>
</html>
"""
    
    client = await get_email_client()
    return await client.send_email(to_email, subject, html_content, text_content)


async def send_family_invitation_email(
    to_email: str,
    inviter_name: str,
    family_name: str,
    invitation_link: str,
) -> bool:
    """Send family invitation email."""
    subject = f"{inviter_name} invited you to join {family_name} on FamilyHub"
    
    # Text version
    text_content = f"""
You're invited to FamilyHub!

{inviter_name} has invited you to join the {family_name} family on FamilyHub.

Click the link below to accept the invitation:
{invitation_link}

This link will expire in 7 days.

If you don't have a FamilyHub account yet, you'll be able to create one when you accept the invitation.

If you don't want to join this family, you can safely ignore this email.

—
FamilyHub Team
"""
    
    # HTML version
    html_content = f"""
<html>
<body style="font-family: Arial, sans-serif; color: #333;">
    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
        <h2>You're invited! 👨‍👩‍👧‍👦</h2>
        
        <p>{inviter_name} has invited you to join the <strong>{family_name}</strong> family on FamilyHub.</p>
        
        <p>FamilyHub helps families stay organized with shared activity planning and relaxing sound spaces.</p>
        
        <div style="margin: 30px 0;">
            <a href="{invitation_link}" 
               style="background-color: #2196F3; color: white; padding: 12px 30px; 
                      text-decoration: none; border-radius: 4px; display: inline-block;">
                Accept Invitation
            </a>
        </div>
        
        <p style="color: #999; font-size: 12px;">
            Or copy and paste this link in your browser:<br>
            <code>{invitation_link}</code>
        </p>
        
        <p style="color: #999; font-size: 12px;">
            This link will expire in 7 days.
        </p>
        
        <p style="color: #999; font-size: 12px;">
            If you don't have a FamilyHub account yet, you'll be able to create one when you accept the invitation.
        </p>
        
        <p style="margin-top: 30px; color: #999; font-size: 12px;">
            If you don't want to join this family, you can safely ignore this email.
        </p>
        
        <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
        <p style="color: #999; font-size: 12px;">
            © FamilyHub Team
        </p>
    </div>
</body>
</html>
"""
    
    client = await get_email_client()
    return await client.send_email(to_email, subject, html_content, text_content)



async def send_invitation_email(to_email: str, family_name: str, invitation_id: str) -> bool:
    """Send family invitation email."""
    subject = f"You're invited to join {family_name} on FamilyHub"
    
    # Build acceptance link
    acceptance_link = f"{settings.FRONTEND_URL}/invite/{invitation_id}"
    
    # Text version
    text_content = f"""
You're invited to join {family_name} on FamilyHub!

To accept the invitation, click the link below:
{acceptance_link}

This invitation will expire in 7 days.

If you don't have a FamilyHub account yet, you'll be able to create one when you accept the invitation.

If you don't want to join this family, you can safely ignore this email.

—
FamilyHub Team
"""
    
    # HTML version
    html_content = f"""
<html>
<body style="font-family: Arial, sans-serif; color: #333;">
    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
        <h2>Family Invitation 👨‍👩‍👧‍👦</h2>
        
        <p>You're invited to join <strong>{family_name}</strong> on FamilyHub!</p>
        
        <div style="margin: 30px 0;">
            <a href="{acceptance_link}" 
               style="background-color: #4CAF50; color: white; padding: 12px 30px; 
                      text-decoration: none; border-radius: 4px; display: inline-block;">
                Accept Invitation
            </a>
        </div>
        
        <p>This invitation will expire in 7 days. After that, you'll need to ask the family owner to send a new invitation.</p>
        
        <p style="color: #999; font-size: 12px;">
            If you don't have a FamilyHub account yet, you'll be able to create one when you accept the invitation.
        </p>
        
        <p style="color: #999; font-size: 12px;">
            If you don't want to join this family, you can safely ignore this email.
        </p>
        
        <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
        <p style="color: #999; font-size: 12px;">
            © FamilyHub Team
        </p>
    </div>
</body>
</html>
"""
    
    client = await get_email_client()
    return await client.send_email(to_email, subject, html_content, text_content)
