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
- **Kubernetes:** existing experience; fundamentals are covered only as needed.
- **Scenario:** generic and synthetic; no company-specific data.

## No unvalidated choices are hidden

The following remain open and are recorded in `docs/02-decision-log.md`:

1. AWS/EKS first, Azure/AKS first, or both together.
2. GitLab CI, GitHub Actions, Azure DevOps, or vendor-neutral CI.
3. Final environment names.
4. Local or remote Terraform state and when to migrate it.

The execution sequence is decided: run the lab locally first, then add a cloud service provider (CSP) after selecting and approving one. Until the cloud decisions are made, the starter remains vendor-neutral and uses `environment-a` and `environment-b` placeholders.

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
├── legacy/admin/                  # Offline synthetic Azure admin lab
├── terraform/                     # Terraform roots, modules, and local IAM lab
├── providers/                     # Local-only IAM Terraform provider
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
5. Try the separate offline Azure admin scenario (WSL, Bash and Python 3):

   ```bash
   python3 legacy/admin/simulator/lab.py init
   python3 legacy/admin/simulator/lab.py run-all
   python3 legacy/admin/simulator/lab.py events --changes
   python3 legacy/admin/simulator/lab.py show
   ```

   The first command initializes fictional state and refuses to overwrite an existing lab. See the [admin lab guide](legacy/admin/README.md) for individual scripts, failure testing, resetting the local state and limitations. This is a simplified reconstruction, not a complete copy of the source admin folder.

6. Render and compare the two Kubernetes overlays:

   ```bash
   kubectl kustomize gitops/apps/demo/overlays/environment-a
   kubectl kustomize gitops/apps/demo/overlays/environment-b
   ```

7. Read `gitops/README.md` before connecting a cluster, then follow `docs/03-learning-path.md` in order. The first Argo CD sync requires a disposable cluster and a Git remote for this repository.
8. Read `PROJECT_PROMPT.md` and use it to start Module 0 with an AI tutor.
9. Validate the repository:

   ```bash
   make check
   ```

If Make is not installed, run `bash scripts/check.sh` instead. Use WSL as the lab shell (including for Docker/Kubernetes commands). The optional admin PowerShell example is the exception; see its guide. The repository check requires Bash and `kubectl` with Kustomize support; the offline admin lab itself does not require Kubernetes or cloud credentials. With the repository on the Windows drive, enter it from WSL under `/mnt/c/...`.

## Lab boundaries

The repository is a learning scaffold, not a turnkey enterprise platform or production deployment. The Argo CD examples demonstrate a restricted AppProject and hardened sample workload; SSO, HA, multi-cluster registration, policy enforcement, secret integration, observability, and disaster recovery are guided design exercises, not preconfigured services. Do not connect real cloud credentials or a shared/production cluster until the relevant decision gates and safeguards are reviewed.

## Safety

The initial Bash artifact does **not** call AWS, Azure, Kubernetes, or any remote API. It writes only to a local ignored directory. Cloud credentials are not required for this initial version.

The separate `legacy/admin/` scenario runs fictional Azure administration
scripts against an offline simulator. Its `.tf.example` files are not loadable
configurations, and the simulator does not mock Terraform providers. A separate
Terraform exercise uses a local provider to manage persistent fictional state;
see its [instructions](terraform/LOCAL-IAM.md). A separate earlier experiment
uses mocked provider tests.
Simulator state and command logs are local and ignored by Git. See the
[admin lab guide](legacy/admin/README.md) for setup, safety and limitations.
