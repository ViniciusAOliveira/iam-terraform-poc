# Synthetic legacy Bash workflow

`manage_iam.sh` represents an imperative legacy process without touching a cloud account. It writes JSON files to `.mock-state/` for five IAM resource categories.

Use it to practice:

- discovering implicit inputs and defaults;
- identifying non-idempotent or weakly idempotent behavior;
- separating data from procedure;
- mapping operations to Terraform resources;
- deciding which existing objects would be imported/adopted;
- spotting security and auditability problems.

Run:

```bash
./manage_iam.sh apply
./manage_iam.sh show
./manage_iam.sh destroy   # deletes local mock state only

# Optional local inputs:
POC_ENVIRONMENT=environment-b POC_PROJECT=demo-platform ./manage_iam.sh apply
```
