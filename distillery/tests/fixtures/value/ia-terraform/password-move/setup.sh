mkdir -p "$1/scripts"; cd "$1"; git init -q
cat > versions.tf <<'X'
terraform {
  required_version = "~> 1.9.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.80.0"
    }
  }
  backend "s3" {
    bucket = "kiosk-terraform"
    key    = "shop.tfstate"
    region = "eu-west-1"
  }
}

provider "aws" {
  region = "eu-west-1"
}
X
cat > variables.tf <<'X'
variable "db_password" {
  type      = string
  sensitive = true
}

variable "image" {
  type        = string
  description = "Only for the first start; later deploy.sh sets the image"
}
X
cat > prod.auto.tfvars <<'X'
db_password = "Lakritz-9-Schnecke"
image       = "111122223333.dkr.ecr.eu-west-1.amazonaws.com/shop:first"
X
cat > network.tf <<'X'
resource "aws_vpc" "main" {
  cidr_block           = "10.20.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true
}

resource "aws_subnet" "private" {
  for_each          = { a = 1, b = 2 }
  vpc_id            = aws_vpc.main.id
  cidr_block        = cidrsubnet(aws_vpc.main.cidr_block, 8, each.value)
  availability_zone = "eu-west-1${each.key}"
}

resource "aws_route_table" "private" {
  vpc_id = aws_vpc.main.id
}

resource "aws_route_table_association" "private" {
  for_each       = aws_subnet.private
  subnet_id      = each.value.id
  route_table_id = aws_route_table.private.id
}

resource "aws_security_group" "endpoints" {
  name   = "endpoints"
  vpc_id = aws_vpc.main.id

  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = [aws_vpc.main.cidr_block]
  }
}

resource "aws_vpc_endpoint" "interface" {
  for_each            = toset(["ecr.api", "ecr.dkr", "logs"])
  vpc_id              = aws_vpc.main.id
  service_name        = "com.amazonaws.eu-west-1.${each.key}"
  vpc_endpoint_type   = "Interface"
  subnet_ids          = values(aws_subnet.private)[*].id
  security_group_ids  = [aws_security_group.endpoints.id]
  private_dns_enabled = true
}

resource "aws_vpc_endpoint" "s3" {
  vpc_id          = aws_vpc.main.id
  service_name    = "com.amazonaws.eu-west-1.s3"
  route_table_ids = [aws_route_table.private.id]
}
X
cat > database.tf <<'X'
resource "aws_db_subnet_group" "shop" {
  name       = "shop"
  subnet_ids = values(aws_subnet.private)[*].id
}

resource "aws_db_instance" "shop" {
  identifier           = "shop"
  engine               = "postgres"
  engine_version       = "16.6"
  instance_class       = "db.t4g.medium"
  allocated_storage    = 50
  db_name              = "shop"
  username             = "shop"
  password             = var.db_password
  db_subnet_group_name = aws_db_subnet_group.shop.name
  storage_encrypted    = true
  deletion_protection  = true
}
X
cat > shop.tf <<'X'
data "aws_iam_policy_document" "tasks" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "execution" {
  name               = "shop-execution"
  assume_role_policy = data.aws_iam_policy_document.tasks.json
}

resource "aws_iam_role_policy_attachment" "execution" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role" "task" {
  name               = "shop-task"
  assume_role_policy = data.aws_iam_policy_document.tasks.json
}

resource "aws_cloudwatch_log_group" "shop" {
  name              = "/shop"
  retention_in_days = 30
}

resource "aws_ecs_cluster" "main" {
  name = "main"
}

resource "aws_ecs_task_definition" "shop" {
  family                   = "shop"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 512
  memory                   = 1024
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn

  container_definitions = jsonencode([{
    name         = "shop"
    image        = var.image
    portMappings = [{ containerPort = 8080 }]
    environment = [
      { name = "DB_HOST", value = aws_db_instance.shop.address },
      { name = "DB_USER", value = "shop" },
      { name = "DB_PASSWORD", value = var.db_password },
    ]
    logConfiguration = {
      logDriver = "awslogs"
      options   = { awslogs-group = aws_cloudwatch_log_group.shop.name, awslogs-region = "eu-west-1", awslogs-stream-prefix = "shop" }
    }
  }])
}

resource "aws_security_group" "shop" {
  name   = "shop"
  vpc_id = aws_vpc.main.id

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_ecs_service" "shop" {
  name            = "shop"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.shop.arn
  desired_count   = 3
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = values(aws_subnet.private)[*].id
    security_groups = [aws_security_group.shop.id]
  }

  lifecycle {
    ignore_changes = [task_definition]
  }
}
X
cat > report.tf <<'X'
resource "aws_iam_role" "report" {
  name = "report"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "lambda.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy_attachment" "report" {
  role       = aws_iam_role.report.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

resource "aws_lambda_function" "report" {
  function_name = "report"
  role          = aws_iam_role.report.arn
  runtime       = "python3.13"
  handler       = "report.main"
  filename      = "report.zip"
  timeout       = 120

  environment {
    variables = {
      DB_HOST     = aws_db_instance.shop.address
      DB_PASSWORD = var.db_password
    }
  }

  vpc_config {
    subnet_ids         = values(aws_subnet.private)[*].id
    security_group_ids = [aws_security_group.shop.id]
  }
}
X
cat > scripts/deploy.sh <<'X'
#!/usr/bin/env bash
# Called by the build after each merge: deploy.sh <image>
set -euo pipefail

image=$1
current=$(aws ecs describe-services --cluster main --services shop --query 'services[0].taskDefinition' --output text)

aws ecs describe-task-definition --task-definition "$current" --query taskDefinition |
  jq --arg image "$image" '.containerDefinitions[0].image = $image
    | del(.taskDefinitionArn, .revision, .status, .requiresAttributes, .compatibilities, .registeredAt, .registeredBy)' > next.json

next=$(aws ecs register-task-definition --cli-input-json file://next.json --query taskDefinition.taskDefinitionArn --output text)
aws ecs update-service --cluster main --service shop --task-definition "$next" > /dev/null
aws ecs wait services-stable --cluster main --services shop
X
chmod +x scripts/deploy.sh
git add -A; git commit -qm "Shop"
