# Validated scope

| Area | Confirmed choice |
|---|---|
| Project type | Guided learning POC |
| Learning mode | Concepts, then practical work |
| Cloud ecosystems | AWS and Azure |
| Kubernetes | Out of scope for the current IAM PoC |
| IAM resources | Users, groups, roles, policies, service/workload identities |
| IaC engine | Terraform |
| IAM delivery | GitHub Actions: format, validate, lint and plan; approval-gated apply to the simulator |
| State for the synthetic PoC | Ephemeral HTTP state simulation; discarded after each workflow run |
| Repository model | One repository |
| Environments | Current pipeline plans dev only; final names not yet confirmed |
| CI/CD | GitHub Actions |
| Scenario | Generic/synthetic |

## Explicitly out of scope for the initial scaffold

- Production readiness claims.
- Live AWS or Azure changes.
- Real identities or company data.
- A selected production Terraform backend.
- Secrets committed to Git.
