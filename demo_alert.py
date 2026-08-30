#!/usr/bin/env python3
"""
Demo script for viva — simulates an expiring certificate to trigger a milestone alert.

Usage: .\.venv\Scripts\python.exe demo_alert.py <domain> <days_remaining> [email]

Examples:
  .\.venv\Scripts\python.exe demo_alert.py krupanidhi.edu.in 5
  .\.venv\Scripts\python.exe demo_alert.py college.edu.in 1 admin@college.edu.in
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from milestone_alerts import _send_milestone_email
from config import BASE_DIR

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

if len(sys.argv) < 3:
    print("Usage: python demo_alert.py <domain> <days_remaining> [email]")
    print("Example: python demo_alert.py krupanidhi.edu.in 5")
    sys.exit(1)

domain = sys.argv[1].lower().replace("https://", "").replace("http://", "").split("/")[0]
days = int(sys.argv[2])
email = sys.argv[3] if len(sys.argv) > 3 else None

print(f"\n=== CertiVault Sentinel Demo Alert ===")
print(f"Domain: {domain}")
print(f"Simulated days remaining: {days}")
print(f"Notify email: {email or 'Using default SMTP_TO'}")
print()

MILESTONES = [30, 15, 10, 7, 3, 1]

sent_any = False
for m in MILESTONES:
    if days <= m:
        print(f"  Milestone hit: {m} days")
        sent = _send_milestone_email(domain, days, m, email)
        if sent:
            print(f"  Alert sent for milestone {m}")
            sent_any = True

print()
if sent_any:
    print(f"Alerts sent for all crossed milestones. Each milestone is emailed only once.")
else:
    print("No milestone threshold crossed for this day count.")
    print("Milestones: 30, 15, 10, 7, 3, 1 days.")
