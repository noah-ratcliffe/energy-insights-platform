"""Prompt template for the daily Energy Insights scheduled newsletter."""

from datetime import date

DAILY_ENERGY_INSIGHTS = "daily-energy-insights"


def build_prompt(*, run_date: date) -> str:
    """Return the orchestrator prompt for today's daily energy insights edition."""
    date_str = run_date.isoformat()
    return f"""Produce and email today's **Daily Energy Insights** — a general energy
  market and deal-activity briefing.

  Run date: {date_str}
  Edition: Daily Energy Insights
  Audience: energy investment professionals
  Subscription list: {DAILY_ENERGY_INSIGHTS} (all subscribers in DynamoDB)

  ---

  ## Temporal context

  **Today IS {date_str}.** This edition covers the calendar day {date_str} — not a future
  date. When you write "today", "this morning", or "in the last 24–48 hours", anchor
  everything to {date_str} as the current day.

  - Do NOT treat {date_str} as upcoming or hypothetical.
  - When filtering news and deals, the relevant window ends on {date_str} (inclusive).

  ---

  ## Editorial standard — commentary-first, teach the reader

  This is a **general** briefing — broad market context, news, and newly announced deals.
  It is NOT a filing-driven research report.

  - Lead with **analysis and commentary** — explain **why** things matter from a banking
    and capital-markets perspective, not just what happened.
  - Use tables for prices and deal facts, but surround them with substantial prose — multiple
    paragraphs of interpretation per section.
  - Connect macro moves to transaction implications (valuation, financing, M&A timing).
  - You generally do **NOT** need fetch_sec_filings for this edition — news and market data
    are sufficient. Do not delay delivery chasing 8-Ks.

  Avoid bullet-only recaps without interpretation.

  ---

  ## Section 1 — Market Snapshot & Macro Outlook

  1. get_covered_editions(memory_type="{DAILY_ENERGY_INSIGHTS}") — review prior announced
     deals and macro_brief before researching.

  2. fetch_market_data(benchmarks=all, periods=7) for {date_str} and the prior week.

  3. Include a price comparison table: benchmark | latest | prior-day | 3-day avg |
    7-day avg | % change vs prior day | direction.

  4. Write **substantial commentary** (several paragraphs) on:
    - What is driving current price levels and recent moves — and **why** now
    - How macro (rates, USD, OPEC+, inventories, geopolitics, energy transition) links
      to energy cash flows, valuations, and deal appetite
    - What a banker or corporate development lead should watch next and why

  5. fetch_news(category=general) for energy macro, OPEC, inventories, Fed/rates, and
    major policy headlines from the last 24–48 hours **ending on {date_str}**. Synthesize
    with analytical depth — not a headline list.

  ---

  ## Section 2 — Deal Watch (new announcements only, not closures)

  CRITICAL — NO REPEATS:
  - Use get_covered_editions(memory_type="{DAILY_ENERGY_INSIGHTS}") to avoid deal
    announcements already covered in prior editions.
  - Include ONLY freshly **announced** transactions (last 24–48 hours ending on {date_str}).
  - Exclude deals that **closed** — those belong in Deal Exclusive Outlook.
  - If nothing new was announced, say so briefly in Deal Watch — do not recycle old deals.

  Discovery:
  1. fetch_news(category=deals, query="energy oil gas midstream upstream M&A deal announced")
  2. fetch_news(category=deals, query="energy acquisition merger announced investment banking")
  3. fetch_news(category=deals, query="oil gas corporate development transaction announced")

  For each new deal, write **commentary-heavy analysis** (not just a table row):
  - Parties, value, structure, advisors (from news/press — no SEC required)
  - **Acquirer strategic outlook** — why now, what it signals
  - **Seller strategic outlook** — why exiting/combining, what it signals for similar assets
  - Transaction rationale for both sides — the **why**, not press-release filler
  - Valuation/multiple context where news provides enough detail; flag gaps openly
  - Concerns or red flags worth watching

  A summary table per deal is fine, but each deal needs **paragraphs of interpretation**.

  ---

  ## Write and send the newsletter (you compose the full markdown)

  Write the complete newsletter yourself in markdown. Suggested structure:

  ```
  # Daily Energy Insights — {date_str}

  ## Executive Summary
  [3–5 sentences of thematic synthesis]

  ## Market Snapshot
  [Price table + several paragraphs of commentary]

  ## News & Policy
  [Themed paragraphs with analysis — not bare bullet lists]

  ## Deal Watch
  [Per-deal commentary + optional summary tables]

  ## Outlook
  [Brief closing synthesis]
  ```

  Then call send_newsletter with:
  - body_markdown: your complete newsletter (markdown)
  - subject: "Daily Energy Insights — {date_str}"
  - subscription_list: "{DAILY_ENERGY_INSIGHTS}"
  - send_email: True

  After send_newsletter succeeds, call update_covered_editions with:
  - memory_type: "{DAILY_ENERGY_INSIGHTS}"
  - entries_json: JSON array of announced deals you covered, each with acquirer, target,
    and announced_date (YYYY-MM-DD). Use [] if Deal Watch had no new announcements.
  - macro_brief: 2–3 sentences of macro/geopolitical context to carry forward (optional).

  Return the send result. Do not re-summarize the newsletter in your response.
  """
