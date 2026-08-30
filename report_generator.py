from datetime import datetime

from config import STATUS_CRITICAL, STATUS_WARNING, STATUS_SAFE, STATUS_ERROR


def _status_color(status):
    """Return the inline CSS colour for a given status."""
    return {
        STATUS_CRITICAL: "#dc3545",
        STATUS_WARNING: "#fd7e14",
        STATUS_SAFE: "#28a745",
        STATUS_ERROR: "#6c757d",
    }.get(status, "#6c757d")


def _build_summary_counts(results):
    """Build a dictionary of status counts from the results list."""
    counts = {s: 0 for s in (STATUS_CRITICAL, STATUS_WARNING, STATUS_SAFE, STATUS_ERROR)}
    for r in results:
        status = r.get("status", STATUS_ERROR)
        counts[status] = counts.get(status, 0) + 1
    return counts


def generate_html_report(results):
    """
    Generates a fully styled professional HTML report with CertiVault Sentinel branding.

    Args:
        results (list): A list of dicts from ssl_checker.check_ssl().

    Returns:
        str: The absolute path to the generated HTML file.
    """
    from pathlib import Path
    from config import REPORT_DIR

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    date_str = datetime.now().strftime("%Y%m%d")
    report_path = REPORT_DIR / f"ssl_report_{date_str}.html"

    counts = _build_summary_counts(results)

    def _summary_card(label, count, color):
        return f"""
            <div class="summary-card" style="border-left: 4px solid {color};">
                <div class="summary-count" style="color: {color};">{count}</div>
                <div class="summary-label">{label}</div>
            </div>"""

    summary_html = ""
    summary_html += _summary_card("CRITICAL", counts[STATUS_CRITICAL], "#dc3545")
    summary_html += _summary_card("WARNING", counts[STATUS_WARNING], "#fd7e14")
    summary_html += _summary_card("SAFE", counts[STATUS_SAFE], "#28a745")
    summary_html += _summary_card("ERROR", counts[STATUS_ERROR], "#6c757d")

    rows_html = ""
    for r in results:
        color = _status_color(r["status"])
        days = r.get("days_remaining")
        days_display = str(days) if days is not None else "—"
        rows_html += f"""
            <tr>
                <td>{r['domain']}</td>
                <td>{r['expiry_date']}</td>
                <td>{days_display}</td>
                <td style="color: {color}; font-weight: 600;">{r['status']}</td>
            </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CertiVault Sentinel&trade; — SSL Compliance Report</title>
    <style>
        *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: #f4f6f9; color: #1a1a2e; padding: 40px 20px; line-height: 1.6;
        }}
        .container {{ max-width: 1100px; margin: 0 auto; }}
        .header {{
            background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
            color: #fff; padding: 30px 40px; border-radius: 12px; margin-bottom: 30px;
            display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;
        }}
        .header h1 {{ font-size: 1.8rem; font-weight: 700; letter-spacing: 0.5px; }}
        .header h1 small {{ font-size: 1rem; font-weight: 400; opacity: 0.8; display: block; }}
        .header .timestamp {{ font-size: 0.95rem; opacity: 0.85; }}
        .summary-row {{
            display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 16px; margin-bottom: 30px;
        }}
        .summary-card {{
            background: #fff; padding: 20px; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.06);
            text-align: center;
        }}
        .summary-count {{ font-size: 2.2rem; font-weight: 700; }}
        .summary-label {{ font-size: 0.85rem; text-transform: uppercase; letter-spacing: 1px; color: #6c757d; margin-top: 4px; }}
        .table-wrapper {{
            background: #fff; border-radius: 12px; box-shadow: 0 2px 12px rgba(0,0,0,0.06); overflow-x: auto;
        }}
        table {{ width: 100%; border-collapse: collapse; min-width: 600px; }}
        thead {{ background: #302b63; color: #fff; }}
        th {{ padding: 14px 18px; text-align: left; font-weight: 600; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.5px; }}
        td {{ padding: 12px 18px; border-bottom: 1px solid #e9ecef; font-size: 0.95rem; }}
        tr:last-child td {{ border-bottom: none; }}
        tr:hover {{ background: #f8f9fa; }}
        .footer {{
            text-align: center; margin-top: 30px; font-size: 0.85rem; color: #6c757d;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div>
                <h1>CertiVault Sentinel&trade; <small>SSL Compliance Report</small></h1>
            </div>
            <div class="timestamp">Generated: {timestamp}</div>
        </div>

        <div class="summary-row">
            {summary_html}
        </div>

        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>Domain</th>
                        <th>Expiry Date</th>
                        <th>Days Remaining</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
        </div>

        <div class="footer">
            CertiVault Sentinel&trade; &mdash; Automated SSL Certificate Monitoring &middot; {timestamp}
        </div>
    </div>
</body>
</html>"""

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html)

    return str(report_path.resolve())
