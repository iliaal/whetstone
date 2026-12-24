---
name: ia-terraform
class: language
description: >-
  Terraform and OpenTofu failure modes that validate and a clean plan miss: values changed
  outside Terraform, replacements, apply order, name collisions, silent alarms. Use when
  writing, reviewing, or testing .tf, tfvars, or tftest files, or when planning, applying,
  importing, or moving state.
paths:
  - "**/*.tf"
  - "**/*.tfvars"
  - "**/*.tftest.hcl"
---

# Terraform and OpenTofu

The repository's own file layout, naming, and version pins decide form.

**Apply only a saved plan that was reviewed and explicitly approved** (`terraform plan -out=tfplan`, `terraform show tfplan`, `terraform apply tfplan`), destruction included. Never run apply, destroy, `state rm`, import, or `force-unlock` on your own initiative.

Follow each changed resource through each case below that applies.

- **Who else changes this value?** Autoscaling owns `desired_count`, a deploy pipeline owns the task definition or image, a person sets the secret. Without `ignore_changes` the next apply resets it. `ignore_changes` covers updates only: a create or replacement writes the configured value again, placeholder included.
- **What gets replaced or destroyed?** Immutable arguments, a changed `for_each` key, a `count` list that loses a middle item, a renamed resource without `moved`. `prevent_destroy` stops protecting once the block is deleted; use `removed` with `destroy = false` to let go of a resource.
- **Order, on first apply and during rollout.** A function or service can start before its policy, queue, or secret value exists: add `depends_on` where no reference creates the order. The old version still runs while the new one deploys, so do not remove a permission, queue, or variable it needs in the same apply.
- **Computed names.** Two inputs that become equal after `lower`, `replace`, or cutting share one resource or one identity; reject that in a `validation` block. A name built from a pattern instead of a reference may match nothing; tie it to the real resource or a `precondition`.
- **Alarms.** An alarm fires only if namespace, metric, and the full set of dimensions match what the service publishes. With `treat_missing_data = "notBreaching"` a wrong one looks healthy forever.
- **Pairs that must agree.** Queue visibility timeout and job timeout, load balancer or CDN and backend timeouts, memory at task and container level, a name written in two modules or two accounts, and every environment's tfvars.
- **Access.** Wildcards in actions, resources, or principals; an OIDC trust without an exact subject; public ingress; a bucket reachable around its CDN.
- **Secrets.** `sensitive = true` only hides output; the value is still in state and saved plans. Prefer a write-only argument (`*_wo`, Terraform 1.11+) or a value set outside Terraform.

Check with the repository's own commands, at least `terraform fmt -check` and `terraform validate`. `terraform test` really creates resources unless the run uses `command = plan` or mocks every provider, and an unknown `-filter` file can pass with no test run. S3 state locking uses `use_lockfile`; Terraform deprecates `dynamodb_table`; OpenTofu still supports it.
