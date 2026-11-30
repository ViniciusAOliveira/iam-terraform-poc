# Progressive learning path

This lab focuses on IAM migration, Terraform, and Argo CD. Kubernetes fundamentals are assumed familiar; use a brief refresher only when needed. Cloud IAM, CI, and production-cluster work stay gated by `docs/02-decision-log.md`; no exercise should create real infrastructure without explicit approval.

For each module, record the objective, prerequisites, commands or Git changes, evidence, cleanup, and a short explanation of what you learned. Do not advance until the acceptance criteria are met or you explicitly choose to continue.

## Foundation: ownership and migration

### Module 0 — Mental model and boundaries

**Goal:** explain desired state, reconciliation, IaC versus GitOps, and ownership.

**Task:** classify the demo Namespace, Deployment, Service, cloud IAM policy, workload identity binding, and Argo CD installation by owner.

**Accept when:** every resource has one owner or a documented split; Terraform and Argo CD are not both declared as owners of the same resource.

### Module 1 — Inventory the legacy Bash workflow

**Goal:** identify inputs, outputs, dependencies, side effects, security risks, and hidden state.

**Task:** run the local synthetic script, inspect its JSON output, and classify each resource as create, import/adopt, replace, or retire.

**Accept when:** the inventory includes ownership, identity, dependencies, data sensitivity, and an adoption strategy. `destroy` must be understood to delete only local mock state.

### Module 2 — Terraform foundations for migration

**Goal:** translate imperative operations into declarative resources, modules, variables, outputs, and state.

**Task:** design a provider-specific Terraform root and explain how state/import protects existing objects. No live apply.

**Accept when:** the design covers naming, least privilege, state ownership, import/adoption, drift, and destructive-plan review.

## Argo CD application delivery

### Module 3 — Quick manifest check

**Goal:** check the application manifests Argo CD will reconcile.

**Task:** render both overlays with `kubectl kustomize` and compare the environment-specific output.

**Accept when:** both render successfully and the environment-specific differences are understood. Review Kubernetes or Kustomize details only if needed.

### Module 4 — Argo CD onboarding and manual sync

**Gate:** D-004, D-007, and D-009 are decided for the local phase. Ensure Minikube is healthy before installing Argo CD; cloud execution remains gated on provider selection and approval.

**Goal:** install the selected Argo CD version in a disposable cluster, connect a Git source, create an AppProject and Application, and inspect health and diff.

**Task:** follow `gitops/README.md`; manually sync environment-a, then change Git and observe OutOfSync before syncing.

**Accept when:** the app reaches Synced/Healthy, the project constraints are verified, and the learner can describe what Argo CD will and will not reconcile. No public Argo CD endpoint.

### Module 5 — Sync policy, drift, and safe deletion

**Goal:** distinguish manual sync, automated sync, self-heal, pruning, and deletion finalizers.

**Task:** test a field change and a resource removal in the disposable cluster. Add automation only after predicting each result.

**Accept when:** evidence demonstrates the consequences of prune and self-heal and a documented recovery path exists. Never test destructive sync behavior in a shared cluster.

### Module 6 — Multi-environment promotion

**Gate:** D-003 must be decided.

**Goal:** promote reviewed desired state across two isolated environment overlays.

**Task:** make an environment-a change, review the diff, promote the same change to environment-b, and compare rendered output.

**Accept when:** source revision, target namespace, promotion approval, and rollback method are explicit for each environment.

### Module 7 — AppProjects, RBAC, and tenant boundaries

**Goal:** constrain source repositories, destinations, resource kinds, and user permissions.

**Task:** attempt an out-of-scope source, namespace, and resource kind using a disposable AppProject; document why each must be rejected.

**Accept when:** the application uses a non-default project with least-privilege allowlists, and Argo CD roles map to the intended team responsibilities.

## Enterprise platform practices

### Module 8 — Secrets and software supply chain

**Goal:** prevent plaintext secrets and untrusted artifacts from entering GitOps delivery.

**Task:** design a secret flow using an approved external secret manager or encrypted-at-rest Git workflow; add image provenance, vulnerability/policy checks, and immutable digest promotion to the pipeline design.

**Accept when:** no secret value is present in Git, rendered manifests, logs, or Argo CD parameters; break-glass and rotation paths are documented. Do not add a real secret for this exercise.

### Module 9 — Platform operations and multi-cluster design

**Gate:** D-001 must be decided before cloud/multi-cluster deployment. Local design exercises can proceed without a CSP.

**Goal:** design hardened access, SSO/RBAC, repository credentials, TLS/network exposure, HA, monitoring/audit, cluster registration, and backup/recovery.

**Task:** build an architecture and threat-boundary diagram for one control plane and multiple workload clusters; identify trust boundaries and failure domains.

**Accept when:** the design covers control-plane availability, credential rotation, least-privilege cluster access, audit evidence, recovery objectives, upgrade policy, and a tested restore/rollback procedure. Do not label the POC production-ready.

### Module 10 — CI/CD and controlled changes

**Gate:** D-002 must be decided.

**Goal:** implement static validation, manifest/policy checks, Terraform plan review, protected apply, and Git-based application promotion.

**Task:** map each stage to an identity, permission, artifact, approval, and audit record.

**Accept when:** Terraform apply is protected and separate from Argo CD reconciliation; CI does not routinely `kubectl apply` application resources; failed checks block promotion.

### Module 11 — Cloud workload identity and second-cloud adaptation

**Gate:** D-001, D-005, and D-008 must be decided before implementing cloud resources.

**Goal:** connect Kubernetes workloads to least-privilege AWS or Azure identities, then compare the other cloud's semantics.

**Task:** implement the selected cloud's identity foundation in Terraform and the Kubernetes-side service account in GitOps.

**Accept when:** trust conditions are narrowly scoped, credentials are not static secrets, ownership boundaries are documented, and import/state/destruction behavior is reviewed. Begin with a plan; apply only with explicit approval.

### Module 12 — Failure drills and final review

**Goal:** diagnose drift, failed sync, rejected project permissions, bad Terraform plans, expired credentials, and rollback.

**Task:** run selected drills in a disposable environment and record signal, diagnosis, mitigation, and prevention.

**Accept when:** a runbook, architecture, access matrix, recovery evidence, known limitations, and follow-up backlog are reviewed.
