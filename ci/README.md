# Synthetic IAM GitHub Actions PoC

This workflow manages only the fictional local IAM simulator. It runs on
GitHub-hosted Linux runners; it does not deploy Kubernetes or connect to Azure.
Never use it with real identities, credentials, or real Terraform state.

## Flow

1. A pull request targeting `main` runs plans for dev and prod using the
   latest snapshot available when the job starts. Find the plans in the
   **Synthetic IAM Terraform / plan** job log. It also runs snapshot,
   approval, and local Terraform integration tests. On the first installation,
   before the workflow is on `main` and before the state branch exists, the
   plan uses a temporary fictional seed and reports a warning.
2. Review and approve the PR at its latest commit, then merge it. The apply job
   verifies that the merge commit is the current `main` tip and that a merged
   PR has at least one active approval of its current head. Direct pushes,
   older approvals, and stale reruns are rejected. This is a PoC check, not a
   substitute for branch protection or an enterprise approval policy.
3. The apply job restores the latest snapshot, creates fresh plans, and applies
   them sequentially. PR plans are informational: state or configuration may
   have changed, and the post-merge plans are not the reviewed plan files.
4. It publishes simulator state and separate dev/prod Terraform state together
   in the `iam-poc-state` branch. A manifest records which state files exist
   and their checksums. The branch is a Git snapshot, not a Terraform backend.

An apply is triggered for every push to `main`, even documentation changes.
This ensures a later push cannot leave a skipped, stale apply as the last run.
Only one initialization or apply runs at a time; PR plans use a read-only
snapshot and can run concurrently. GitHub may replace pending runs in a
concurrency group; the latest main commit must pass the approval check.

## One-time setup

1. Enable GitHub Actions in the private repository. Ensure organization
   policies permit GitHub-hosted runners and the actions used by the workflow.
   The workflow requires `contents: write` for initialization and apply and
   `pull-requests: read` for approval verification. Repository/organization
   policy and branch rules must allow the Actions token to create and push to
   `iam-poc-state`; do not allow people or other workflows to write it.
2. Merge this workflow into `main`. The first automatic apply will fail until
   initialization is complete because the state branch does not exist.
3. In **Actions > Synthetic IAM Terraform > Run workflow**, select `main`.
   This initializes a **fresh** simulator from the fictional seed and creates
   `iam-poc-state`. It does not import or modify your local simulator or local
   Terraform state. Re-running initialization refuses to overwrite the branch.
   After the workflow is on `main`, PR plans also fail if the state branch is
   missing; they never silently replace persistent state with a new seed.
4. Open an IAM-change PR, inspect both plan logs, approve its latest commit,
   and merge. Confirm the apply job succeeds and the snapshot branch changes.
   GitHub does not allow PR authors to approve their own PRs, so this workflow
   requires another reviewer with access to the repository.

The dev example in `terraform/environments/dev/users.tf` creates the
fictional Jordan user and adds that user to `lab-dev-app-users`. If this
example is merged together with the workflow, include another approved PR
after initialization to trigger its first apply.

GitHub Free private repositories have restrictions on branch protection and
deployment approvals. Check what your account and organization allow; the
workflow's simple review check does not enforce required reviewers, prevent
other direct pushes, or guarantee that the PR plan was reviewed. A separate
environment approval is not configured.

## Failures and recovery

- On a failed apply, the workflow attempts to publish the resulting snapshot
  so partial changes are not silently discarded. The job still fails.
- A failed apply or publish also attempts to upload the fictional simulator
  and Terraform state as a seven-day recovery artifact. Cancellation, runner
  loss, or artifact-upload failure can prevent recovery.
- Stop and inspect the failed run, snapshot branch, and artifact before
  rerunning. If publication failed, the branch still contains the previous
  snapshot; do not blindly rerun or overwrite it with an artifact. Recover
  both Terraform and simulator files together, regenerate the manifest using
  `iam_snapshot.py save`, review the result, and publish it deliberately.
- Never force-push the state branch or modify it concurrently with a job.
  The local file locks do not lock Git or other machines. The workflow's
  concurrency group only coordinates jobs in this repository that use it.
- If an outdated push is rejected, the latest approved PR merge must run
  successfully. A later unapproved or direct push does not authorize an apply.

This design is for synthetic learning only. Real IAM requires a real provider,
secure short-lived credentials, a remote state backend with locking and access
controls, verified approval policies, safe adoption/import, and recovery.
