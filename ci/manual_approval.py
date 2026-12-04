#!/usr/bin/env python3
"""Wait for the repository owner to approve a synthetic plan in an issue."""

import json
import os
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen


class GitHub:
    def __init__(self, api_url, repository, token):
        self.base = f"{api_url}/repos/{repository}"
        self.token = token

    def request(self, method, path, body=None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = Request(
            self.base + path, data=data, method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "Content-Type": "application/json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        with urlopen(request, timeout=30) as response:
            return json.load(response)


def approved(comments, owner, ticket):
    return any(
        comment["user"]["type"] == "User"
        and comment["user"]["login"].casefold() == owner.casefold()
        and comment["body"].strip() == ticket
        for comment in comments
    )


def wait_for_approval(github, issue_number, owner, ticket, timeout=3600):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        issue = github.request("GET", f"/issues/{issue_number}")
        if issue["state"] != "open":
            raise RuntimeError("Approval issue was closed without approval")
        page = 1
        while True:
            comments = github.request(
                "GET", f"/issues/{issue_number}/comments?per_page=100&page={page}",
            )
            if approved(comments, owner, ticket):
                return
            if len(comments) < 100:
                break
            page += 1
        time.sleep(30)
    raise TimeoutError("Timed out waiting for manual approval")


def main():
    github = GitHub(os.environ["GITHUB_API_URL"], os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"])
    ticket = os.environ["TICKET_NUMBER"]
    owner = os.environ["GITHUB_REPOSITORY_OWNER"]
    run_url = (
        f'{os.environ["GITHUB_SERVER_URL"]}/{os.environ["GITHUB_REPOSITORY"]}'
        f'/actions/runs/{os.environ["GITHUB_RUN_ID"]}/attempts/{os.environ["GITHUB_RUN_ATTEMPT"]}'
    )
    issue = github.request("POST", "/issues", {
        "title": f"Approve synthetic apply: {ticket} (run {os.environ['GITHUB_RUN_ID']})",
        "body": (
            f"Review the complete saved Terraform plan in [this workflow run]({run_url}).\n\n"
            f"To approve the entire synthetic plan, @{owner} must comment exactly:\n\n"
            f"`{ticket}`\n\n"
            "This request expires after one hour. No real IAM resources are changed."
        ),
    })
    message = f"Manual approval required: {issue['html_url']}"
    print(message, flush=True)
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as summary:
        summary.write(f"\n{message}\n")
    wait_for_approval(github, issue["number"], owner, ticket)
    github.request("PATCH", f"/issues/{issue['number']}", {"state": "closed"})
    print(f"Approved by repository owner for {ticket}.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        print(f"Manual approval failed: {error}", file=sys.stderr)
        sys.exit(1)
