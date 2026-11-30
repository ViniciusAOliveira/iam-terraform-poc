# Validated scope

| Area | Confirmed choice |
|---|---|
| Project type | Guided learning POC |
| Learning mode | Concepts, then practical work |
| Cloud ecosystems | AWS and Azure |
| Kubernetes | EKS and AKS |
| IAM resources | Users, groups, roles, policies, service/workload identities |
| IaC engine | Terraform |
| GitOps engine | Argo CD |
| Responsibility boundary | Terraform: infrastructure/IAM; Argo CD: Kubernetes applications |
| Repository model | One repository |
| Environments | Two, names not yet confirmed |
| CI/CD | Build a custom flow; platform not yet confirmed |
| Argo CD experience | Beginner |
| Kubernetes teaching depth | Existing experience; brief refreshers only as needed |
| Scenario | Generic/synthetic |

## Explicitly out of scope for the initial scaffold

- Production readiness claims.
- Live AWS or Azure changes.
- Real identities or company data.
- A selected CI/CD vendor.
- A selected Terraform backend.
- Secrets committed to Git.
