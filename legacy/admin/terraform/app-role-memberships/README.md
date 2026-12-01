# Local app-role membership exercise

This is the first Terraform slice of `set_service_principals_membership.sh`.
It models the fictional dev and prod portal memberships using
`azuread_app_role_assignment` and resolves role IDs from the simulator's
`seed.json`. The fixture is local data, not a lookup in Microsoft Entra.

## Run the tests

Install Terraform 1.17.2 (the latest stable release when this exercise was
created) and, from this directory, run:

```bash
terraform init -backend=false
terraform fmt -check -recursive
terraform validate
terraform test
```

Initialization downloads the pinned AzureAD provider and therefore requires
network access or a preconfigured provider mirror. The tests use Terraform's
mock provider: they require no Azure credentials, make no Azure API calls, and
keep their test state in memory. The provider schema is still required.

**Run `terraform test`, not `terraform plan` or `terraform apply`.** Mocking
exists only inside the test file. Ordinary plan or apply uses the real AzureAD
provider and is outside this lab's safety boundary. Do not configure cloud
credentials for the exercise.

## What this does and does not prove

The default memberships mirror the Bash inputs, including the empty production
editor role. The tests assert the eight desired assignment triples, exercise
removal from mocked Terraform state, and reject unknown roles and principals.
Role lookup also rejects disabled roles and roles that do not allow `User`.
Changing the input cannot alter the simulator's state.

The Bash script lists all existing assignments for each configured role and
deletes unlisted principals, including stale assignments in the seed. Terraform
only manages assignments in its state. An empty list removes previously managed
assignments, but does **not** discover or remove unmanaged ones. The mock
starts without the simulator's existing assignments; it does not demonstrate
import, removal of seed drift, provider API behavior, or live idempotency.
Those are separate migration exercises requiring an explicit ownership and
adoption strategy before any real-cloud work.
