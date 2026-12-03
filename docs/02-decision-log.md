# Decision log and validation gates

Do not silently choose any open item. Replace `OPEN` only after user validation.

| ID | Decision | Status | Options / notes |
|---|---|---|---|
| D-001 | Cloud learning order | OPEN | AWS/EKS first; Azure/AKS first; both together |
| D-002 | CI/CD platform | DECIDED | GitHub Actions for the synthetic IAM PoC |
| D-003 | Environment names | OPEN | Example only: dev/prod or dev/staging |
| D-004 | Execution target | DECIDED | Run the lab locally first, then add a CSP after selecting and approving the provider. No cloud resources or credentials until that decision is made. |
| D-005 | Terraform state progression | PARTIAL | Ephemeral HTTP simulation for the plan-only GitHub Actions PoC; real IAM backend remains open |
| D-006 | Kubernetes teaching depth | DECIDED | Existing Kubernetes experience; keep fundamentals brief and review them only as needed. |
| D-007 | Argo CD bootstrap owner | DECIDED | Manual lab installer for the local learning phase. Production bootstrap ownership is not decided by this choice. |
| D-008 | Terraform version/tooling | PARTIAL | Terraform 1.17.2 for the local exercise; OpenTofu acceptance remains open |
| D-009 | Local Kubernetes runtime | DECIDED | Minikube for the local learning phase. |
| D-010 | Future IAM GitOps workflow | DECIDED | In a later Terraform migration phase, use a form-driven PR, review its Terraform plan, and run changes through an approved pipeline. |
| D-011 | Local IAM Terraform structure | DECIDED | Separate dev and prod root modules and Terraform state; shared module and shared fictional simulator state |
| D-012 | Local assignment ownership | DECIDED | Manage individual assignments in Terraform state; leave unmanaged assignments untouched |
| D-013 | Local simulator integration | DECIDED | Local Terraform provider invokes the Python simulator through a structured subprocess interface |
| D-014 | Local environment guard | DECIDED | Provider enforces each root's allowed target service-principal IDs, including imports |
| D-015 | Current PoC scope | DECIDED | IAM only; Kubernetes and Argo CD are out of scope |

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
Decision: D-002, D-005, D-015 (current synthetic GitHub Actions PoC)
Choice: Stop at plan. Use a fresh fictional simulator and ephemeral HTTP state
per run; do not apply or publish state. Keep the real IAM backend open.
Validated by: learner
Date: 2026-12-03
```

The following earlier synthetic workflow decision is superseded:

```text
Decision: D-002, D-005, D-015 (synthetic GitHub Actions PoC)
Choice: Use GitHub-hosted Actions to plan PRs and apply after approval and
merge. Start the remote simulator from the fictional seed and persist the
simulator and Terraform states in a separate Git branch. Kubernetes and Argo CD
are out of scope. The real IAM state backend and safeguards remain open.
Validated by: learner
Date: 2026-12-01
```

```text
Decision: D-011 through D-014 (local IAM lab)
Choice: Use separate dev and prod Terraform roots and state, a shared simulator
initialized from the fictional seed, and a local provider that calls the Python
simulator. Manage individual assignments; do not delete unmanaged assignments.
Enforce an allowed target service-principal list per root, including imports.
Reason: Exercise persistent Terraform lifecycle and Git-reviewed changes locally
while preventing accidental cross-environment assignment ownership.
Validated by: learner
Date: 2026-12-01
```

```text
Decision: D-008 (local exercise)
Choice: Terraform, using the latest available stable version when starting
the exercise (1.17.2).
Reason: Start the refactor locally before introducing cloud resources.
Validated by: learner
Date: 2026-12-01
```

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
  4. After merge, a Git-triggered pipeline applies the
     approved infrastructure changes.
Reason: Make IAM changes reviewable and pipeline-driven rather than requiring
manual execution of the scripts.
Validated by: learner
Date: 2026-11-30
```

The synthetic GitHub Actions workflow currently stops at plan. A request
form, enterprise approval rules, a future apply process and long-term
Terraform state remain to be designed. Kubernetes and Argo CD are outside
the current IAM-only PoC. Mock plans and the local simulator do not prove
real Azure provider behavior; cloud changes remain subject to approval gates.
