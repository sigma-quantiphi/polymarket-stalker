"""ECS Fargate scheduled task for data fetching."""

from aws_cdk import (
    Duration,
    Stack,
    aws_ec2 as ec2,
    aws_ecs as ecs,
    aws_ecs_patterns as ecs_patterns,
    aws_s3 as s3,
)
from constructs import Construct


class LoaderStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        bucket: s3.IBucket,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        vpc = ec2.Vpc(self, "LoaderVpc", max_azs=2, nat_gateways=1)

        cluster = ecs.Cluster(self, "LoaderCluster", vpc=vpc)

        scheduled_task = ecs_patterns.ScheduledFargateTask(
            self,
            "LoaderTask",
            cluster=cluster,
            scheduled_fargate_task_image_options=ecs_patterns.ScheduledFargateTaskImageOptions(
                image=ecs.ContainerImage.from_asset(
                    directory="..",
                    file="Dockerfile.loader",
                ),
                memory_limit_mib=2048,
                cpu=1024,
                environment={
                    "STORAGE_BACKEND": "s3",
                    "S3_BUCKET": bucket.bucket_name,
                    "AWS_REGION": self.region,
                },
            ),
            schedule=ecs.Schedule.rate(Duration.hours(6)),
            platform_version=ecs.FargatePlatformVersion.LATEST,
        )

        bucket.grant_read_write(scheduled_task.task_definition.task_role)
