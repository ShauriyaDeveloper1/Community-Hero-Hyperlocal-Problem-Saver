import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
import threading

def dispatch_escalation_email_async(issue_id: str, issue_title: str, reporter_email: str):
    """
    Fires off the email logic in a background thread so it doesn't block the API response.
    """
    if not reporter_email:
        print(f"[Email Agent] Skipping. No reporter_email provided for issue: {issue_id}")
        return

    thread = threading.Thread(target=_dispatch_escalation_email, args=(issue_id, issue_title, reporter_email))
    thread.daemon = True
    thread.start()

def _dispatch_escalation_email(issue_id: str, issue_title: str, reporter_email: str):
    """
    Drafts and attempts to send the escalation email.
    If SMTP fails or is unconfigured, it writes a log to Firestore.
    """
    smtp_email = os.environ.get("SMTP_EMAIL", "")
    smtp_password = os.environ.get("SMTP_PASSWORD", "")
    
    body = f"""
    Hello,

    Great news! Your civic issue report "{issue_title}" has just been verified by 5 different community members.
    
    Because of this high level of community concern, our AI system has automatically escalated the severity of this issue to HIGH and has officially forwarded the report to the Public Works Department for immediate review.

    Thank you for being a Community Hero!

    Best regards,
    The Community Hero AI Dispatch System
    """

    subject = f"Your Report was Escalated: {issue_title}"

    success = False
    error_msg = ""

    if smtp_email and smtp_password:
        try:
            msg = MIMEMultipart()
            msg['From'] = smtp_email
            msg['To'] = reporter_email
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login(smtp_email, smtp_password)
            text = msg.as_string()
            server.sendmail(smtp_email, reporter_email, text)
            server.quit()
            
            success = True
            print(f"[Email Agent] Successfully sent email to {reporter_email} for issue {issue_id}")
        except Exception as e:
            error_msg = str(e)
            print(f"[Email Agent] SMTP Error: {error_msg}")
    else:
        error_msg = "SMTP_EMAIL or SMTP_PASSWORD not configured."
        print(f"[Email Agent] Simulated sending email to {reporter_email}. (Credentials missing)")
    
    # Log the action to Firestore
    try:
        from firebase_service import get_db
        db = get_db()
        db.collection("agent_logs").add({
            "action": "escalation_email",
            "issue_id": issue_id,
            "target_email": reporter_email,
            "subject": subject,
            "body": body,
            "success": success,
            "error_msg": error_msg,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
    except Exception as e:
        print(f"[Email Agent] Failed to log to Firestore: {e}")
