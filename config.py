import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def load_env():
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    with open(env_path, "r") as f:
        for line in f:
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, _, val = stripped.partition("=")
            key = key.strip()
            val = val.strip().strip("\"'")
            if key not in os.environ:
                os.environ[key] = val


load_env()

DOMAINS_FILE = os.environ.get("CERTIVAULT_DOMAINS_FILE", str(BASE_DIR / "domains.txt"))

THRESHOLD_CRITICAL = 7
THRESHOLD_WARNING = 30

STATUS_CRITICAL = "CRITICAL"
STATUS_WARNING = "WARNING"
STATUS_SAFE = "SAFE"
STATUS_ERROR = "ERROR"

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USERNAME = os.environ.get("CERTIVAULT_SMTP_USERNAME", "")
SMTP_PASSWORD = os.environ.get("CERTIVAULT_SMTP_PASSWORD", "")
SMTP_FROM = os.environ.get("CERTIVAULT_SMTP_FROM", "")
SMTP_TO = os.environ.get("CERTIVAULT_SMTP_TO", "")

S3_BUCKET = os.environ.get("CERTIVAULT_S3_BUCKET", "")
S3_REGION = os.environ.get("CERTIVAULT_S3_REGION", "us-east-1")
S3_ENCRYPTION = "AES256"

LOG_FILE = BASE_DIR / "logs" / "sentinel.log"
REPORT_DIR = BASE_DIR / "reports"


def load_domains():
    entries = []
    path = Path(DOMAINS_FILE)
    if not path.exists():
        return entries
    with open(path, "r") as f:
        for line in f:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            parts = stripped.split()
            domain = parts[0]
            email = parts[1] if len(parts) > 1 else None
            entries.append((domain, email))
    return entries
