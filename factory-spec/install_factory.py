#!/usr/bin/env python3
"""Install a spec-managed factory from a plugin in a git repository.

Calls the automation service's factory-spec routes:

    POST /api/automation/v1/factory-spec/preflight   read-only check
    POST /api/automation/v1/factory-spec             install

By default it installs the `pr-triage-factory` plugin from this repo. Point
--ref at a branch to try a factory before it is merged.

    export OH_AUTOMATION_URL=http://localhost:8000     # service base URL
    export OH_API_KEY=...                              # session key or API key
    python install_factory.py --ref factory-spec-example --preflight-only
    python install_factory.py --ref factory-spec-example --repository OpenHands/enterprise-cookbook
"""

import argparse
import json
import os
import sys

import requests

DEFAULT_SOURCE = "github:OpenHands/enterprise-cookbook"
DEFAULT_REPO_PATH = "factory-spec/pr-triage-factory"
DEFAULT_IDENTIFIER = "pr-triage-factory"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--source", default=DEFAULT_SOURCE)
    p.add_argument("--repo-path", default=DEFAULT_REPO_PATH)
    p.add_argument("--ref", default="main", help="branch, tag, or commit SHA")
    p.add_argument("--name", default="PR Triage Factory")
    p.add_argument("--identifier", default=DEFAULT_IDENTIFIER)
    p.add_argument("--repository", required=True, help="owner/repo the factory watches")
    p.add_argument("--stale-days", type=int, default=14)
    p.add_argument("--preflight-only", action="store_true")
    return p.parse_args()


def headers() -> dict[str, str]:
    key = os.environ["OH_API_KEY"]
    return {"X-Session-API-Key": key, "Authorization": f"Bearer {key}"}


def main() -> int:
    args = parse_args()
    base = os.environ.get("OH_AUTOMATION_URL", "http://localhost:8000").rstrip("/")
    url = f"{base}/api/automation/v1/factory-spec"
    plugin = {"source": args.source, "repo_path": args.repo_path, "ref": args.ref}
    inputs = {"repository": args.repository, "stale_days": args.stale_days}

    preflight = requests.post(
        f"{url}/preflight",
        json={"plugin": plugin, "inputs": inputs},
        headers=headers(),
        timeout=120,
    )
    preflight.raise_for_status()
    result = preflight.json()
    if not result["valid"]:
        print(json.dumps(result["errors"], indent=2), file=sys.stderr)
        return 1
    print(f"Preflight ok at {result['factory']['resolved_ref']}")
    for member in result["automations"]:
        print(f"  {member['id']}: {member['trigger']}")
    if args.preflight_only:
        return 0

    response = requests.post(
        url,
        json={
            "name": args.name,
            "identifier": args.identifier,
            "plugin": plugin,
            "inputs": inputs,
        },
        headers=headers(),
        timeout=120,
    )
    if response.status_code == 409:
        print(response.json()["detail"], file=sys.stderr)
        return 1
    response.raise_for_status()
    installed = response.json()
    verb = "Installed" if response.status_code == 201 else "Already installed"
    print(f"{verb} factory {installed['factory']['id']}")
    for automation in installed["automations"]:
        print(f"  {automation['name']} ({automation['id']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
