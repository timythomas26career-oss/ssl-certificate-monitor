import smtplib
import logging
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config import SMTP_SERVER, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM, SMTP_TO, STATUS_CRITICAL, STATUS_WARNING, STATUS_SAFE, STATUS_ERROR

logger = logging.getLogger("CertiVaultSentinel")


def _recipients():
    """Return list of recipient emails from comma-separated SMTP_TO."""
    if not SMTP_TO:
        return []
    return [r.strip() for r in SMTP_TO.split(",") if r.strip()]


def _count_statuses(results):
    """Count statuses from a results list."""
    counts = {STATUS_CRITICAL: 0, STATUS_WARNING: 0, STATUS_SAFE: 0, STATUS_ERROR: 0}
    for r in results:
        s = r.get("status", STATUS_ERROR)
        counts[s] = counts.get(s, 0) + 1
    return counts


def send_report_email(report_path, results=None):
    """
    Sends the generated HTML report via Gmail SMTP using STARTTLS.

    Args:
        report_path (str): Absolute path to the HTML report file.
        results (list, optional): List of SSL check result dicts for summary text.
    """
    recipients = _recipients()
    if not all([SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM]) or not recipients:
        logger.warning("Email not sent: SMTP environment variables are not fully configured.")
        return False

    date_str = datetime.now().strftime("%Y-%m-%d")
    subject = f"CertiVault Sentinel\u2122 \u2014 SSL Compliance Report {date_str}"

    try:
        with open(report_path, "r", encoding="utf-8") as f:
            html_content = f.read()
    except FileNotFoundError:
        logger.error("Report file not found at %s", report_path)
        return False

    counts = _count_statuses(results) if results else {}
    plain_text = (
        f"CertiVault Sentinel\u2122 \u2014 SSL Compliance Report\n"
        f"Date: {date_str}\n\n"
        f"Summary:\n"
        f"  CRITICAL: {counts.get(STATUS_CRITICAL, 0)}\n"
        f"  WARNING:  {counts.get(STATUS_WARNING, 0)}\n"
        f"  SAFE:     {counts.get(STATUS_SAFE, 0)}\n"
        f"  ERROR:    {counts.get(STATUS_ERROR, 0)}\n\n"
        f"Please see the attached HTML report for full details."
    )

    msg = MIMEMultipart("alternative")
    msg["From"] = SMTP_FROM
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject
    msg.attach(MIMEText(plain_text, "plain"))
    msg.attach(MIMEText(html_content, "html"))

    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=15)
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.sendmail(SMTP_FROM, recipients, msg.as_string())
        server.quit()
        logger.info("Email successfully sent to %s", ", ".join(recipients))
        return True
    except smtplib.SMTPAuthenticationError:
        logger.error("SMTP authentication failed. Check your Gmail App Password.")
    except smtplib.SMTPException as e:
        logger.error("SMTP error sending email: %s", e)
    except Exception as e:
        logger.error("Unexpected error sending email: %s", e)

    return False



