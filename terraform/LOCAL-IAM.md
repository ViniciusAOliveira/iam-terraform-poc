# Local dev IAM migration

The dev root manages fictional portal assignments, users, and group
memberships using Terraform modules, a local provider, and the Python
simulator. It uses `for_each` for users and group memberships. The simulator
starts from a fictional seed; existing assignments and memberships are not
adopted or removed automatically.

Only the dev root is part of this migration. `environments/azuread-dev` is a
draft checked with mock providers only.

## Setup

Use WSL, Bash, Python 3, Go 1.25 or newer, and Terraform 1.17.2. Run these
commands from the repository root. Building downloads Go dependencies; later
provider operations run only local Python code and do not call Azure.

```bash
mkdir -p .local-provider
go -C providers/local-iam build -o "$PWD/.local-provider/terraform-provider-localiam" .
printf 'provider_installation {\n  dev_overrides { "local/localiam" = "%s/.local-provider" }\n  direct {}\n}\n' "$PWD" > .local-provider/terraform.rc
export TF_CLI_CONFIG_FILE="$PWD/.local-provider/terraform.rc"
```

The provider is a local development build, not a published Terraform provider.
The development override does not use a provider lock file. With this override,
use `terraform get` for local modules; do not run `terraform init` for these
roots, since it tries to find the unpublished provider in a registry.

Initialize the simulator once:

```bash
python3 legacy/admin/simulator/simulator.py init
```

`init` refuses to overwrite an existing simulator state. If it is already
initialized, inspect it with `python3 legacy/admin/simulator/simulator.py show`;
do not reset it unless you intend to discard its existing state and events.
The Bash scripts and Terraform provider operate on this same simulator.

## Plan and apply

```bash
terraform -chdir=terraform/environments/dev get
terraform -chdir=terraform/environments/dev plan
terraform -chdir=terraform/environments/dev apply
python3 legacy/admin/simulator/simulator.py events --changes
```

Review the plan before applying. With the untouched seed, dev creates four
fictional users, six group memberships, and four app-role assignments.
The dev root composes user, group-membership, and app-role-membership modules.
Moved blocks preserve the existing user and group-membership state addresses
when transitioning to the modules and keyed `for_each` resources.
The dev reader and developer groups retain their seeded unmanaged members.
The dev root does not remove other seeded assignments. Local Terraform state
and simulator state are ignored by Git. Do not run the Bash membership scripts
and Terraform as simultaneous owners of the same groups or assignments; the
scripts can remove relationships Terraform manages.

The CI plan additionally includes the synthetic ticket input described in
the [input stage guide](../ci/README.md#synthetic-ticket-input). The local
commands above omit it and retain the original four-user configuration.

## Import

Only import an existing assignment that the selected root is intended to own.
First add matching resource configuration to that root, then import with an ID
of `<service-principal-object-id>/<assignment-id>`:

```bash
terraform -chdir=terraform/environments/dev import \
  'module.app_role_memberships.localiam_app_role_assignment.membership["portal_reader_viewers"]' \
  '<service-principal-object-id>/<assignment-id>'
```

The example address must match the configuration you added; module instances
have different addresses. Inspect the simulator state to find fictional IDs.
Import changes Terraform state, not simulator assignments. Run and review a plan
afterwards. The dev provider allows only the dev portal service-principal ID,
including on import.

## Tests and limitations

```bash
LOCAL_IAM_PROVIDER_BIN_DIR="$PWD/.local-provider" \
  python3 -m unittest discover -s legacy/admin/tests -p 'test_*.py' -v
```

The Terraform integration tests create temporary, isolated simulator and
Terraform state; they do not reset the shared simulator. Without the
environment variable, the provider integration tests are skipped. The
simulator uses a shared file lock for provider and Bash commands; it is
intended for local WSL/Linux use.
Terraform state locks are independent of simulator locking, and separate
Terraform states must never manage the same assignment.

The allowlist is an accidental-misconfiguration safeguard, not a security
boundary. Its configuration can be changed. Group memberships require an
explicitly allowed group ID. UPNs must use a fictional `.invalid` domain.
User attributes and membership attributes require replacement, and deletion
of a user still referenced by an IAM relationship fails. Import is not
implemented for these two resources.

The provider is a local simulator implementation, not an Azure provider or
production IAM migration. The [GitHub Actions workflow](../ci/README.md)
starts from a fresh simulator and uses an ephemeral state backend; it does not
reuse these local files. A production backend, remaining memberships, and
live-provider behavior are outside this POC.
