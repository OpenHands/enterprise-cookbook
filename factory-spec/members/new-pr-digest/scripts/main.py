"""Print pull requests opened in the last four hours."""

import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone

with open(os.environ["AUTOMATION_CONFIG_PATH"]) as f:
    config = json.load(f)

repository = config["repository"]
since = datetime.now(timezone.utc) - timedelta(hours=4)

url = f"https://api.github.com/repos/{repository}/pulls?state=open&sort=created&direction=desc&per_page=50"
request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
with urllib.request.urlopen(request, timeout=30) as response:
    pulls = json.load(response)

recent = [
    pr
    for pr in pulls
    if datetime.fromisoformat(pr["created_at"].replace("Z", "+00:00")) >= since
]
print(f"{repository}: {len(recent)} pull request(s) opened since {since:%Y-%m-%d %H:%M} UTC")
for pr in recent:
    print(f"  #{pr['number']} {pr['title']} by {pr['user']['login']} - {pr['html_url']}")
