# Offline synthetic admin lab

This fictional reconstruction is a starting point for a script-to-Terraform
exercise. It is not a literal or complete copy: identities, applications,
IDs, names, relationships and scopes are invented. The reduced data includes
nested groups, empty desired lists, shared owners, two environments, role
assignments and intentionally stale access. The Python exploration scripts,
deprecated scripts and secondary regional Terraform root are not reproduced.

## Run the Bash scenario

Use WSL, Bash and Python 3 (standard library only). From the PoC repository
root:

```bash
# Create the initial fictional state once. This refuses to overwrite a lab.
python3 legacy/admin/simulator/lab.py init

# Run all six Bash administration scripts.
python3 legacy/admin/simulator/lab.py run-all

# Inspect changes and the resulting state.
python3 legacy/admin/simulator/lab.py events --changes
python3 legacy/admin/simulator/lab.py show
```

Run one script independently, for example:

```bash
bash legacy/admin/assets/scripts/set_usergroups_membership.sh
```

To check idempotency, compare the counts before and after another run:

```bash
python3 legacy/admin/simulator/lab.py events --changes | wc -l
python3 legacy/admin/simulator/lab.py run-all
python3 legacy/admin/simulator/lab.py events --changes | wc -l
```

With no errors, the counts should match. The event file records reads as well
as mutations and errors; `--changes` filters the entire log, not just the most
recent run. Data and audit events are stored locally in ignored
`legacy/admin/.mock-state/state.json` and
`events.jsonl`. To discard both and restore the initial drifted scenario:

```bash
python3 legacy/admin/simulator/lab.py reset
```

To experiment, edit the fictional desired relationships in `assets/scripts/`
or its `variables/` directory, then run the relevant script and inspect events.
The simulator rejects unknown identities: add fictitious objects to
`simulator/seed.json` and reset when extending the scenario. Reset discards
previous simulated changes and events. Changes are applied as individual
commands, not as a transaction; a failure can leave earlier changes in place.

To exercise error handling, inject a failure and inspect the failed event:

```bash
IAM_LAB_FAIL_ON=ad.group.member.list \
  bash legacy/admin/assets/scripts/set_usergroups_membership.sh
python3 legacy/admin/simulator/lab.py events --changes
```

Other supported failure names include `ad.group.member.add`,
`graph.owners.post`, and `graph.assignments.delete`. The name is recorded in
each event. To run the integration tests:

```bash
python3 -m unittest discover -s legacy/admin/tests -p 'test_*.py' -v
```

## PowerShell example

After initializing the same lab, the additional group-creation example can be
run from Windows PowerShell, from the PoC repository root:

```powershell
pwsh -NoProfile -File .\legacy\admin\assets\scripts\create_or_update_azure_ad_groups.ps1
```

On Windows it invokes Python through WSL; on Linux it needs PowerShell and
Python 3 on `PATH`. It uses the same default state. It is not included in
`run-all`, so it is an optional separate exercise.

## Safety and limits

The Bash scripts define an `az` shell function that invokes only the local
Python simulator; the PowerShell script similarly defines its own `az`
function. The simulator never invokes the Azure CLI or makes network calls,
does not pass through unknown commands, and rejects non-Graph URLs. The Graph
URLs are parsed as data. It supports only the specific operations used here,
not the complete Azure CLI or Microsoft Graph. Tests check the no-fallback
boundary, pagination, additions, removals, repeated runs and failure paths.
Do not substitute real credentials or remove these boundaries.

The `.tf.example` files are deliberately not loadable Terraform configuration.
Terraform providers do not use the `az` shell function. The
[local Terraform exercise](../../terraform/LOCAL-IAM.md) uses a dedicated
provider and the same simulator state. The earlier
[mocked-provider exercise](terraform/app-role-memberships/README.md) does not
change simulator state. Do not point a real Azure provider or an unmodified
production script at this lab.
