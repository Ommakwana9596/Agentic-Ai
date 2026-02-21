import smtplib
from email.message import EmailMessage
from pypdf import PdfReader
import io
import time
import re

def extract_text_from_pdf(pdf_file) -> str:
    """
    Extracts text from an uploaded PDF file stream.
    """
    try:
        reader = PdfReader(pdf_file)
        text = ""
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
        return text.strip()
    except Exception as e:
        return f"Error extracting PDF: {str(e)}"

def format_terminal_logs(logs: list) -> str:
    """
    Formats the execution logs into HTML for the custom terminal window.
    """
    html = ""
    for log in logs:
        html += f"<div class='terminal-line'>&gt; {log}</div>"
    return html

def send_email(sender_email: str, app_password: str, recipient_email: str, subject: str, body: str, attachment=None, attachment_name="Resume.pdf") -> tuple[bool, str]:
    """
    Sends an email with an optional PDF attachment.
    Includes guardrails for SMTPAuthenticationError and rate limiting.
    """
    if not sender_email or not app_password:
        return False, "Sender email and App Password are required."
        
    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = sender_email
    msg['To'] = recipient_email
    msg.set_content(body)

    if attachment:
        try:
            attachment.seek(0)
            msg.add_attachment(attachment.read(), maintype='application', subtype='pdf', filename=attachment_name)
            attachment.seek(0) # Reset pointer
        except Exception as e:
            return False, f"Failed to add attachment: {str(e)}"

    try:
        # Rate Limiting: Respect Google SMTP limits.
        # Intentionally adding a small sleep here, but for the actual agentic loop we sleep in the app.
        time.sleep(1) 
        
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(sender_email, app_password)
            smtp.send_message(msg)
            
        return True, "Email sent gracefully."
    except smtplib.SMTPAuthenticationError:
        return False, "SMTP Authentication Failed. Check App Password and Email."
    except Exception as e:
        return False, f"SMTP Error: {str(e)}"

def extract_json_block(text: str) -> str:
    """Helper to try to extract just the JSON part from a markdown response."""
    match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
    if match:
        return match.group(1)
    return text.strip()
