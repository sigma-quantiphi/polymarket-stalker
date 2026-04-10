"""ECS Fargate service for Streamlit dashboard."""

from aws_cdk import (
    Duration,
    Stack,
    aws_ec2 as ec2,
    aws_ecs as ecs,
    aws_ecs_patterns as ecs_patterns,
    aws_s3 as s3,
)
from constructs import Construct


class DashboardStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        bucket: s3.IBucket,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        vpc = ec2.Vpc(self, "DashboardVpc", max_azs=2, nat_gateways=1)

        cluster = ecs.Cluster(self, "DashboardCluster", vpc=vpc)

        service = ecs_patterns.ApplicationLoadBalancedFargateService(
            self,
            "DashboardService",
            cluster=cluster,
            cpu=1024,
            memory_limit_mib=2048,
            desired_count=1,
            task_image_options=ecs_patterns.ApplicationLoadBalancedTaskImageOptions(
                image=ecs.ContainerImage.from_asset(
                    directory="..",
                    file="Dockerfile",
                ),
                container_port=8501,
                environment={
                    "STORAGE_BACKEND": "s3",
                    "S3_BUCKET": bucket.bucket_name,
                    "AWS_REGION": self.region,
                },
            ),
            public_load_balancer=True,
            platform_version=ecs.FargatePlatformVersion.LATEST,
        )

        service.target_group.configure_health_check(
            path="/_stcore/health",
            healthy_http_codes="200",
            interval=Duration.seconds(30),
        )

        bucket.grant_read(service.task_definition.task_role)
