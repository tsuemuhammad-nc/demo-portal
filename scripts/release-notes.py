#!/usr/bin/env python3
"""Writes release-notes.md: every commit and pull request since the last run that got all the way to Production.

In Azure Pipelines it asks for that run. Anywhere else, name a commit: python3 scripts/release-notes.py --since COMMIT
"""
import argparse
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request

env = os.environ.get


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


def last_release():
    """The commit of the last run of this pipeline on main that fully succeeded, or None if there isn't one."""
    query = urllib.parse.urlencode({"definitions": env("SYSTEM_DEFINITIONID"), "branchName": "refs/heads/main", "statusFilter": "completed", "resultFilter": "succeeded",
                                    "queryOrder": "finishTimeDescending", "$top": 1, "api-version": "7.1"})
    url = f"{env('SYSTEM_COLLECTIONURI')}{urllib.parse.quote(env('SYSTEM_TEAMPROJECT'))}/_apis/build/builds?{query}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {env('SYSTEM_ACCESSTOKEN')}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        runs = json.load(r)["value"]
    return runs[0]["sourceVersion"] if runs else None


p = argparse.ArgumentParser()
p.add_argument("--since", help="the commit that was released last")
a = p.parse_args()
since = a.since or (last_release() if env("TF_BUILD") else None)
head = git("rev-parse", "HEAD")
log = git("log", "--format=%h%x09%an%x09%s", f"{since}..{head}" if since else head)
commits = [line.split("\t", 2) for line in log.splitlines()]
# Azure Repos writes "Merged PR 12: title". GitHub writes "Merge pull request #12" or "title (#12)".
prs = {m[1]: subject for _, _, subject in commits if (m := re.search(r"(?:Merged PR |Merge pull request #|\(#)(\d+)", subject))}

out = [f"# Release {env('BUILD_BUILDNUMBER', 'local')}", "", f"- **Commit:** `{head}`",
       f"- **Since:** {f'`{since}`, the last one released to Production' if since else 'the start. Nothing has been released before'}", "",
       f"## Pull requests ({len(prs)})", "", *([f"- PR {n}: {s}" for n, s in prs.items()] or ["None."]), "",
       f"## Commits ({len(commits)})", "", *([f"- `{h}` {s} ({who})" for h, who, s in commits] or ["None. This is the same code as the last release."]), ""]
with open("release-notes.md", "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("\n".join(out))
