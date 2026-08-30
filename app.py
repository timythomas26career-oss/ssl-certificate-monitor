#!/usr/bin/env python3
"""
CertiVault Sentinel Web Dashboard — Flask application for viewing
SSL certificate status, reports, and triggering checks from a browser.
"""

import os
import logging
from datetime import datetime
from pathlib import Path

import smtplib
from email.mime.text import MIMEText

from flask import Flask, render_template, jsonify, request, redirect, url_for

from config import load_domains, STATUS_CRITICAL, STATUS_WARNING, STATUS_SAFE, STATUS_ERROR, SMTP_SERVER, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM
from logger import setup_logger
from ssl_checker import check_ssl
from report_generator import generate_html_report
from email_sender import send_report_email
from s3_uploader import upload_to_s3
from milestone_alerts import process_milestone_alerts

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

logger = logging.getLogger("CertiVaultSentinel")

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY")


def _get_reports():
    if not REPORT_DIR.exists():
        return []
    files = sorted(REPORT_DIR.glob("ssl_report_*.html"), reverse=True)
    reports = []
    for f in files:
        try:
            date_str = f.stem.replace("ssl_report_", "")
            dt = datetime.strptime(date_str, "%Y%m%d")
            reports.append({
                "filename": f.name,
                "date": dt.strftime("%Y-%m-%d"),
                "path": str(f.relative_to(BASE_DIR)),
            })
        except ValueError:
            continue
    return reports


@app.route("/")
def dashboard():
    reports = _get_reports()
    return render_template("dashboard.html", reports=reports)


@app.route("/check", methods=["POST"])
def run_check_route():
    domains = load_domains()
    results = []
    for domain, email in domains:
        result = check_ssl(domain, notify_email=email)
        results.append(result)

    report_path = generate_html_report(results)
    send_report_email(report_path, results=results)
    upload_to_s3(report_path)
    process_milestone_alerts(results)

    return redirect(url_for("dashboard"))


@app.route("/api/check", methods=["POST"])
def api_check():
    domains = load_domains()
    results = []
    for domain, email in domains:
        result = check_ssl(domain, notify_email=email)
        results.append(result)

    report_path = generate_html_report(results)
    send_report_email(report_path, results=results)
    upload_to_s3(report_path)
    process_milestone_alerts(results)

    return jsonify({
        "status": "success",
        "report": str(Path(report_path).relative_to(BASE_DIR)),
        "results": results,
    })


@app.route("/api/status")
def api_status():
    domains = load_domains()
    results = []
    for domain, email in domains:
        result = check_ssl(domain, notify_email=email)
        results.append(result)

    counts = {s: 0 for s in (STATUS_CRITICAL, STATUS_WARNING, STATUS_SAFE, STATUS_ERROR)}
    for r in results:
        s = r.get("status", STATUS_ERROR)
        counts[s] = counts.get(s, 0) + 1

    return jsonify({
        "results": results,
        "counts": counts,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })


@app.route("/report/<filename>")
def view_report(filename):
    report_path = REPORT_DIR / filename
    if not report_path.exists():
        return "Report not found", 404
    with open(report_path, "r", encoding="utf-8") as f:
        content = f.read()
    return content


@app.route("/reports")
def reports_list():
    reports = _get_reports()
    return render_template("reports.html", reports=reports)


@app.route("/api/send-report", methods=["POST"])
def api_send_report():
    data = request.get_json()
    to_email = data.get("email", "").strip()
    if not to_email:
        return jsonify({"status": "error", "message": "No email provided"}), 400

    domains = load_domains()
    if not domains:
        return jsonify({"status": "error", "message": "No domains configured"}), 400

    results = []
    for domain, email in domains:
        result = check_ssl(domain, notify_email=email)
        results.append(result)

    report_path = generate_html_report(results)

    try:
        with open(report_path, "r", encoding="utf-8") as f:
            html_content = f.read()
    except FileNotFoundError:
        return jsonify({"status": "error", "message": "Report file not found"}), 500

    date_str = datetime.now().strftime("%Y-%m-%d")
    subject = f"CertiVault Sentinel\u2122 \u2014 SSL Compliance Report {date_str}"

    from email.mime.multipart import MIMEMultipart
    msg = MIMEMultipart("alternative")
    msg["From"] = SMTP_FROM
    msg["To"] = to_email
    msg["Subject"] = subject

    status_counts = {s: 0 for s in (STATUS_CRITICAL, STATUS_WARNING, STATUS_SAFE, STATUS_ERROR)}
    for r in results:
        s = r.get("status", STATUS_ERROR)
        status_counts[s] = status_counts.get(s, 0) + 1

    plain_text = (
        f"CertiVault Sentinel\u2122 \u2014 SSL Compliance Report\n"
        f"Date: {date_str}\n\n"
        f"Summary:\n"
        f"  CRITICAL: {status_counts[STATUS_CRITICAL]}\n"
        f"  WARNING:  {status_counts[STATUS_WARNING]}\n"
        f"  SAFE:     {status_counts[STATUS_SAFE]}\n"
        f"  ERROR:    {status_counts[STATUS_ERROR]}\n\n"
        f"Please see the attached HTML report for full details."
    )
    msg.attach(MIMEText(plain_text, "plain"))
    msg.attach(MIMEText(html_content, "html"))

    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=15)
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.sendmail(SMTP_FROM, [to_email], msg.as_string())
        server.quit()
        logger.info("On-demand report sent to %s", to_email)
        return jsonify({"status": "success", "message": f"Report sent to {to_email}"})
    except Exception as e:
        logger.error("Failed to send on-demand report to %s: %s", to_email, e)
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/check-domain", methods=["POST"])
def api_check_domain():
    data = request.get_json()
    domain = data.get("domain", "").strip().lower()
    domain = domain.replace("https://", "").replace("http://", "").split("/")[0].split("?")[0]
    if not domain:
        return jsonify({"status": "error", "message": "No domain provided"}), 400

    result = check_ssl(domain)

    return jsonify({
        "status": "success",
        "result": {
            "domain": result["domain"],
            "issuer": result.get("issuer", "N/A"),
            "expiry_date": result["expiry_date"],
            "days_remaining": result["days_remaining"],
            "status": result["status"],
            "connection_status": result.get("connection_status", "Error"),
        }
    })


if __name__ == "__main__":
    setup_logger()
    logger.info("Starting CertiVault Sentinel Web Dashboard...")
    app.run(host="0.0.0.0", port=5000, debug=True)
