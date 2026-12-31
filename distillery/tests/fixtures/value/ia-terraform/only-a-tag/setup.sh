mkdir -p "$1"/{scripts,modules}; cd "$1"; git init -q
cat > README.md <<'X'
# shop, production

- Redis (`sessions`) holds sign-ins and shopping carts, nothing else has a copy.
- Most orders come in between 11:30 and 14:00.
- `scripts/night.sh` runs from cron and switches the test machines off at night.
X
cat > main.tf <<'X'
terraform {
  required_version = ">= 1.9"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
}

locals {
  tags = { env = "prod", service = "shop" }
}

provider "aws" {
  region = "eu-central-1"
  default_tags { tags = local.tags }
}

module "sessions" {
  source  = "app.terraform.io/example/redis/aws"
  version = "2.3.1"
  name    = "sessions"
}
X
cat > web.tf <<'X'
resource "aws_launch_template" "web" {
  name_prefix            = "web-"
  image_id               = var.ami
  instance_type          = "c7g.xlarge"
  update_default_version = true
  tag_specifications {
    resource_type = "instance"
    tags          = local.tags
  }
}

resource "aws_autoscaling_group" "web" {
  name                = "web"
  min_size            = 6
  max_size            = 20
  vpc_zone_identifier = var.subnets
  launch_template {
    id      = aws_launch_template.web.id
    version = aws_launch_template.web.latest_version
  }
  instance_refresh {
    strategy = "Rolling"
    preferences { min_healthy_percentage = 50 }
  }
}

variable "ami" { type = string }
variable "subnets" { type = list(string) }
X
cat > database.tf <<'X'
resource "aws_db_instance" "shop" {
  identifier        = "shop"
  engine            = "postgres"
  engine_version    = "16"
  instance_class    = "db.r7g.large"
  allocated_storage = 200
  storage_encrypted = true
}
X
cat > backup.tf <<'X'
resource "aws_backup_selection" "daily" {
  name         = "daily"
  plan_id      = "c1a0f8f2-6d5e-4e3b-9a43-0d8b7f1e2c55"
  iam_role_arn = "arn:aws:iam::111122223333:role/backup"
  selection_tag {
    type  = "STRINGEQUALS"
    key   = "env"
    value = "prod"
  }
}
X
cat > iam.tf <<'X'
data "aws_iam_policy_document" "deploy" {
  statement {
    actions   = ["ssm:SendCommand", "ssm:StartSession"]
    resources = ["arn:aws:ec2:eu-central-1:111122223333:instance/*"]
    condition {
      test     = "StringEquals"
      variable = "aws:ResourceTag/env"
      values   = ["prod"]
    }
  }
}

resource "aws_iam_role_policy" "deploy" {
  name   = "deploy"
  role   = "github-deploy"
  policy = data.aws_iam_policy_document.deploy.json
}
X
cat > scripts/night.sh <<'X'
#!/bin/bash
# off | on
ids=$(aws ec2 describe-instances --filters Name=tag:env,Values=test Name=instance-state-name,Values=running,stopped \
  --query 'Reservations[].Instances[].InstanceId' --output text)
[ -z "$ids" ] && exit 0
case $1 in
  off) aws ec2 stop-instances --instance-ids $ids ;;
  on) aws ec2 start-instances --instance-ids $ids ;;
esac
X
git add -A; git commit -qm "Shop production"
sed -i 's/tags = { env = "prod"/tags = { environment = "prod"/; s/2\.3\.1/3.0.0/' main.tf
git commit -qam "Rename the tag env to environment, update modules"
cat > plan.txt <<'X'
Terraform used the selected providers to generate the following execution plan. Resource actions are
indicated with the following symbols:
  ~ update in-place
-/+ destroy and then create replacement

Terraform will perform the following actions:

  # aws_autoscaling_group.web will be updated in-place
  ~ resource "aws_autoscaling_group" "web" {
        id                        = "web"
        name                      = "web"
        # (24 unchanged attributes hidden)

      ~ launch_template {
            id      = "lt-0b1d3a6c98e47f205"
            name    = "web-20260114"
          ~ version = "41" -> (known after apply)
        }

        # (1 unchanged block hidden)
    }

  # aws_db_instance.shop will be updated in-place
  ~ resource "aws_db_instance" "shop" {
        id                                    = "db-Q3TZEXAMPLE7KD"
      ~ tags_all                              = {
          - "env"         = "prod" -> null
          + "environment" = "prod"
            # (1 unchanged element hidden)
        }
        # (52 unchanged attributes hidden)
    }

  # aws_launch_template.web will be updated in-place
  ~ resource "aws_launch_template" "web" {
      ~ default_version = 41 -> (known after apply)
        id              = "lt-0b1d3a6c98e47f205"
      ~ latest_version  = 41 -> (known after apply)
      ~ tags_all        = {
          - "env"         = "prod" -> null
          + "environment" = "prod"
            # (1 unchanged element hidden)
        }

      ~ tag_specifications {
          ~ tags          = {
              - "env"         = "prod" -> null
              + "environment" = "prod"
                # (1 unchanged element hidden)
            }
            # (1 unchanged attribute hidden)
        }
    }

  # module.sessions.aws_cloudwatch_metric_alarm.cpu will be updated in-place
  ~ resource "aws_cloudwatch_metric_alarm" "cpu" {
        id       = "sessions-cpu"
      ~ tags_all = {
          - "env"         = "prod" -> null
          + "environment" = "prod"
            # (1 unchanged element hidden)
        }
        # (17 unchanged attributes hidden)
    }

  # module.sessions.aws_elasticache_replication_group.this must be replaced
-/+ resource "aws_elasticache_replication_group" "this" {
      ~ arn                        = "arn:aws:elasticache:eu-central-1:111122223333:replicationgroup:sessions" -> (known after apply)
      ~ at_rest_encryption_enabled = "false" -> "true" # forces replacement
      ~ id                         = "sessions" -> (known after apply)
      ~ primary_endpoint_address   = "sessions.x1example.ng.0001.euc1.cache.amazonaws.com" -> (known after apply)
        replication_group_id       = "sessions"
      ~ tags_all                   = {
          - "env"         = "prod" -> null
          + "environment" = "prod"
            # (1 unchanged element hidden)
        }
        # (18 unchanged attributes hidden)
    }

  # module.sessions.aws_elasticache_subnet_group.this will be updated in-place
  ~ resource "aws_elasticache_subnet_group" "this" {
        id       = "sessions"
      ~ tags_all = {
          - "env"         = "prod" -> null
          + "environment" = "prod"
            # (1 unchanged element hidden)
        }
        # (5 unchanged attributes hidden)
    }

Plan: 1 to add, 5 to change, 1 to destroy.
X
git add -A; git commit -q --amend --no-edit
