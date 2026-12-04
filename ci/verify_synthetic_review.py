#!/usr/bin/env python3
"""Verify a manual synthetic apply references a reviewed plan from this branch."""

import json
import os
import re
import subprocess
from pathlib import Path


WORKFLOW_PATH = ".github/workflows/iam-poc.yml"


def verify(actor, reviewers, run_id, attempt, repository, branch, sha, workflow_id, run, jobs, artifacts):
    if not isinstance(reviewers, list) or not reviewers or any(
        not isinstance(reviewer, str) or not reviewer for reviewer in reviewers
    ):
        raise ValueError("The synthetic reviewer allowlist must contain usernames")
    if actor.casefold() not in {reviewer.casefold() for reviewer in reviewers}:
        raise ValueError("The actor is not in the synthetic reviewer allowlist")
    if not re.fullmatch(r"[1-9][0-9]{0,19}", run_id):
        raise ValueError("A valid plan run ID is required")
    if not re.fullmatch(r"[1-9][0-9]{0,9}", attempt):
        raise ValueError("A valid plan attempt is required")
    if (
        run["id"] != int(run_id)
        or run["workflow_id"] != workflow_id
        or run["path"] != WORKFLOW_PATH
        or run["event"] not in ("push", "workflow_dispatch")
        or run["status"] != "completed"
        or run["conclusion"] != "success"
        or run["run_attempt"] != int(attempt)
        or run["head_repository"]["full_name"].casefold() != repository.casefold()
        or run["head_branch"] != branch
        or run["head_sha"] != sha
    ):
        raise ValueError("The selected attempt must be a successful plan on this branch and commit")
    plan_jobs = [job for job in jobs if job["name"] == "plan"]
    if len(plan_jobs) != 1 or plan_jobs[0]["conclusion"] != "success":
        raise ValueError("The selected run has no successful plan job")
    artifact_name = f"synthetic-plan-{run_id}-{attempt}"
    matches = [artifact for artifact in artifacts if artifact["name"] == artifact_name and not artifact["expired"]]
    if len(matches) != 1:
        raise ValueError("The selected run has no unexpired, unique synthetic plan artifact")
    return artifact_name


def api(path):
    response = subprocess.run(["gh", "api", path], check=True, stdout=subprocess.PIPE, text=True)
    return json.loads(response.stdout)


def main():
    env = os.environ
    run_id = env["PLAN_RUN_ID"]
    attempt = env["PLAN_ATTEMPT"]
    if not re.fullmatch(r"[1-9][0-9]{0,19}", run_id):
        raise ValueError("A valid plan run ID is required")
    if not re.fullmatch(r"[1-9][0-9]{0,9}", attempt):
        raise ValueError("A valid plan attempt is required")
    if env["GITHUB_RUN_ATTEMPT"] != "1":
        raise ValueError("Start a new manual apply run instead of re-running one")
    reviewers = json.loads((Path(__file__).parent / "synthetic-reviewers.json").read_text(encoding="utf-8"))
    repo = env["GITHUB_REPOSITORY"]
    prefix = f"repos/{repo}/actions"
    workflow = api(f"{prefix}/workflows/iam-poc.yml")
    run = api(f"{prefix}/runs/{run_id}/attempts/{attempt}")
    jobs = api(f"{prefix}/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")
    artifacts = api(f"{prefix}/runs/{run_id}/artifacts?per_page=100")
    artifact = verify(
        env["GITHUB_ACTOR"], reviewers["reviewers"], run_id, attempt, repo,
        env["GITHUB_REF_NAME"], env["GITHUB_SHA"], workflow["id"],
        run, jobs["jobs"], artifacts["artifacts"],
    )
    with Path(env["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        output.write(f"plan_run_id={run_id}\nartifact={artifact}\n")
    print(f"Simulated reviewer @{env['GITHUB_ACTOR']} selected plan run {run_id}, "
          f"attempt {attempt}, at {env['GITHUB_SHA']}.")


if __name__ == "__main__":
    main()
