"""Scheduled Lambda: Deal Exclusive Outlook newsletter at 12 PM ET."""

from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from schedulers.deal_closure_outlook.prompt import build_prompt
from schedulers.invoke_orchestrator import invoke_orchestrator

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

EASTERN = ZoneInfo("America/New_York")
SESSION_ID = "scheduler-deal-closure-outlook-edition"
USER_ID = "scheduler-deal-closure-outlook-edition"


def handler(event, context):
    run_date = datetime.now(EASTERN).date()
    prompt = build_prompt(run_date=run_date)

    try:
        result = invoke_orchestrator(
            prompt,
            session_id=SESSION_ID,
            user_id=USER_ID,
        )
        if "NO_PUBLICATION" in result:
            logger.info(
                "No qualifying closed deal for %s; publication not sent",
                run_date.isoformat(),
            )
            return {
                "status": "skipped",
                "job": "deal_closure_outlook",
                "run_date": run_date.isoformat(),
                "reason": "no_qualifying_closed_deal",
            }

        logger.info("Deal Exclusive Outlook completed, response_chars=%d", len(result))
        return {
            "status": "ok",
            "job": "deal_closure_outlook",
            "run_date": run_date.isoformat(),
            "response_chars": len(result),
        }
    except Exception:
        logger.exception("Deal Exclusive Outlook scheduler failed")
        raise
