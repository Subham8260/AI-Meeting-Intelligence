import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import settings


def clean_markdown(text: str) -> str:
    """Remove ALL markdown symbols from text."""
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)   # **bold** → bold
    text = re.sub(r'\*(.*?)\*',     r'\1', text)   # *italic* → italic
    text = re.sub(r'`(.*?)`',       r'\1', text)   # `code` → code
    text = re.sub(r'^#{1,6}\s+',    '',    text, flags=re.MULTILINE)  # ### heading
    text = re.sub(r'^\s*[\*\-]\s+', '• ',  text, flags=re.MULTILINE)  # bullets
    text = re.sub(r'\n{3,}',        '\n\n', text)  # extra blank lines
    return text.strip()


def markdown_to_html(text: str) -> str:
    """Convert markdown to HTML."""
    text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*(.*?)\*',     r'<em>\1</em>', text)

    lines = text.split('\n')
    html_lines = []
    in_list = False

    for line in lines:
        stripped = line.strip()
        if re.match(r'^[\*\-•]\s+', stripped):
            if not in_list:
                html_lines.append('<ul style="margin:8px 0;padding-left:20px">')
                in_list = True
            item = re.sub(r'^[\*\-•]\s+', '', stripped)
            html_lines.append(f'<li style="margin:4px 0;color:#c9d1d9">{item}</li>')
        else:
            if in_list:
                html_lines.append('</ul>')
                in_list = False
            if stripped:
                html_lines.append(f'<p style="margin:8px 0;color:#c9d1d9">{line}</p>')
            else:
                html_lines.append('<br>')

    if in_list:
        html_lines.append('</ul>')

    return '\n'.join(html_lines)


def send_meeting_email(recipients: list, email_content: str) -> dict:
    try:
        if not settings.GMAIL_SENDER or not settings.GMAIL_APP_PASSWORD:
            return {"success": False, "error": "Gmail credentials not configured in .env"}

        if not recipients:
            return {"success": False, "error": "No recipients provided"}

        # Extract subject
        subject = "Meeting Follow-up"
        body = email_content
        for line in email_content.split("\n"):
            if line.strip().startswith("SUBJECT:"):
                subject = line.split("SUBJECT:", 1)[-1].strip()
                body = email_content.replace(line, "").strip()
                break

        # ✅ Clean markdown from both subject and body
        subject    = clean_markdown(subject)
        plain_body = clean_markdown(body)
        html_body_content = markdown_to_html(body)

        html_body = f"""
        <html>
        <body style="font-family:'Segoe UI',Arial,sans-serif;background:#f4f4f4;margin:0;padding:20px;">
            <div style="max-width:600px;margin:auto;background:white;border-radius:12px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,0.1)">
                <div style="background:linear-gradient(135deg,#667eea,#764ba2);padding:24px;text-align:center">
                    <h2 style="color:white;margin:0;font-size:1.3rem">🎙️ AI Meeting Intelligence</h2>
                    <p style="color:#e2e8f0;margin:4px 0 0;font-size:0.85rem">Automated Meeting Follow-up</p>
                </div>
                <div style="padding:24px;line-height:1.7;color:#333;font-size:0.95rem">
                    {markdown_to_html(plain_body)}
                </div>
                <div style="background:#f8f9fa;padding:12px;text-align:center;color:#999;font-size:0.75rem;border-top:1px solid #eee">
                    📧 Sent via AI Meeting Intelligence • Powered by Gemini AI
                </div>
            </div>
        </body>
        </html>"""

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = f"AI Meeting Intelligence <{settings.GMAIL_SENDER}>"
        msg["To"]      = ", ".join(recipients)
        msg.attach(MIMEText(plain_body, "plain"))
        msg.attach(MIMEText(html_body,  "html"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(settings.GMAIL_SENDER, settings.GMAIL_APP_PASSWORD)
            server.sendmail(settings.GMAIL_SENDER, recipients, msg.as_string())

        return {
            "success":    True,
            "message":    f"Email sent to {len(recipients)} recipient(s)!",
            "recipients": recipients,
            "subject":    subject
        }

    except smtplib.SMTPAuthenticationError:
        return {"success": False, "error": "Gmail auth failed. Check App Password in .env"}
    except smtplib.SMTPException as e:
        return {"success": False, "error": f"SMTP error: {str(e)}"}
    except Exception as e:
        return {"success": False, "error": str(e)}