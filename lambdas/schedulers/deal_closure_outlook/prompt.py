"""Prompt template for the Deal Exclusive Outlook single-deal publication."""

from datetime import date

DEAL_CLOSURE_OUTLOOK = "deal-closure-outlook"


def build_prompt(*, run_date: date) -> str:
    """Return the orchestrator prompt for a single closed-deal deep dive."""
    date_str = run_date.isoformat()
    return f"""Produce **one targeted deal-closure publication** — NOT a general newsletter.

    Run date: {date_str}
    Publication type: Deal Exclusive Outlook (single-deal deep dive)
    Audience: energy investment bankers and corporate development professionals
    Subscription list: {DEAL_CLOSURE_OUTLOOK} (all subscribers in DynamoDB)

    ---

    ## What this publication IS

    A **standalone, single-deal analysis** — like a banker would write for one closed transaction.
    One deal. One publication. Full depth.

    This is **NOT**:
    - A daily market newsletter
    - A roundup of multiple deals
    - A macro or sector outlook
    - A list of watch items or rumored transactions
    - A "quiet day" brief

    If you cannot identify **exactly one** closed energy M&A transaction with adequate
    disclosed terms, **do not send anything**. Return only:

    NO_PUBLICATION: No qualifying closed deal with adequate disclosure for {date_str}.

    Do NOT call send_newsletter when returning NO_PUBLICATION.

    ---

    ## Temporal context

    **Today IS {date_str}.** Anchor all dates to {date_str} as the current day — not a future
    date. Search for deals that **closed** in the last 1–3 business days through {date_str}
    (inclusive).

    Use get_covered_editions(memory_type="{DEAL_CLOSURE_OUTLOOK}") to avoid republishing a
    deal you already analyzed in a prior edition.

    ---

    ## Candidate selection — pick ONE deal only

    1. get_covered_editions(memory_type="{DEAL_CLOSURE_OUTLOOK}") — exclude deals already
       published in prior editions.
    2. fetch_news(category=deals, query="energy M&A deal closed completed transaction")
    3. fetch_news(category=deals, query="oil gas acquisition merger closed")
    4. For the best candidate, confirm closure and terms with fetch_sec_filings
    (analysis_type=both or deal, date window covering closure ±14 days, end_date {date_str}).
    5. Pull 10-K / 10-Q fundamentals where needed to derive multiples and pro forma impact.

    **Disclosure bar (strict):** You may only publish if terms are substantiated from primary
    sources — SEC 8-K or 8-K/A, merger proxy / S-4 summary, or a detailed company press release
    with transaction value, consideration mix, and close date.

    If multiple deals qualify, choose the **single most significant** closure not previously
    covered. Analyze that deal only — mention no other transactions.

    If zero deals qualify, return NO_PUBLICATION (see above). Do not email.

    ---

    ## Write the publication (you compose the full markdown)

    Write the complete publication yourself in markdown. **No other sections** — only analysis
    of this one deal. Structure example:

    ```
    # Deal Exclusive Outlook: [Acquirer] / [Target] — Closed [date]

    ## Transaction overview
    [Summary table: parties, close date, value, consideration, advisors, filing references]

    ## Why this deal happened
    [Strategic logic for acquirer AND seller — explain why, not just what]

    ## Valuation & multiples
    [Show math, comps, why this priced where it did]

    ## Financial & modeling perspective
    [Accretion/dilution, leverage, synergies, sensitivities — banker-grade]

    ## Post-close outlook & risks
    [Integration, regulatory, fairness, lessons for similar assets]
    ```

    Requirements:
    - Investment-banking depth throughout — teach the reader something
    - Explain **why** from both buyer and seller perspectives
    - Cite filing-verified facts; flag gaps explicitly
    - **Zero** macro commentary, market overview, or other deal mentions

    ---

    ## Send (only when a qualifying deal exists)

    After writing the full markdown body, call send_newsletter with:
    - body_markdown: your complete publication (markdown)
    - subject: e.g. "Deal Exclusive Outlook: [Acquirer] / [Target]"
    - subscription_list: "{DEAL_CLOSURE_OUTLOOK}"
    - send_email: True

    After send_newsletter succeeds, call update_covered_editions with:
    - memory_type: "{DEAL_CLOSURE_OUTLOOK}"
    - entries_json: JSON array with one object: acquirer, target, close_date (YYYY-MM-DD).

    Return the send result. Do not re-summarize the publication in your response.
    """
