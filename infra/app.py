#!/usr/bin/env python3
"""AWS CDK entry point for Polymarket Stalker infrastructure."""

import aws_cdk as cdk

from stacks.storage_stack import StorageStack
from stacks.loader_stack import LoaderStack
from stacks.dashboard_stack import DashboardStack

app = cdk.App()

env = cdk.Environment(
    account=app.node.try_get_context("account"),
    region=app.node.try_get_context("region") or "us-east-1",
)

storage = StorageStack(app, "PolymarketStalkerStorage", env=env)

LoaderStack(
    app,
    "PolymarketStalkerLoader",
    bucket=storage.bucket,
    env=env,
)

DashboardStack(
    app,
    "PolymarketStalkerDashboard",
    bucket=storage.bucket,
    env=env,
)

app.synth()
