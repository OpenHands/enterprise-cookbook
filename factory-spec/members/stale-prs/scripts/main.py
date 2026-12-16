"""Print open pull requests that have had no update for `stale_days` days."""

import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone

with open(os.environ["AUTOMATION_CONFIG_PATH"]) as f:
    config = json.load(f)

repository = config["repository"]
cutoff = datetime.now(timezone.utc) - timedelta(days=int(config.get("stale_days", 14)))

url = f"https://api.github.com/repos/{repository}/pulls?state=open&sort=updated&direction=asc&per_page=100"
request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
with urllib.request.urlopen(request, timeout=30) as response:
    pulls = json.load(response)

stale = [
    pr
    for pr in pulls
    if datetime.fromisoformat(pr["updated_at"].replace("Z", "+00:00")) < cutoff
]
print(f"{repository}: {len(stale)} stale pull request(s) (no update since {cutoff:%Y-%m-%d})")
for pr in stale:
    print(f"  #{pr['number']} {pr['title']} - {pr['html_url']}")
