# Synthetic IAM source simulator

The source scripts and simulator provide fictional IAM data for validating
the Terraform migration. Identities, applications, IDs, relationships, and
scopes are synthetic. The seed includes nested groups, shared owners, role
assignments, and intentionally stale access.

## Run

Use WSL or Linux with Bash and Python 3. From the repository root:

```bash
python3 legacy/admin/simulator/simulator.py init
python3 legacy/admin/simulator/simulator.py run-all
python3 legacy/admin/simulator/simulator.py events --changes
python3 legacy/admin/simulator/simulator.py show
```

The simulator writes state and events to
`legacy/admin/.mock-state/`. `init` does not overwrite existing state. Use
`python3 legacy/admin/simulator/simulator.py reset` only when you intend to
discard simulated changes and restore the seed.

Run the integration tests with:

```bash
python3 -m unittest discover -s legacy/admin/tests -p 'test_*.py' -v
```

## Safety boundaries

The scripts use a local `az` substitute backed by the simulator. It makes no
network calls, rejects unsupported commands and non-Graph URLs, and supports
only the operations used by this source set. Do not use real credentials or
remove these boundaries. The [dev migration guide](../../terraform/LOCAL-IAM.md)
uses a local Terraform provider with the same simulator state; do not point a
real Azure provider or production script at it.
