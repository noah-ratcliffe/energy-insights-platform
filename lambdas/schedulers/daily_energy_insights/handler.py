"""Scheduled Lambda: Daily Energy Insights newsletter at 9 AM ET."""

from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from schedulers.daily_energy_insights.prompt import build_prompt
from schedulers.invoke_orchestrator import invoke_orchestrator

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

EASTERN = ZoneInfo("America/New_York")
SESSION_ID = "scheduler-daily-energy-insights-edition"
USER_ID = "scheduler-daily-energy-insights-edition"


def handler(event, context):
    run_date = datetime.now(EASTERN).date()
    prompt = build_prompt(run_date=run_date)

    try:
        result = invoke_orchestrator(
            prompt,
            session_id=SESSION_ID,
            user_id=USER_ID,
        )
        logger.info("Daily Energy Insights completed, response_chars=%d", len(result))
        return {
            "status": "ok",
            "job": "daily_energy_insights",
            "run_date": run_date.isoformat(),
            "response_chars": len(result),
        }
    except Exception:
        logger.exception("Daily Energy Insights scheduler failed")
        raise
