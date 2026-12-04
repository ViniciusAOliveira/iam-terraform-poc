# Decision log

Only the current IAM migration scope is recorded here. Open choices remain
open; this PoC does not imply approval for cloud access or live changes.

| ID | Decision | Status | Current choice |
|---|---|---|---|
| D-001 | Cloud provider order | OPEN | AWS first, Azure/Entra first, or both; decide before cloud implementation |
| D-002 | CI platform | DECIDED | GitHub Actions |
| D-003 | Final environment names | OPEN | Current workflow plans the dev scenario only |
| D-004 | Execution target | DECIDED | Start with local synthetic data; no cloud credentials or resources |
| D-005 | State progression | PARTIAL | CI uses ephemeral HTTP state and applies only the reviewed plan to the simulator; production backend remains open |
| D-008 | Terraform/tooling | PARTIAL | Terraform 1.17.2; OpenTofu support remains undecided |
| D-011 | Local Terraform scope | DECIDED | The current local migration targets the dev root; other environment roots are outside this review |
| D-012 | Assignment ownership | DECIDED | Manage explicitly configured assignments; preserve unmanaged seeded assignments |
| D-013 | Simulator integration | DECIDED | The local provider calls the Python simulator through a structured subprocess interface |
| D-014 | Environment guard | DECIDED | The provider enforces the dev target allowlist, including imports |
| D-015 | Current PoC scope | DECIDED | IAM only; Kubernetes and Argo CD are out of scope |

The synthetic GitHub Actions workflow formats, validates, lints, runs mock and
unit checks, and creates a dev plan. Every successful plan queues an apply job
that waits for approval through the `synthetic-iam-apply` GitHub Environment.
After approval, it applies the exact saved plan only to the temporary
simulator. Configure required reviewers for that environment. Mock provider
tests and the local simulator do not establish real cloud-provider behavior.
