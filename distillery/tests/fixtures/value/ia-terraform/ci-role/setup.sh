mkdir -p "$1/.github/workflows"; cd "$1"; git init -q
cat > .github/workflows/deploy.yml <<'X'
name: deploy
on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    env:
      AWS_REGION: eu-central-1
      REPO: 444455556666.dkr.ecr.eu-central-1.amazonaws.com/shop
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-region: eu-central-1
          aws-access-key-id: ${{ secrets.TOMS_KEY }}
          aws-secret-access-key: ${{ secrets.TOMS_SECRET }}
      - uses: aws-actions/amazon-ecr-login@v2
      - run: |
          docker build -t "$REPO:$GITHUB_SHA" --cache-from "$REPO:latest" .
          docker push "$REPO:$GITHUB_SHA"
      - name: New task definition
        run: |
          aws ecs describe-task-definition --task-definition shop --query taskDefinition > old.json
          jq --arg image "$REPO:$GITHUB_SHA" '.containerDefinitions[0].image = $image
            | del(.taskDefinitionArn, .revision, .status, .requiresAttributes, .compatibilities, .registeredAt, .registeredBy)' old.json > new.json
          aws ecs register-task-definition --cli-input-json file://new.json
          aws ecs update-service --cluster production --service shop --task-definition shop
          aws ecs wait services-stable --cluster production --services shop
      - uses: hashicorp/setup-terraform@v3
      - name: Empty the CDN
        run: |
          cd cdn && terraform init -input=false
          aws cloudfront create-invalidation --distribution-id "$(terraform output -raw distribution_id)" --paths '/*'
X
mkdir cdn
cat > cdn/main.tf <<'X'
# A state of its own, applied by the web team.
terraform {
  required_version = ">= 1.10"
  backend "s3" {
    bucket       = "example-org-state"
    key          = "cdn/terraform.tfstate"
    region       = "eu-central-1"
    use_lockfile = true
  }
}

resource "aws_cloudfront_distribution" "shop" {
  enabled = true
  origin {
    origin_id   = "shop"
    domain_name = "origin.shop.example.org"
  }
  default_cache_behavior {
    target_origin_id       = "shop"
    viewer_protocol_policy = "redirect-to-https"
    allowed_methods        = ["GET", "HEAD"]
    cached_methods         = ["GET", "HEAD"]
  }
  restrictions {
    geo_restriction { restriction_type = "none" }
  }
  viewer_certificate { cloudfront_default_certificate = true }
}

output "distribution_id" { value = aws_cloudfront_distribution.shop.id }
X
cat > base.tf <<'X'
terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
}

data "aws_caller_identity" "me" {}

# Also used by the repository example-org/website.
resource "aws_iam_openid_connect_provider" "github" {
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
}

resource "aws_ecr_repository" "shop" {
  name = "shop"
}

resource "aws_kms_key" "state" {
  description = "Terraform state"
}

resource "aws_s3_bucket" "state" {
  bucket = "example-org-state"
}

resource "aws_s3_bucket_server_side_encryption_configuration" "state" {
  bucket = aws_s3_bucket.state.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.state.arn
    }
  }
}

locals {
  task_trust = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "ecs-tasks.amazonaws.com" } }]
  })
}

resource "aws_iam_role" "shop_task" {
  name               = "shop-task"
  assume_role_policy = local.task_trust
}

resource "aws_iam_role" "shop_execution" {
  name               = "shop-execution"
  assume_role_policy = local.task_trust
}

resource "aws_ecs_cluster" "production" {
  name = "production"
}
X
git add -A; git commit -qm "Deploy"
