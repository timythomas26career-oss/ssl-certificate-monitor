import logging
from datetime import datetime

from config import S3_BUCKET, S3_REGION, S3_ENCRYPTION

logger = logging.getLogger("CertiVaultSentinel")


def upload_to_s3(file_path):
    """
    Uploads the HTML report to the configured S3 bucket with AES256 encryption.

    Args:
        file_path (str): Absolute path to the file to upload.

    Returns:
        bool: True if upload succeeded, False otherwise.
    """
    if not S3_BUCKET:
        logger.warning("S3 upload skipped: CERTIVAULT_S3_BUCKET environment variable not set.")
        return False

    try:
        import boto3
        from botocore.exceptions import BotoCoreError, ClientError
    except ImportError:
        logger.error("boto3 is not installed. Run: pip install boto3")
        return False

    date_str = datetime.now().strftime("%Y%m%d")
    object_key = f"reports/ssl_report_{date_str}.html"

    try:
        s3_client = boto3.client("s3", region_name=S3_REGION)
        s3_client.upload_file(
            Filename=file_path,
            Bucket=S3_BUCKET,
            Key=object_key,
            ExtraArgs={"ServerSideEncryption": S3_ENCRYPTION},
        )
        s3_url = f"https://{S3_BUCKET}.s3.{S3_REGION}.amazonaws.com/{object_key}"
        logger.info("Report successfully uploaded to S3: %s", s3_url)
        return True
    except (BotoCoreError, ClientError) as e:
        logger.error("S3 upload failed: %s", e)
    except Exception as e:
        logger.error("Unexpected error during S3 upload: %s", e)

    return False
