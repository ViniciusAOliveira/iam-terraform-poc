# Decision log and validation gates

Do not silently choose any open item. Replace `OPEN` only after user validation.

| ID | Decision | Status | Options / notes |
|---|---|---|---|
| D-001 | Cloud learning order | OPEN | AWS/EKS first; Azure/AKS first; both together |
| D-002 | CI/CD platform | OPEN | GitLab CI; GitHub Actions; Azure DevOps; vendor-neutral first |
| D-003 | Environment names | OPEN | Example only: dev/prod or dev/staging |
| D-004 | Execution target | OPEN | Local simulation; real cloud; local then optional cloud |
| D-005 | Terraform state progression | OPEN | Remote immediately; local then remote; local only |
| D-006 | Kubernetes baseline | OPEN | None; basic; comfortable; advanced |
| D-007 | Argo CD bootstrap owner | OPEN | Terraform; local/manual lab installer; other |
| D-008 | Terraform version/tooling | OPEN | Validate Terraform version and whether OpenTofu is acceptable |

## Recommended way to record a decision

```text
Decision: D-001
Choice: AWS/EKS first
Reason: Reduce simultaneous learning load and build on existing experience.
Validated by: learner
Date: YYYY-MM-DD
```
