# Improve Review Workflows

Use the results of OpenHands pull request (PR) reviews to improve a review skill. In this recipe, you'll find a pattern in merged PRs, make one change to the skill, and compare both revisions on the same held-out PRs.

## How It Works

Juan Michelini and Graham Neubig used GitHub Actions to run OpenHands reviews when PRs became ready. After merge, they used human replies and the final patch to evaluate which actionable suggestions developers incorporated. They tracked outcomes in Laminar and fed qualitative assessments and the current review prompt into a model to propose changes. One proposal addressed reviews that recommended generic best practices over the repository's existing mock-based testing conventions. [How to Create Effective Agent Skills](https://www.openhands.dev/blog/20260227-creating-effective-agent-skills#monitoring-and-improving-skills)

This example follows that proposal. Check whether asking the reviewer to inspect nearby tests reduces unsupported comments while preserving its ability to find real gaps in coverage.

```mermaid
flowchart LR
    A["OpenHands PR review"] --> B["Score review from replies and final patch"]
    T["Conversation or trace"] -.-> B
    B --> C["Draft one skill edit"]
    C --> D["Replay both revisions on held-out PRs"]
    D --> E["Review scores and decide whether to adopt"]
    E --> A
```

## Run It

With Python 3.10 or later, run the report from the Cookbook repository.

```bash
cd improve-review-workflows
python3 review_workflow.py
```

[review_workflow.py](./review_workflow.py) reads synthetic, pre-scored examples from [review-results.json](./review-results.json) and reports the results offline. The OpenHands replay steps below show how to produce your own scores.

```text
Merged PRs scored: 2
Actionable suggestions incorporated: 1/2
Unsupported convention comments: 2 (merged-101, merged-102)
Held-out PRs scored: 3
Baseline: unsupported comments = 1, known blockers found = 1/1
Candidate: unsupported comments = 0, known blockers found = 1/1
Candidate gate: pass
```

The merged cohort provided the evidence for the edit. The three held-out PRs test it separately. This example's gate requires fewer unsupported comments overall, no increase on any case, and no loss of any known blocker the baseline found. The comparison needs at least one labeled blocker. The script returns exit code 1 when the candidate misses the gate.

## Repeat With Your PRs

### Score Recent Reviews

Start with a small batch of merged PRs from your [OpenHands code review workflow](https://docs.openhands.dev/openhands/usage/use-cases/code-review). Record the PR, reviewed commit, skill revision, and OpenHands conversation ID for each review.

| Source | Use It To |
| --- | --- |
| GitHub review comments and replies | Identify the suggestion and how the developer responded. Use the equivalent review data from your Git provider. |
| Final merged patch | Verify whether the merged change addressed the suggestion. |
| OpenHands conversation or trace | Check what the reviewer inspected when you need to explain a finding. Use the conversation or your [OpenTelemetry backend](https://docs.openhands.dev/sdk/guides/observability), such as Laminar. |

Copy the fixture format and add each distinct scored suggestion to `merged_reviews`. Mark actionable suggestions `incorporated` or `not_incorporated` using the merged patch. Mark unsupported suggestions `not_actionable`, with `repository_convention` as the reason when the evidence shows a conflict with an established pattern and the reviewer identifies no concrete problem. Resolve or leave out uncertain cases before reporting uptake. Record the evidence alongside the scores in your own review records.

### Propose One Skill Change

Give OpenHands the existing review skill and two or three verified examples of the recurring problem. Ask it to cite those examples and propose one edit for human review. In this case, keep the current policy for finding missing coverage and add a check before recommending an alternative testing approach.

```text
Before suggesting a different mocking or test setup pattern, inspect the
nearest relevant tests or the repository's testing guide. If the PR follows
the established pattern, flag it only when you can point to a specific
coverage gap or failure mode. Continue to report missing tests for changed
behavior.
```

Save the baseline and candidate skill revisions in Git. The example holds the model and review configuration fixed so the skill edit is the only intended change.

### Replay the Same PRs

Pick cases you kept out of the edit. Include a PR that follows the local mock pattern, a PR with a known coverage gap, and a clean PR. Record the expected blockers before running either revision.

1. In two fresh OpenHands conversations per case, use the same repository, reviewed head commit, base commit, model, tools, and settings. Load the baseline skill in one conversation and the candidate in the other. If your workflow loads repository skills at startup, stage the intended revision before starting each conversation.
2. Give both runs the same task. For example, use the prompt below with the same base and head SHAs. Keep the replay findings in the conversations or your evaluation store.
3. Score each result against the same rubric. In `held_out_reviews`, enter the expected blocker IDs and, for each skill revision, the IDs it found from that list and the count of unsupported comments. Count speculative blockers as unsupported comments when the evidence does not substantiate them.

```text
Use the PR review skill to review the diff from BASE_SHA to HEAD_SHA.
Inspect repository context as needed. Return findings in this conversation
with a file, line, and explanation for each. Do not modify files or post
to the PR.
```

Run the comparison with your scored data.

```bash
python3 review_workflow.py /path/to/scored-reviews.json
```

Review disagreements before adopting the edit. Once you roll it out, track uptake and unsupported comments on new reviews with the skill revision attached. If you repeat this regularly, run the post-merge scoring and paired replays in your CI or an [OpenHands automation](https://docs.openhands.dev/openhands/usage/agent-canvas/ci-deployment).

## Related

<!-- docs:cards -->

- [Measure Software Delivery](../measure-software-delivery/) - Join OpenHands runs, usage, and verified PR outcomes.
- [Monitoring and Improving Skills](https://docs.openhands.dev/overview/skills/monitoring) - Collect traces and use feedback to refine skills.
- [How to Evaluate Agent Skills](https://hub.openhands.dev/blog/evaluating-agent-skills) - Design evaluation cases and compare skill revisions.

<!-- /docs:cards -->
