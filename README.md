# IAM → Terraform + Argo CD Learning POC

A guided, learn-by-doing project for migrating synthetic IAM automation from Bash to Terraform and learning Argo CD application delivery, including enterprise platform concerns.

## Validated scope

- **Purpose:** short learning POC, concepts first and practical work second.
- **Cloud/IAM targets:** AWS IAM and Azure/Microsoft Entra/Azure RBAC.
- **Kubernetes targets:** Amazon EKS and Azure AKS.
- **IAM objects:** users, groups, roles, policies, and service/workload identities.
- **Ownership boundary:** Terraform provisions infrastructure and IAM; Argo CD deploys and reconciles Kubernetes applications.
- **Repository:** one repository with two environments.
- **Delivery:** create a custom CI/CD flow.
- **Starting point:** no prior Argo CD experience.
- **Scenario:** generic and synthetic; no company-specific data.

## No unvalidated choices are hidden

The following remain open and are recorded in `docs/02-decision-log.md`:

1. AWS/EKS first, Azure/AKS first, or both together.
2. GitLab CI, GitHub Actions, Azure DevOps, or vendor-neutral CI.
3. Final environment names.
4. Local-only, real cloud, or local-then-cloud execution.
5. Local or remote Terraform state and when to migrate it.
6. Expected Kubernetes knowledge level.

Until those are decided, the starter is vendor-neutral and uses `environment-a` and `environment-b` placeholders.

## Repository map

```text
.
├── PROJECT_PROMPT.md              # Reusable AI tutor/project prompt
├── docs/
│   ├── 00-validated-scope.md      # Confirmed requirements
│   ├── 01-concepts.md             # Terraform/Argo CD ownership model
│   ├── 02-decision-log.md         # Open decisions; do not assume
│   └── 03-learning-path.md        # Progressive lab modules
├── legacy/bash/                   # Safe synthetic legacy IAM automation
├── terraform/                     # Terraform migration workspace skeleton
├── gitops/                        # Demo app, overlays, and Argo CD templates
├── ci/                            # Vendor-neutral pipeline contract
├── scripts/                       # Local validation helpers
└── Makefile                       # Convenience commands
```

## Start here

1. Read `docs/01-concepts.md`.
2. Answer the gates in `docs/02-decision-log.md`.
3. Run the safe legacy simulation:

   ```bash
   make legacy-demo
   ```

4. Inspect the generated local JSON under `legacy/bash/.mock-state/`.
5. Render and compare the two Kubernetes overlays:

   ```bash
   kubectl kustomize gitops/apps/demo/overlays/environment-a
   kubectl kustomize gitops/apps/demo/overlays/environment-b
   ```

6. Read `gitops/README.md` before connecting a cluster, then follow `docs/03-learning-path.md` in order. The first Argo CD sync requires a disposable cluster and a Git remote for this repository.
7. Read `PROJECT_PROMPT.md` and use it to start Module 0 with an AI tutor.
8. Validate the repository:

   ```bash
   make check
   ```

If Make is not installed, run `bash scripts/check.sh` instead. Use WSL as the lab shell (including for Docker/Kubernetes commands); do not run the lab commands from Windows PowerShell. The check requires Bash and `kubectl` with Kustomize support. With the repository on the Windows drive, enter it from WSL under `/mnt/c/...`.

## Lab boundaries

The repository is a learning scaffold, not a turnkey enterprise platform or production deployment. The Argo CD examples demonstrate a restricted AppProject and hardened sample workload; SSO, HA, multi-cluster registration, policy enforcement, secret integration, observability, and disaster recovery are guided design exercises, not preconfigured services. Do not connect real cloud credentials or a shared/production cluster until the relevant decision gates and safeguards are reviewed.

## Safety

The initial Bash artifact does **not** call AWS, Azure, Kubernetes, or any remote API. It writes only to a local ignored directory. Cloud credentials are not required for this initial version.
