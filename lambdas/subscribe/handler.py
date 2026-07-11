"""API Gateway Lambda: subscribe an email to all newsletter lists."""

from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from email.utils import parseaddr

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_email(raw: str) -> str:
    _, addr = parseaddr(raw.strip())
    if not addr or not EMAIL_PATTERN.match(addr):
        raise ValueError(f"Invalid email address: {raw!r}")
    return addr.lower()


def _response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body),
    }


def handler(event, context):
    if event.get("httpMethod") == "OPTIONS":
        return {
            "statusCode": 204,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "POST, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type",
            },
            "body": "",
        }

    try:
        payload = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return _response(400, {"error": "Request body must be valid JSON."})

    raw_email = payload.get("email", "")
    if not raw_email:
        return _response(400, {"error": "Field 'email' is required."})

    subscriptions = payload.get("subscriptions", "").split(",")
    if not subscriptions:
        return _response(400, {"error": "Field 'subscriptions' is required."})

    try:
        email = _normalize_email(raw_email)
    except ValueError as exc:
        return _response(400, {"error": str(exc)})

    table_name = os.environ["NEWSLETTER_SUBSCRIBERS_TABLE"]
    subscriptions = [s.strip() for s in subscriptions if s.strip()]
    if not subscriptions:
        return _response(400, {"error": str(exc)})

    now = datetime.now(timezone.utc).isoformat()
    client = boto3.client("dynamodb")

    written: list[str] = []
    try:
        for subscription in subscriptions:
            client.put_item(
                TableName=table_name,
                Item={
                    "email": {"S": email},
                    "subscription": {"S": subscription},
                    "subscribedAt": {"S": now},
                },
            )
            written.append(subscription)
    except ClientError:
        logger.exception("Failed to write subscriber record for %s", email)
        return _response(500, {"error": "Failed to save subscription."})

    logger.info("Subscribed %s to %s", email, written)
    return _response(201, {
        "email": email,
        "subscriptions": written,
        "subscribedAt": now,
    })
