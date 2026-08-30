import socket
import ssl
from datetime import datetime, timezone

from config import THRESHOLD_CRITICAL, THRESHOLD_WARNING, STATUS_CRITICAL, STATUS_WARNING, STATUS_SAFE, STATUS_ERROR


def _parse_issuer(cert):
    """Extract a clean, readable issuer name from the cert dict."""
    issuer = cert.get("issuer", [])
    org = ""
    cn = ""
    for pair in issuer:
        for key, val in pair:
            if key == "organizationName":
                org = val
            elif key == "commonName" and not org:
                cn = val
    if org:
        return org
    if cn:
        return cn
    return "Unknown"


def check_ssl(domain, notify_email=None):
    """
    Opens a TLS socket connection to port 443, retrieves the SSL certificate,
    parses the notAfter field, calculates remaining days, and returns a
    dictionary with the domain, expiry_date, days_remaining, and status.

    Args:
        domain (str): The domain name to check.
        notify_email (str, optional): Email to alert on CRITICAL/WARNING.

    Returns:
        dict: A dictionary containing:
            - domain (str): The domain name.
            - expiry_date (str): The certificate expiry date string, or "N/A".
            - days_remaining (int or None): Days until expiry, or None on error.
            - status (str): CRITICAL, WARNING, SAFE, or ERROR.
            - notify_email (str or None): Contact email for alerts.
            - issuer (str): Certificate issuer name.
            - connection_status (str): "Connected" or error description.
    """
    domain = domain.lower().replace("https://", "").replace("http://", "").split("/")[0].split("?")[0]

    result = {
        "domain": domain,
        "expiry_date": "N/A",
        "days_remaining": None,
        "status": STATUS_ERROR,
        "notify_email": notify_email,
        "issuer": "N/A",
        "connection_status": "Error",
    }

    try:
        context = ssl.create_default_context()
        with socket.create_connection((domain, 443), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=domain) as tls_sock:
                cert = tls_sock.getpeercert()
                not_after = cert.get("notAfter", "")
                if not not_after:
                    result["status"] = STATUS_ERROR
                    return result

                expiry_dt = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
                now = datetime.now(timezone.utc)
                days_remaining = (expiry_dt - now).days

                result["expiry_date"] = expiry_dt.strftime("%Y-%m-%d %H:%M:%S UTC")
                result["days_remaining"] = days_remaining
                result["issuer"] = _parse_issuer(cert)
                result["connection_status"] = "Connected"

                if days_remaining <= THRESHOLD_CRITICAL:
                    result["status"] = STATUS_CRITICAL
                elif days_remaining <= THRESHOLD_WARNING:
                    result["status"] = STATUS_WARNING
                else:
                    result["status"] = STATUS_SAFE

    except socket.timeout:
        result["connection_status"] = "Connection timed out"
    except socket.gaierror:
        result["connection_status"] = "DNS resolution failed"
    except ssl.SSLError as e:
        result["connection_status"] = f"SSL error: {e}"
        if "CERTIFICATE_VERIFY_FAILED" in str(e):
            result["status"] = STATUS_CRITICAL
            result["days_remaining"] = 0
            result["expiry_date"] = "Certificate expired or invalid"
    except ConnectionRefusedError:
        result["connection_status"] = "Connection refused on port 443"
    except Exception as e:
        result["connection_status"] = str(e)[:80]

    return result
