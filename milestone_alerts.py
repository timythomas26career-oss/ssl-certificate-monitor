"""
Milestone-based SSL certificate alerting system.

Sends email notifications only when a certificate crosses specific
day-remaining thresholds, preventing alert fatigue.
"""

import json
import smtplib
import logging
from pathlib import Path
from email.mime.text import MIMEText

from config import BASE_DIR, SMTP_SERVER, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM

logger = logging.getLogger("CertiVaultSentinel")

MILESTONES = [30, 15, 10, 7, 3, 1]

MILESTONE_LABELS = {
    30: "Warning Alert",
    15: "Warning Alert",
    10: "Critical Alert",
    7: "Critical Alert",
    3: "Critical Alert",
    1: "Final Expiry Alert",
}

DATA_DIR = BASE_DIR / "data"
MILESTONES_FILE = DATA_DIR / "milestones.json"


def _load_tracker():
    """Load the milestone tracker JSON. Returns {domain: [milestones_sent]}."""
    if MILESTONES_FILE.exists():
        try:
            with open(MILESTONES_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, ValueError):
            pass
    return {}


def _save_tracker(tracker):
    """Save the milestone tracker to disk."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(MILESTONES_FILE, "w") as f:
        json.dump(tracker, f, indent=2)


def _send_milestone_email(domain, days_remaining, milestone, notify_email=None):
    """
    Send a single milestone alert email.

    Args:
        domain (str): The domain name.
        days_remaining (int): Days until certificate expiry.
        milestone (int): The milestone threshold hit.
        notify_email (str or None): Recipient; falls back to SMTP_TO config.

    Returns:
        bool: True if sent successfully.
    """
    recipients = [notify_email] if notify_email else []
    if not recipients:
        from config import SMTP_TO
        recipients = [r.strip() for r in SMTP_TO.split(",") if r.strip()] if SMTP_TO else []
    if not recipients:
        logger.warning("Milestone alert not sent: no recipient configured for %s", domain)
        return False

    if not all([SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM]):
        logger.warning("Milestone alert not sent: SMTP env vars not fully configured.")
        return False

    label = MILESTONE_LABELS.get(milestone, "Alert")
    if days_remaining == 1:
        severity = "FINAL EXPIRY"
        urgency = "Immediate action required — certificate expires TOMORROW!"
    elif days_remaining <= 3:
        severity = "CRITICAL"
        urgency = "Certificate is expiring within days!"
    elif days_remaining <= 10:
        severity = "CRITICAL"
        urgency = "Certificate expiring very soon."
    elif days_remaining <= 15:
        severity = "WARNING"
        urgency = "Certificate expiring within two weeks."
    else:
        severity = "WARNING"
        urgency = "Plan for certificate renewal."

    subject = f"[{severity}] {domain} SSL Certificate — {days_remaining} Day(s) Remaining"
    body = (
        f"CertiVault Sentinel\u2122 Milestone Alert\n\n"
        f"Domain:        {domain}\n"
        f"Days Left:     {days_remaining}\n"
        f"Milestone:     {milestone} days — {label}\n"
        f"Status:        {severity}\n\n"
        f"{urgency}\n\n"
        f"Please take appropriate action to renew the SSL certificate."
    )

    msg = MIMEText(body, "plain")
    msg["From"] = SMTP_FROM
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject

    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=15)
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.sendmail(SMTP_FROM, recipients, msg.as_string())
        server.quit()
        logger.info("Milestone alert [%dd] sent for %s to %s", milestone, domain, ", ".join(recipients))
        return True
    except smtplib.SMTPAuthenticationError:
        logger.error("SMTP authentication failed for milestone alert.")
    except smtplib.SMTPException as e:
        logger.error("SMTP error sending milestone alert: %s", e)
    except Exception as e:
        logger.error("Unexpected error sending milestone alert: %s", e)

    return False


def process_milestone_alerts(results):
    """
    Check each result against milestone thresholds and send alerts
    for milestones not yet notified.

    Args:
        results (list): List of SSL check result dicts.

    Returns:
        int: Number of milestone alerts sent.
    """
    tracker = _load_tracker()
    sent_count = 0

    for result in results:
        domain = result["domain"]
        days = result.get("days_remaining")
        notify_email = result.get("notify_email")

        if days is None or days < 0:
            continue

        if domain not in tracker:
            tracker[domain] = []

        already_sent = set(tracker[domain])

        for milestone in MILESTONES:
            if days <= milestone and milestone not in already_sent:
                sent = _send_milestone_email(domain, days, milestone, notify_email)
                if sent:
                    tracker[domain].append(milestone)
                    sent_count += 1

    _save_tracker(tracker)
    return sent_count
