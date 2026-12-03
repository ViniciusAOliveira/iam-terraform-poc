# IAM Terraform Learning POC

A guided, learn-by-doing project for migrating synthetic IAM automation from
Bash to Terraform and a GitHub Actions workflow.

**Current PoC scope:** IAM only. Kubernetes and Argo CD material remains as
earlier learning material and is not part of the current IAM workflow.
The [GitHub Actions IAM guide](ci/README.md) describes the fictional,
approval-gated synthetic workflow and ephemeral simulated backend.

## Validated scope

- **Purpose:** short learning POC, concepts first and practical work second.
- **Future cloud/IAM targets:** AWS IAM and Azure/Microsoft Entra/Azure RBAC.
- **IAM objects:** users, groups, roles, policies, and service/workload identities.
- **Ownership boundary:** Terraform and GitHub Actions manage fictional IAM;
  Kubernetes and Argo CD are out of scope.
- **Repository:** one repository; the current pipeline plans dev only.
- **Delivery:** GitHub Actions validates, lints and plans; an optional,
  manually approved apply targets only the fictional simulator.
- **Scenario:** generic and synthetic; no company-specific data.

## No unvalidated choices are hidden

The following remain open and are recorded in `docs/02-decision-log.md`:

1. AWS IAM first, Azure/Entra first, or both together.
2. Final environment names.
3. A production Terraform state backend.

The execution sequence is decided: run the synthetic lab first, then add a
cloud service provider after selecting and approving one. The local IAM roots
are named `dev` and `prod`; the final cloud environment names remain open.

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
├── ci/                            # Synthetic IAM workflow, tests, and guide
├── scripts/                       # Local validation helpers
└── Makefile                       # Convenience commands
```

## Start here

1. Read the [GitHub Actions IAM guide](ci/README.md) for the current PoC.
2. Try the [local Terraform IAM exercise](terraform/LOCAL-IAM.md).
3. Optionally run the safe legacy simulation:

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

The steps below are retained from the earlier Kubernetes learning scaffold and
are **not required** for the current IAM-only PoC.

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
Local simulator state and command logs are ignored by Git. The GitHub Actions
exercise uses a fresh ephemeral simulated state and publishes a synthetic-only
plan bundle for review. See the [admin lab guide](legacy/admin/README.md) for
setup, safety and limitations.
