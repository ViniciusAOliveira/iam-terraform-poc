# Decision log and validation gates

Do not silently choose any open item. Replace `OPEN` only after user validation.

| ID | Decision | Status | Options / notes |
|---|---|---|---|
| D-001 | Cloud learning order | OPEN | AWS/EKS first; Azure/AKS first; both together |
| D-002 | CI/CD platform | OPEN | GitLab CI; GitHub Actions; Azure DevOps; vendor-neutral first |
| D-003 | Environment names | OPEN | Example only: dev/prod or dev/staging |
| D-004 | Execution target | DECIDED | Run the lab locally first, then add a CSP after selecting and approving the provider. No cloud resources or credentials until that decision is made. |
| D-005 | Terraform state progression | OPEN | Remote immediately; local then remote; local only |
| D-006 | Kubernetes teaching depth | DECIDED | Existing Kubernetes experience; keep fundamentals brief and review them only as needed. |
| D-007 | Argo CD bootstrap owner | DECIDED | Manual lab installer for the local learning phase. Production bootstrap ownership is not decided by this choice. |
| D-008 | Terraform version/tooling | OPEN | Validate Terraform version and whether OpenTofu is acceptable |
| D-009 | Local Kubernetes runtime | DECIDED | Minikube for the local learning phase. |
| D-010 | Future IAM GitOps workflow | DECIDED | In a later Terraform migration phase, use a form-driven PR, review its Terraform plan, and run changes through an approved pipeline. |

## Recommended way to record a decision

```text
Decision: D-001
Choice: AWS/EKS first
Reason: Reduce simultaneous learning load and build on existing experience.
Validated by: learner
Date: YYYY-MM-DD
```

## Recorded decisions

```text
Decision: D-006
Choice: Assume existing Kubernetes experience and keep Kubernetes fundamentals
brief; provide refreshers only when needed.
Reason: Focus the modules on IAM migration, Terraform, and Argo CD.
Validated by: learner
Date: 2026-11-30
```

```text
Decision: D-004
Choice: Run the lab locally first, then add a CSP.
Reason: Validate the learning path locally before introducing cloud-specific dependencies.
Validated by: learner
Date: 2026-11-26
```

```text
Decision: D-007
Choice: Use a manual lab installer to bootstrap Argo CD locally.
Reason: Keep the initial learning cluster independent of Terraform and cloud setup.
Validated by: learner
Date: 2026-11-26
```

```text
Decision: D-009
Choice: Minikube.
Reason: Use the learner's WSL-based local Kubernetes environment for the first run.
Validated by: learner
Date: 2026-11-26
```

```text
Decision: D-010
Choice: In a second phase, migrate the Bash IAM workflow to Terraform and
provide a GitOps workflow:
  1. A requester fills in a form for an IAM change.
  2. The request creates a pull request containing the proposed change.
  3. The pull request presents a Terraform plan against the current target
     scenario for the responsible reviewers and approvers.
  4. After review, approval, and merge, a Git-triggered pipeline applies the
     approved infrastructure changes.
Reason: Make IAM changes reviewable and pipeline-driven rather than requiring
manual execution of the scripts.
Validated by: learner
Date: 2026-11-30
```

This is a future target, not an implemented workflow. The form, approval rules,
CI/CD platform, Terraform state and provider remain to be designed or selected.
The existing ownership boundary remains: Terraform and its pipeline manage IAM
and infrastructure; Argo CD reconciles Kubernetes applications. The current
offline simulator does not mock Terraform providers. Cloud changes remain
subject to D-004 and the relevant approval gates.
