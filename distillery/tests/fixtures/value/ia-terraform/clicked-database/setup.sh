mkdir -p "$1/aws"; cd "$1"; git init -q
cat > main.tf <<'X'
terraform {
  required_version = ">= 1.9"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
  backend "s3" {
    bucket       = "example-shop-state"
    key          = "shop/prod.tfstate"
    region       = "eu-central-1"
    use_lockfile = true
  }
}

provider "aws" {
  region = "eu-central-1"
}

# Made in the state "network".
data "aws_vpc" "main" {
  id = "vpc-0c51e8a90b7d2f364"
}
X
cat > aws/db-instance.json <<'X'
{
  "DBInstances": [
    {
      "DBInstanceIdentifier": "orders",
      "DBInstanceClass": "db.r7g.large",
      "Engine": "postgres",
      "DBInstanceStatus": "available",
      "MasterUsername": "postgres",
      "DBName": "orders",
      "Endpoint": { "Address": "orders.c9xk2example.eu-central-1.rds.amazonaws.com", "Port": 5432 },
      "AllocatedStorage": 200,
      "PreferredBackupWindow": "01:10-01:40",
      "BackupRetentionPeriod": 14,
      "VpcSecurityGroups": [{ "VpcSecurityGroupId": "sg-04be17c0d92a6e358", "Status": "active" }],
      "DBParameterGroups": [{ "DBParameterGroupName": "orders-pg16", "ParameterApplyStatus": "pending-reboot" }],
      "AvailabilityZone": "eu-central-1b",
      "DBSubnetGroup": { "DBSubnetGroupName": "default-vpc-0c51e8a90b7d2f364", "VpcId": "vpc-0c51e8a90b7d2f364" },
      "PreferredMaintenanceWindow": "sun:03:00-sun:03:30",
      "PendingModifiedValues": {},
      "MultiAZ": true,
      "EngineVersion": "16.10",
      "AutoMinorVersionUpgrade": true,
      "LicenseModel": "postgresql-license",
      "Iops": 3000,
      "StorageThroughput": 125,
      "OptionGroupMemberships": [{ "OptionGroupName": "default:postgres-16", "Status": "in-sync" }],
      "PubliclyAccessible": true,
      "StorageType": "gp3",
      "StorageEncrypted": true,
      "KmsKeyId": "arn:aws:kms:eu-central-1:111122223333:key/6a1f7c1e-5a0e-4a53-9a43-2f1a5a3fb0d2",
      "CACertificateIdentifier": "rds-ca-rsa2048-g1",
      "CopyTagsToSnapshot": true,
      "MonitoringInterval": 60,
      "MonitoringRoleArn": "arn:aws:iam::111122223333:role/rds-monitoring-role",
      "PerformanceInsightsEnabled": true,
      "PerformanceInsightsKMSKeyId": "arn:aws:kms:eu-central-1:111122223333:key/6a1f7c1e-5a0e-4a53-9a43-2f1a5a3fb0d2",
      "PerformanceInsightsRetentionPeriod": 31,
      "EnabledCloudwatchLogsExports": ["postgresql", "upgrade"],
      "DeletionProtection": false,
      "MaxAllocatedStorage": 1000,
      "IAMDatabaseAuthenticationEnabled": false,
      "TagList": [{ "Key": "owner", "Value": "shop" }]
    }
  ]
}
X
cat > aws/security-group.json <<'X'
{
  "SecurityGroups": [
    {
      "GroupId": "sg-04be17c0d92a6e358",
      "GroupName": "rds-launch-wizard-3",
      "Description": "Created by RDS management console",
      "VpcId": "vpc-0c51e8a90b7d2f364",
      "Tags": []
    }
  ]
}
X
cat > aws/security-group-rules.json <<'X'
{
  "SecurityGroupRules": [
    { "SecurityGroupRuleId": "sgr-0a11d6f2c4b8e7351", "GroupId": "sg-04be17c0d92a6e358", "IsEgress": false, "IpProtocol": "tcp", "FromPort": 5432, "ToPort": 5432, "ReferencedGroupInfo": { "GroupId": "sg-0f2c7ab19e5d43086" }, "Description": "shop app" },
    { "SecurityGroupRuleId": "sgr-07e93b5a1d0c4f682", "GroupId": "sg-04be17c0d92a6e358", "IsEgress": false, "IpProtocol": "tcp", "FromPort": 5432, "ToPort": 5432, "CidrIpv4": "0.0.0.0/0", "Description": "temp, remove after migration" },
    { "SecurityGroupRuleId": "sgr-0d5c82f7e6b3a1940", "GroupId": "sg-04be17c0d92a6e358", "IsEgress": true, "IpProtocol": "-1", "FromPort": -1, "ToPort": -1, "CidrIpv4": "0.0.0.0/0" }
  ]
}
X
cat > aws/parameter-group.json <<'X'
{
  "DBParameterGroups": [
    { "DBParameterGroupName": "orders-pg16", "DBParameterGroupFamily": "postgres16", "Description": "orders tuning" }
  ],
  "Parameters": [
    { "ParameterName": "log_min_duration_statement", "ParameterValue": "500", "Source": "user", "ApplyType": "dynamic", "ApplyMethod": "immediate" },
    { "ParameterName": "max_connections", "ParameterValue": "400", "Source": "user", "ApplyType": "static", "ApplyMethod": "pending-reboot" },
    { "ParameterName": "shared_preload_libraries", "ParameterValue": "pg_stat_statements,auto_explain", "Source": "user", "ApplyType": "static", "ApplyMethod": "pending-reboot" },
    { "ParameterName": "rds.force_ssl", "ParameterValue": "1", "Source": "system", "ApplyType": "dynamic", "ApplyMethod": "pending-reboot" },
    { "ParameterName": "work_mem", "ParameterValue": "16384", "Source": "user", "ApplyType": "dynamic", "ApplyMethod": "immediate" }
  ]
}
X
git add -A; git commit -qm "State of the shop"
