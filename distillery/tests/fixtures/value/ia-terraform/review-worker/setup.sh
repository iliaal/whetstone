mkdir -p "$1"/{modules/worker,envs/staging,envs/production}; cd "$1"; git init -q
cat > README.md <<'X'
# Converter

Workers take documents from a queue and convert them. A document takes 20 seconds, scans of
books up to 15 minutes (`JOB_TIMEOUT` = 900 in the image).

- The pipeline of the application builds the image, registers a new task definition and calls
  `aws ecs update-service`, about ten times a day.
- Terraform is applied by hand when the infrastructure changes.
- The on-call person puts the real API key into the secret after the first apply.
- Production gets ten times the load of staging.
X
for e in staging production; do cat > envs/$e/main.tf <<X
terraform {
  required_version = ">= 1.9"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
  backend "s3" {
    bucket       = "example-converter-state"
    key          = "$e/worker.tfstate"
    region       = "eu-central-1"
    use_lockfile = true
  }
}

provider "aws" {
  region = "eu-central-1"
}

variable "image" { type = string }
variable "memory" { type = number }
variable "container_memory" { type = number }
variable "max_tasks" {
  type    = number
  default = 2
}
variable "cluster" { type = string }
variable "subnets" { type = list(string) }
variable "alarm_topic" { type = string }

module "worker" {
  source           = "../../modules/worker"
  env              = "$e"
  image            = var.image
  memory           = var.memory
  container_memory = var.container_memory
  max_tasks        = var.max_tasks
  cluster          = var.cluster
  subnets          = var.subnets
  alarm_topic      = var.alarm_topic
}
X
done
cat > envs/staging/terraform.tfvars <<'X'
image            = "111122223333.dkr.ecr.eu-central-1.amazonaws.com/converter:2026-04-28"
memory           = 2048
container_memory = 2048
max_tasks        = 6
cluster          = "staging"
subnets          = ["subnet-0aaa", "subnet-0bbb"]
alarm_topic      = "arn:aws:sns:eu-central-1:111122223333:staging-alarms"
X
cat > envs/production/terraform.tfvars <<'X'
image            = "444455556666.dkr.ecr.eu-central-1.amazonaws.com/converter:2026-05-04"
memory           = 4096
container_memory = 8192
cluster          = "production"
subnets          = ["subnet-0ccc", "subnet-0ddd"]
alarm_topic      = "arn:aws:sns:eu-central-1:444455556666:production-alarms"
X
cat > modules/worker/variables.tf <<'X'
variable "env" { type = string }
variable "image" { type = string }
variable "memory" { type = number }
variable "container_memory" { type = number }
variable "max_tasks" { type = number }
variable "cluster" { type = string }
variable "subnets" { type = list(string) }
variable "alarm_topic" { type = string }
X
cat > modules/worker/queue.tf <<'X'
resource "aws_sqs_queue" "dead" {
  name                      = "converter-${var.env}-dead"
  message_retention_seconds = 1209600
}

resource "aws_sqs_queue" "jobs" {
  name                       = "converter-${var.env}"
  visibility_timeout_seconds = 60
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dead.arn
    maxReceiveCount     = 1
  })
}

resource "aws_cloudwatch_metric_alarm" "dead" {
  alarm_name          = "converter-${var.env}-dead-letters"
  namespace           = "AWS/SQS"
  metric_name         = "ApproximateNumberOfMessagesVisible"
  dimensions          = { Queue = aws_sqs_queue.dead.name }
  statistic           = "Maximum"
  comparison_operator = "GreaterThanThreshold"
  threshold           = 0
  period              = 300
  evaluation_periods  = 1
  treat_missing_data  = "notBreaching"
  alarm_actions       = [var.alarm_topic]
}
X
cat > modules/worker/iam.tf <<'X'
data "aws_iam_policy_document" "assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "exec" {
  name               = "converter-${var.env}-exec"
  assume_role_policy = data.aws_iam_policy_document.assume.json
}

resource "aws_iam_role_policy_attachment" "exec" {
  role       = aws_iam_role.exec.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role_policy" "exec_secret" {
  role = aws_iam_role.exec.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = aws_secretsmanager_secret.api_key.arn }]
  })
}

resource "aws_iam_role" "task" {
  name               = "converter-${var.env}-task"
  assume_role_policy = data.aws_iam_policy_document.assume.json
}

resource "aws_iam_role_policy" "task" {
  role = aws_iam_role.task.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sqs:*", Resource = "*" }]
  })
}
X
cat > modules/worker/service.tf <<'X'
data "aws_region" "current" {}

resource "aws_secretsmanager_secret" "api_key" {
  name = "converter-${var.env}-api-key"
}

resource "aws_secretsmanager_secret_version" "api_key" {
  secret_id     = aws_secretsmanager_secret.api_key.id
  secret_string = "change-me"
}

resource "aws_cloudwatch_log_group" "worker" {
  name              = "/converter/${var.env}"
  retention_in_days = 30
}

resource "aws_ecs_task_definition" "worker" {
  family                   = "converter-${var.env}"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 1024
  memory                   = var.memory
  execution_role_arn       = aws_iam_role.exec.arn
  task_role_arn            = aws_iam_role.task.arn
  container_definitions = jsonencode([{
    name        = "worker"
    image       = var.image
    essential   = true
    memory      = var.container_memory
    environment = [{ name = "QUEUE_URL", value = aws_sqs_queue.jobs.url }]
    secrets     = [{ name = "API_KEY", valueFrom = aws_secretsmanager_secret.api_key.arn }]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.worker.name
        awslogs-region        = data.aws_region.current.region
        awslogs-stream-prefix = "worker"
      }
    }
  }])
}

resource "aws_ecs_service" "worker" {
  name            = "converter"
  cluster         = var.cluster
  task_definition = aws_ecs_task_definition.worker.arn
  desired_count   = 2
  launch_type     = "FARGATE"
  network_configuration {
    subnets = var.subnets
  }
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }
}

resource "aws_appautoscaling_target" "worker" {
  service_namespace  = "ecs"
  scalable_dimension = "ecs:service:DesiredCount"
  resource_id        = "service/${var.cluster}/${aws_ecs_service.worker.name}"
  min_capacity       = 2
  max_capacity       = var.max_tasks
}

resource "aws_appautoscaling_policy" "worker" {
  name               = "queue-length"
  policy_type        = "TargetTrackingScaling"
  service_namespace  = aws_appautoscaling_target.worker.service_namespace
  scalable_dimension = aws_appautoscaling_target.worker.scalable_dimension
  resource_id        = aws_appautoscaling_target.worker.resource_id
  target_tracking_scaling_policy_configuration {
    target_value = 20
    customized_metric_specification {
      metric_name = "ApproximateNumberOfMessagesVisible"
      namespace   = "AWS/SQS"
      statistic   = "Average"
      dimensions {
        name  = "QueueName"
        value = aws_sqs_queue.jobs.name
      }
    }
  }
}
X
git add -A; git commit -qm "Converter workers"
