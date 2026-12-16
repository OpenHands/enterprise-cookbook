# PR Triage Factory

Keeps a repository's pull request queue healthy with two small automations:

- **stale-prs** reports pull requests with no update for a set number of days, each weekday morning.
- **new-pr-digest** lists pull requests opened in the last four hours, every four hours.

Both run a script and use no LLM, so each run costs no tokens.
