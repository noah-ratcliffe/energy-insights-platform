from __future__ import annotations

import os
from pathlib import Path

import aws_cdk as cdk
from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Stack,
    TimeZone,
    aws_apigateway as apigw,
    aws_dynamodb as dynamodb,
    aws_iam as iam,
    aws_lambda as lambda_,
    aws_logs as logs,
    aws_scheduler as scheduler,
    aws_scheduler_targets as scheduler_targets,
)
from constructs import Construct

TABLE_NAME = "energy-insight-newsletter-subscribers"
GSI_NAME = "subscription-index"
SUBSCRIPTION_DAILY = "daily-energy-insights"
SUBSCRIPTION_DEAL = "deal-closure-outlook"

INVOKE_RUNTIME_ACTIONS = [
    "bedrock-agentcore:InvokeAgentRuntime",
    "bedrock-agentcore:InvokeAgentRuntimeForUser",
]

JOBS = [
    {
        "id": "DailyEnergyInsights",
        "description": "Daily Energy Insights newsletter — 9 AM ET",
        "handler": "schedulers.daily_energy_insights.handler.handler",
        "session_id": "scheduler-daily-energy-insights-edition",
        "cron_hour": "9",
        "cron_minute": "0",
    },
    {
        "id": "DealClosureOutlook",
        "description": "Deal Exclusive Outlook newsletter — 12 PM ET",
        "handler": "schedulers.deal_closure_outlook.handler.handler",
        "session_id": "scheduler-deal-closure-outlook-edition",
        "cron_hour": "12",
        "cron_minute": "0",
    },
]


class PlatformStack(Stack):
    """Newsletter subscribers, subscribe API, and scheduled orchestrator jobs."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        lambdas_root = Path(__file__).resolve().parent.parent / "lambdas"

        orchestrator_arn = self.node.try_get_context("orchestratorRuntimeArn")
        if not orchestrator_arn:
            orchestrator_arn = cdk.CfnParameter(
                self,
                "OrchestratorRuntimeArn",
                type="String",
                description="Orchestrator AgentCore runtime ARN (from agentcore deploy)",
            ).value_as_string

        schedule_time_zone = self.node.try_get_context("scheduleTimeZone") or "America/New_York"

        subscribers_table = dynamodb.Table(
            self,
            "NewsletterSubscribersTable",
            table_name=TABLE_NAME,
            partition_key=dynamodb.Attribute(name="email", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="subscription", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.RETAIN,
        )
        subscribers_table.add_global_secondary_index(
            index_name=GSI_NAME,
            partition_key=dynamodb.Attribute(name="subscription", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="email", type=dynamodb.AttributeType.STRING),
            projection_type=dynamodb.ProjectionType.KEYS_ONLY,
        )

        subscribe_fn = lambda_.Function(
            self,
            "SubscribeFunction",
            description="Subscribe an email to all Energy Insight newsletter lists",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="subscribe.handler.handler",
            code=lambda_.Code.from_asset(str(lambdas_root)),
            timeout=Duration.seconds(30),
            memory_size=256,
            environment={
                "NEWSLETTER_SUBSCRIBERS_TABLE": subscribers_table.table_name,
                "NEWSLETTER_SUBSCRIPTIONS": f"{SUBSCRIPTION_DAILY},{SUBSCRIPTION_DEAL}",
            },
            log_group=logs.LogGroup(
                self,
                "SubscribeLogGroup",
                retention=logs.RetentionDays.TWO_WEEKS,
            ),
        )
        subscribers_table.grant_write_data(subscribe_fn)

        api = apigw.RestApi(
            self,
            "NewsletterSubscribeApi",
            rest_api_name="EnergyInsightNewsletterSubscribe",
            description="Subscribe emails to Energy Insight newsletters",
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=["POST", "OPTIONS"],
                allow_headers=["Content-Type"],
            ),
        )
        subscribers_resource = api.root.add_resource("subscribers")
        subscribers_resource.add_method(
            "POST",
            apigw.LambdaIntegration(subscribe_fn),
        )

        scheduler_lambdas: dict[str, lambda_.Function] = {}
        for job in JOBS:
            fn = lambda_.Function(
                self,
                f"{job['id']}Function",
                description=job["description"],
                runtime=lambda_.Runtime.PYTHON_3_12,
                handler=job["handler"],
                code=lambda_.Code.from_asset(str(lambdas_root)),
                timeout=Duration.minutes(15),
                memory_size=512,
                environment={
                    "ORCHESTRATOR_RUNTIME_ARN": orchestrator_arn,
                    "SCHEDULER_SESSION_ID": job["session_id"],
                },
                log_group=logs.LogGroup(
                    self,
                    f"{job['id']}LogGroup",
                    retention=logs.RetentionDays.TWO_WEEKS,
                ),
            )

            fn.add_to_role_policy(
                iam.PolicyStatement(
                    sid=f"InvokeOrchestrator{job['id']}",
                    actions=INVOKE_RUNTIME_ACTIONS,
                    resources=[
                        orchestrator_arn,
                        f"{orchestrator_arn}/runtime-endpoint/*",
                    ],
                )
            )

            lambda_.EventInvokeConfig(
                self,
                f"{job['id']}EventInvokeConfig",
                function=fn,
                retry_attempts=0,
            )

            scheduler_lambdas[job["id"]] = fn

            scheduler.Schedule(
                self,
                f"{job['id']}Schedule",
                description=job["description"],
                schedule=scheduler.ScheduleExpression.cron(
                    minute=job["cron_minute"],
                    hour=job["cron_hour"],
                    time_zone=TimeZone.of(schedule_time_zone),
                ),
                target=scheduler_targets.LambdaInvoke(fn, retry_attempts=0),
            )

            CfnOutput(
                self,
                f"{job['id']}LambdaArn",
                description=f"Lambda ARN for {job['description']}",
                value=fn.function_arn,
            )

        CfnOutput(
            self,
            "NewsletterSubscribersTableName",
            description="DynamoDB table for newsletter subscribers",
            value=subscribers_table.table_name,
        )
        CfnOutput(
            self,
            "NewsletterSubscribersTableArn",
            description="DynamoDB table ARN for newsletter subscribers",
            value=subscribers_table.table_arn,
        )
        CfnOutput(
            self,
            "SubscribeApiUrl",
            description="POST {email} to /subscribers to subscribe to all lists",
            value=f"{api.url}subscribers",
        )
        CfnOutput(
            self,
            "SubscriptionDailyEnergyInsights",
            description="subscription_list value for Daily Energy Insights",
            value=SUBSCRIPTION_DAILY,
        )
        CfnOutput(
            self,
            "SubscriptionDealClosureOutlook",
            description="subscription_list value for Deal Closure Outlook",
            value=SUBSCRIPTION_DEAL,
        )
