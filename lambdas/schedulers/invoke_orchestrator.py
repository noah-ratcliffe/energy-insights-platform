"""Shared helper to invoke the EnergyInsight Orchestrator AgentCore runtime."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

DEFAULT_REGION = os.environ.get("AWS_REGION", "us-east-1")
# Must match scheduler Lambda timeout in platform_stack.py (15 minutes).
READ_TIMEOUT_SECONDS = int(os.environ.get("ORCHESTRATOR_READ_TIMEOUT_SECONDS", "900"))
_BEDROCK_CLIENT_CONFIG = Config(
    read_timeout=READ_TIMEOUT_SECONDS,
    connect_timeout=60,
    retries={"max_attempts": 0},
)
INVOKE_ACTIONS = (
    "bedrock-agentcore:InvokeAgentRuntime",
    "bedrock-agentcore:InvokeAgentRuntimeForUser",
)


def invoke_orchestrator(
    prompt: str,
    *,
    session_id: str,
    user_id: str,
    orchestrator_arn: str | None = None,
) -> str:
    """
    Invoke the Orchestrator runtime with a prompt and collect the streamed response.

    Uses a stable session_id / user_id per scheduler job. Edition deduplication is
    handled by the EditionMemory service (DynamoDB), not AgentCore conversation memory.
    """
    arn = orchestrator_arn or os.environ["ORCHESTRATOR_RUNTIME_ARN"]
    client = boto3.client(
        "bedrock-agentcore",
        region_name=DEFAULT_REGION,
        config=_BEDROCK_CLIENT_CONFIG,
    )

    payload = json.dumps({"prompt": prompt}).encode("utf-8")
    logger.info(
        "Invoking orchestrator session=%s user=%s prompt_chars=%d",
        session_id,
        user_id,
        len(prompt),
    )

    invoke_kwargs: dict[str, Any] = {
        "agentRuntimeArn": arn,
        "runtimeSessionId": session_id,
        "payload": payload,
    }

    try:
        if user_id:
            response = client.invoke_agent_runtime(**invoke_kwargs, runtimeUserId=user_id)
        else:
            response = client.invoke_agent_runtime(**invoke_kwargs)
    except TypeError:
        logger.warning("runtimeUserId not supported by boto3; invoking with session_id only")
        response = client.invoke_agent_runtime(**invoke_kwargs)
    except ClientError as exc:
        if user_id and "runtimeUserId" in str(exc):
            logger.warning("runtimeUserId rejected by API; retrying without it")
            response = client.invoke_agent_runtime(**invoke_kwargs)
        else:
            raise

    return _collect_response(response)


def _collect_response(response: dict[str, Any]) -> str:
    content_type = response.get("contentType", "")

    if "text/event-stream" in content_type:
        parts: list[str] = []
        for line in response["response"].iter_lines(chunk_size=1024):
            if not line:
                continue
            decoded = line.decode("utf-8")
            if decoded.startswith("data: "):
                parts.append(decoded[6:])
        return "\n".join(parts)

    chunks: list[str] = []
    for chunk in response.get("response", []):
        if isinstance(chunk, bytes):
            chunks.append(chunk.decode("utf-8"))
    return "".join(chunks)
