#!/usr/bin/env python3
"""
CertiVault Sentinel\u2122 \u2014 SSL Certificate Monitoring & Alerting System

Orchestrates SSL certificate checks across configured domains, generates
a professional HTML report, sends it via email, and uploads it to S3.
"""

import logging
import time

from config import load_domains
from logger import setup_logger
from ssl_checker import check_ssl
from report_generator import generate_html_report
from email_sender import send_report_email
from s3_uploader import upload_to_s3
from milestone_alerts import process_milestone_alerts

logger = logging.getLogger("CertiVaultSentinel")


def main():
    """Main entry point. Runs the full SSL monitoring pipeline."""
    start_time = time.time()
    setup_logger()

    logger.info("=" * 60)
    logger.info("CertiVault Sentinel\u2122 \u2014 SSL Monitoring Run Started")
    logger.info("=" * 60)

    domains = load_domains()
    if not domains:
        logger.warning("No domains found in domains.txt. Exiting.")
        logger.info("Total execution time: 0.00 seconds")
        return

    logger.info("Loaded %d domain(s) for checking", len(domains))
    results = []

    for domain, email in domains:
        logger.info("Checking SSL for: %s", domain)
        result = check_ssl(domain, notify_email=email)
        results.append(result)
        days = result.get("days_remaining")
        days_str = f"{days} day(s)" if days is not None else "N/A"
        logger.info(
            "  -> %s | Expires: %s | Days left: %s | Status: %s",
            result["domain"],
            result["expiry_date"],
            days_str,
            result["status"],
        )

    logger.info("All domain checks complete. Generating report...")

    report_path = generate_html_report(results)
    logger.info("HTML report generated: %s", report_path)

    send_report_email(report_path, results=results)
    upload_to_s3(report_path)

    alerts_sent = process_milestone_alerts(results)
    if alerts_sent:
        logger.info("Milestone alerts sent: %d", alerts_sent)
    else:
        logger.info("No milestone alerts needed at this time.")

    elapsed = time.time() - start_time
    logger.info("=" * 60)
    logger.info("CertiVault Sentinel\u2122 run finished in %.2f seconds", elapsed)
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
