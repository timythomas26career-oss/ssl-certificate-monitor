# CertiVault Sentinel&trade; &mdash; SSL Certificate Monitoring & Alerting System

Automated SSL/TLS certificate expiration monitoring with email alerts and S3 archival.

## Project Overview

CertiVault Sentinel&trade; checks SSL certificates for a list of domains and produces a professional HTML compliance report. The report is colour-coded by severity, sent via Gmail SMTP, and uploaded to Amazon S3 with AES256 encryption.

**Status thresholds:**
- **CRITICAL** &mdash; 7 days or fewer until expiry
- **WARNING** &mdash; 30 days or fewer until expiry
- **SAFE** &mdash; More than 30 days until expiry

## File Structure

```
CertiVault Sentinel/
├── main.py                # Orchestrator — runs the full pipeline
├── config.py              # Configuration constants & env-var loading
├── ssl_checker.py         # SSL certificate check logic
├── report_generator.py    # HTML report generation
├── email_sender.py        # Gmail SMTP email delivery
├── s3_uploader.py         # AWS S3 upload with AES256 encryption
├── logger.py              # Logging setup (console + file)
├── domains.txt            # List of domains to monitor (one per line)
├── requirements.txt       # Python dependencies
├── README.md              # This file
├── reports/               # Generated HTML reports (auto-created)
└── logs/
    └── sentinel.log       # Run logs (auto-created)
```

## Setup Steps

### 1. Clone or copy the project

Place the project files in your desired directory.

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
```

- **Windows:** `venv\Scripts\activate`
- **macOS / Linux:** `source venv/bin/activate`

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure domains

Edit `domains.txt` and add the domains you want to monitor, one per line. Lines starting with `#` and blank lines are ignored.

## Environment Variables

All sensitive values **must** be set via environment variables. Never hardcode credentials.

| Variable | Description | Required For |
|---|---|---|
| `CERTIVAULT_SMTP_USERNAME` | Gmail email address (e.g. `you@gmail.com`) | Email sending |
| `CERTIVAULT_SMTP_PASSWORD` | Gmail App Password (16-character) | Email sending |
| `CERTIVAULT_SMTP_FROM` | Sender email address | Email sending |
| `CERTIVAULT_SMTP_TO` | Recipient email address | Email sending |
| `CERTIVAULT_S3_BUCKET` | S3 bucket name | S3 upload |
| `CERTIVAULT_S3_REGION` | AWS region (default: `us-east-1`) | S3 upload |

### Setting environment variables

**Windows (Command Prompt):**
```cmd
set CERTIVAULT_SMTP_USERNAME=you@gmail.com
set CERTIVAULT_SMTP_PASSWORD=abcd1234efgh5678
```

**Windows (PowerShell):**
```powershell
$env:CERTIVAULT_SMTP_USERNAME = "you@gmail.com"
$env:CERTIVAULT_SMTP_PASSWORD = "abcd1234efgh5678"
```

**macOS / Linux:**
```bash
export CERTIVAULT_SMTP_USERNAME="you@gmail.com"
export CERTIVAULT_SMTP_PASSWORD="abcd1234efgh5678"
```

Alternatively, create a `.env` file and source it, or use a secrets manager.

## How to Run

```bash
python main.py
```

The pipeline will:
1. Load domains from `domains.txt`
2. Check SSL certificates for each domain
3. Generate a styled HTML report in the `reports/` directory
4. Send the report via email (if SMTP is configured)
5. Upload the report to S3 (if S3 bucket is configured)
6. Log everything to both console and `logs/sentinel.log`

## Configuring S3 Bucket with AES256 Encryption

1. **Create a bucket** (if not already created):
   ```bash
   aws s3 mb s3://your-bucket-name --region us-east-1
   ```

2. **Enable default AES256 encryption** (recommended):
   ```bash
   aws s3api put-bucket-encryption \
     --bucket your-bucket-name \
     --server-side-encryption-configuration '{
       "Rules": [
         {
           "ApplyServerSideEncryptionByDefault": {
             "SSEAlgorithm": "AES256"
           }
         }
       ]
     }'
   ```

3. **Set the environment variable:**
   ```bash
   export CERTIVAULT_S3_BUCKET=your-bucket-name
   export CERTIVAULT_S3_REGION=us-east-1
   ```

4. **AWS credentials** are resolved by boto3 in the following order:
   - Environment variables (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`)
   - `~/.aws/credentials` file
   - IAM instance profile (if running on EC2)

## Setting Up Gmail App Passwords

Gmail requires an App Password when using SMTP with 2-Step Verification enabled.

### Step-by-step guide

1. **Enable 2-Step Verification** on your Google Account:
   - Go to https://myaccount.google.com/security
   - Under "Signing in to Google", click **2-Step Verification**
   - Follow the prompts to enable it

2. **Generate an App Password:**
   - Go to https://myaccount.google.com/apppasswords
   - Sign in if prompted
   - At the bottom, under "Select app", choose **Mail**
   - Under "Select device", choose **Other (Custom name)**
   - Enter `CertiVault Sentinel` as the name
   - Click **Generate**
   - A 16-character password will appear (e.g. `abcd efgh ijkl mnop`)

3. **Use the App Password:**
   - Copy the 16-character password (remove spaces)
   - Set it as the `CERTIVAULT_SMTP_PASSWORD` environment variable
   - Set your Gmail address as `CERTIVAULT_SMTP_USERNAME` and `CERTIVAULT_SMTP_FROM`

> **Note:** If you do not see the "App passwords" option, make sure 2-Step Verification is enabled. App Passwords are not available for Google Workspace accounts that have certain admin restrictions.

## Logging

Logs are written to both the console and `logs/sentinel.log` in the following format:

```
[2026-06-11 22:30:00] [INFO] -- Checking SSL for: google.com
[2026-06-11 22:30:01] [INFO] --   -> google.com | Expires: 2026-07-10 22:30:00 UTC | Days left: 29 day(s) | Status: WARNING
```

The log tracks: domains checked, errors, email delivery status, and total execution time.

## Scheduling (Optional)

To run periodically, add a cron job (Linux/macOS) or a scheduled task (Windows):

**Cron (every day at 8 AM):**
```cron
0 8 * * * cd /path/to/CertiVault\ Sentinel && python main.py
```

**Windows Task Scheduler:**
Create a basic task that runs `python main.py` daily from the project directory.
