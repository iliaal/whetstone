mkdir -p "$1"/{envs,modules/queue}; cd "$1"; git init -q
cat > versions.tf <<'X'
terraform {
  required_version = ">= 1.9"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
  backend "s3" {
    bucket       = "example-teams-state"
    key          = "teams/prod.tfstate"
    region       = "eu-central-1"
    use_lockfile = true
  }
}

provider "aws" {
  region = "eu-central-1"
}
X
cat > variables.tf <<'X'
variable "teams" {
  type        = list(string)
  description = "One network, bucket, workstation and queue for each team"
}

variable "ami" {
  type = string
}
X
cat > envs/prod.tfvars <<'X'
teams = ["atlas", "birch", "cedar", "dune", "ember"]
ami   = "ami-0f3a51c2b7de01948"
X
cat > main.tf <<'X'
resource "aws_vpc" "teams" {
  cidr_block = "10.40.0.0/16"
}

resource "aws_subnet" "team" {
  count      = length(var.teams)
  vpc_id     = aws_vpc.teams.id
  cidr_block = cidrsubnet(aws_vpc.teams.cidr_block, 8, count.index)
  tags       = { Name = var.teams[count.index] }
}

resource "aws_s3_bucket" "team" {
  count  = length(var.teams)
  bucket = "example-data-${var.teams[count.index]}"
}

resource "aws_s3_bucket_versioning" "team" {
  count  = length(var.teams)
  bucket = aws_s3_bucket.team[count.index].id
  versioning_configuration {
    status = "Enabled"
  }
}

# The teams keep work on the disks of these machines.
resource "aws_instance" "workstation" {
  count         = length(var.teams)
  ami           = var.ami
  instance_type = "m7i.large"
  subnet_id     = aws_subnet.team[count.index].id
  tags          = { Name = "ws-${var.teams[count.index]}" }
}

module "queue" {
  source = "./modules/queue"
  count  = length(var.teams)
  name   = "jobs-${var.teams[count.index]}"
}
X
cat > modules/queue/main.tf <<'X'
variable "name" {
  type = string
}

resource "aws_sqs_queue" "dead" {
  name = "${var.name}-dead"
}

resource "aws_sqs_queue" "this" {
  name = var.name
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dead.arn
    maxReceiveCount     = 5
  })
}

output "url" {
  value = aws_sqs_queue.this.url
}
X
cat > outputs.tf <<'X'
# Read by the state "billing" (terraform_remote_state), which goes through both lists by position.
output "teams" {
  value = var.teams
}

output "team_buckets" {
  value = aws_s3_bucket.team[*].bucket
}

output "queue_urls" {
  value = module.queue[*].url
}
X
cat > plan.txt <<'X'
$ terraform plan -var-file=envs/prod.tfvars        # after taking "atlas" out of the list

  # aws_instance.workstation[0] will be updated in-place
  ~ resource "aws_instance" "workstation" {
      ~ tags = {
          ~ "Name" = "ws-atlas" -> "ws-birch"
        }
  # aws_instance.workstation[1] will be updated in-place
  # aws_instance.workstation[2] will be updated in-place
  # aws_instance.workstation[3] will be updated in-place
  # aws_instance.workstation[4] will be destroyed
  # (because index [4] is out of range for count)

  # aws_s3_bucket.team[0] must be replaced
-/+ resource "aws_s3_bucket" "team" {
      ~ bucket = "example-data-atlas" -> "example-data-birch" # forces replacement
  # aws_s3_bucket.team[1] must be replaced
  # aws_s3_bucket.team[2] must be replaced
  # aws_s3_bucket.team[3] must be replaced
  # aws_s3_bucket.team[4] will be destroyed
  [...]
  # module.queue[0].aws_sqs_queue.this must be replaced
  [...]

Plan: 16 to add, 8 to change, 22 to destroy.
X
git add -A; git commit -qm "Team networks"
