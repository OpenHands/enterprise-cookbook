"""Summarize scored PR reviews and compare two skill revisions offline."""

import argparse
import json
from collections import defaultdict
from pathlib import Path


def report(results: dict) -> bool:
    merged = results["merged_reviews"]
    held_out = results["held_out_reviews"]
    case_ids = [review["case"] for review in merged + held_out]
    if len(case_ids) != len(set(case_ids)):
        raise ValueError("Case IDs must be unique across both cohorts.")

    actionable = incorporated = 0
    cases_by_reason: dict[str, list[str]] = defaultdict(list)
    for review in merged:
        for suggestion in review["suggestions"]:
            match suggestion["outcome"]:
                case "incorporated":
                    actionable += 1
                    incorporated += 1
                case "not_incorporated":
                    actionable += 1
                case "not_actionable":
                    reason = suggestion.get("reason") or "unspecified"
                    cases_by_reason[reason].append(review["case"])
                case other:
                    raise ValueError(f"Unknown suggestion outcome: {other}")

    unsupported = {"baseline": 0, "candidate": 0}
    found = {"baseline": 0, "candidate": 0}
    expected_total = 0
    regressions = []
    for review in held_out:
        expected = set(review["expected_blockers"])
        expected_total += len(expected)
        scores = {}
        for revision in unsupported:
            result = review[revision]
            count = result["unsupported_comments"]
            matched = set(result["blockers_found"])
            if type(count) is not int or count < 0 or not matched <= expected:
                raise ValueError(f"Invalid score for {review['case']} ({revision}).")
            unsupported[revision] += count
            found[revision] += len(matched)
            scores[revision] = (matched, count)
        baseline_found, baseline_unsupported = scores["baseline"]
        candidate_found, candidate_unsupported = scores["candidate"]
        if (
            baseline_found - candidate_found
            or candidate_unsupported > baseline_unsupported
        ):
            regressions.append(review["case"])

    print(f"Merged PRs scored: {len(merged)}")
    uptake = f"{incorporated}/{actionable}" if actionable else "n/a (0 actionable)"
    print(f"Actionable suggestions incorporated: {uptake}")
    print(
        "Unsupported comments by reason:"
        if cases_by_reason
        else "Unsupported comments: none"
    )
    for reason, reason_cases in sorted(cases_by_reason.items()):
        cases = ", ".join(sorted(set(reason_cases)))
        print(f"  {reason}: {len(reason_cases)} ({cases})")
    print(f"Held-out PRs scored: {len(held_out)}")
    for revision in unsupported:
        blockers = f"{found[revision]}/{expected_total}" if expected_total else "n/a"
        print(
            f"{revision.title()}: unsupported comments = {unsupported[revision]}, "
            f"known blockers found = {blockers}"
        )
    if regressions:
        print(f"Regressions: {', '.join(regressions)}")
    passed = (
        expected_total > 0
        and unsupported["candidate"] < unsupported["baseline"]
        and not regressions
    )
    print(f"Candidate gate: {'pass' if passed else 'fail'}")
    return passed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "results",
        type=Path,
        nargs="?",
        default=Path(__file__).with_name("review-results.json"),
    )
    args = parser.parse_args()
    try:
        results = json.loads(args.results.read_text(encoding="utf-8"))
        return 0 if report(results) else 1
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
