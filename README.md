# Energy Insight Platform

Infrastructure for newsletter subscribers, the subscribe API, and scheduled orchestrator jobs — deployed separately from the AgentCore stack in `EnergyInsight/`.

## What this stack deploys

| Resource | Purpose |
|----------|---------|
| **DynamoDB** `energy-insight-newsletter-subscribers` | Email subscribers with two subscription types (sort keys) |
| **API Gateway** `POST /subscribers` | Adds an email to both subscription lists |
| **EventBridge Scheduler + Lambda** | Daily Energy Insights (9 AM ET) and Deal Closure Outlook (12 PM ET) |

### DynamoDB schema

| Key | Value |
|-----|-------|
| **PK** `email` | Normalized subscriber email |
| **SK** `subscription` | `daily-energy-insights` or `deal-closure-outlook` |
| **GSI** `subscription-index` | Query all emails for a subscription list |

When `POST /subscribers` is called with `{ "email": "user@example.com" }`, the API writes **both** subscription records.

## Deploy

Your global `cdk` CLI may be older than `aws-cdk-lib` in this project. Use the **local CLI** from `package.json` (matches `EnergyInsight/agentcore/cdk`):

```bash
cd EnergyInsightPlatform/cdk
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm install

npm run synth    # or: npm run deploy
```

Synth-only without the CLI (no deploy): `python app.py`

Orchestrator ARN is pre-set in `cdk.json` context; override with `-c orchestratorRuntimeArn=...` if needed.

Deploy the AgentCore stack first so you have the Orchestrator runtime ARN.

## Subscribe API

```bash
curl -X POST "$SUBSCRIBE_API_URL/subscribers" \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com"}'
```

## Orchestrator wiring

The Orchestrator invokes the **Newsletter** runtime via `NEWSLETTER_AGENT_ARN` (wired automatically by AgentCore CDK). Newsletter owns SES send and DynamoDB subscriber lookup — no extra Orchestrator env vars needed after `agentcore deploy`.

## Layout

```
EnergyInsightPlatform/
├── README.md
├── cdk/
│   ├── app.py
│   ├── cdk.json
│   ├── platform_stack.py
│   └── requirements.txt
└── lambdas/
    ├── shared/subscriptions.py
    ├── subscribe/handler.py
    └── schedulers/
        ├── invoke_orchestrator.py
        ├── daily_energy_insights/
        └── deal_closure_outlook/
```
