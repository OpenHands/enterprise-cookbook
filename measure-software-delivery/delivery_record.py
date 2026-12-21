"""Summarize selected OpenHands Activity Log rows and one GitHub PR."""

import argparse
import csv
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path


FIXTURES = Path(__file__).resolve().parent / "fixtures"
RUN_FIELDS = {"run_id", "start_time", "status", "conversation_id", "cost"}


def read_runs(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not RUN_FIELDS.issubset(reader.fieldnames or []):
            raise ValueError("The Activity Log CSV is missing required columns.")
        runs = list(reader)
    if any(run[field] is None for run in runs for field in RUN_FIELDS):
        raise ValueError("An Activity Log row is incomplete.")
    run_ids = {run["run_id"] for run in runs}
    if not runs or "" in run_ids or len(run_ids) != len(runs):
        raise ValueError("Supply at least one run with unique, nonempty run IDs.")
    return runs


def utc_timestamp(value: str) -> datetime:
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("Use ISO 8601 run and merge timestamps.") from None
    if timestamp.tzinfo is None:
        raise ValueError("Use timestamps that include a time zone.")
    return timestamp


def print_record(runs: list[dict[str, str]], pr: dict) -> None:
    try:
        costs = [Decimal(run["cost"]) for run in runs if run["cost"]]
    except InvalidOperation:
        raise ValueError("Use numeric USD amounts or leave cost blank.") from None
    if any(not cost.is_finite() or cost < 0 for cost in costs):
        raise ValueError("Reported costs must be finite, nonnegative USD amounts.")

    print(f"PR #{pr['number']}: {pr['state']} ({pr['url']})")
    print(f"PR head: {pr['headRefOid']}")
    starts = [utc_timestamp(run["start_time"]) for run in runs if run["start_time"]]
    merged_at = pr["mergedAt"]
    if merged_at and starts:
        elapsed = utc_timestamp(merged_at) - min(starts)
        if elapsed.total_seconds() < 0:
            raise ValueError("The PR merged before the earliest selected run started.")
        print(f"Elapsed to merge: {elapsed.total_seconds() / 60:g} minutes")
    else:
        print("Elapsed to merge: unavailable")

    coverage = f"{len(costs)}/{len(runs)} runs"
    if not costs:
        print(f"Inference: unavailable ({coverage} reported)")
    elif len(costs) < len(runs):
        print(f"Inference: ${sum(costs):.2f} partial ({coverage} reported)")
    else:
        print(f"Inference: ${sum(costs):.2f} ({coverage} reported)")

    changes_requested = sum(
        review["state"] == "CHANGES_REQUESTED" for review in pr["reviews"]
    )
    print(f"Reviews requesting changes: {changes_requested}")
    checks = pr["statusCheckRollup"] or []
    if not checks:
        print("Checks: unavailable")
    for check in checks:
        if check["__typename"] == "CheckRun":
            print(f"Check: {check['name']} = {check['conclusion'] or check['status']}")
        else:
            print(f"Status: {check['context']} = {check['state']}")
    for run in runs:
        conversation = run["conversation_id"] or "unavailable"
        trace_ref = run.get("trace_ref")
        trace = f", trace {trace_ref}" if trace_ref else ""
        print(
            f"Run: {run['run_id']} {run['status']} "
            f"(conversation {conversation}{trace})"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=FIXTURES / "activity-log.csv")
    parser.add_argument("--pr", type=Path, default=FIXTURES / "pr.json")
    args = parser.parse_args()
    try:
        runs = read_runs(args.runs)
        with args.pr.open(encoding="utf-8") as source:
            pr = json.load(source)
        print_record(runs, pr)
    except json.JSONDecodeError as error:
        parser.exit(2, f"Invalid GitHub PR JSON at line {error.lineno}.\n")
    except KeyError as error:
        parser.exit(2, f"GitHub PR JSON is missing the {error.args[0]} field.\n")
    except OSError as error:
        parser.exit(2, f"Could not read an input file: {error.strerror}.\n")
    except ValueError as error:
        parser.exit(2, f"{error}\n")
    except (TypeError, AttributeError):
        parser.exit(2, "Expected an Activity Log CSV and a JSON object for one PR.\n")


if __name__ == "__main__":
    main()
