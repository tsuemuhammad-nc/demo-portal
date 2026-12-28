#!/usr/bin/env python3
"""Fails if a NuGet package has a known vulnerability. Run `dotnet restore` first.

`dotnet list package --vulnerable` exits with 0 even when it finds something, so this reads its report and decides.
Accepted risks are listed in security-exceptions.json, and each one stops working on its expiry date.
"""
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
run = subprocess.run(["dotnet", "list", "package", "--vulnerable", "--include-transitive", "--format", "json"], cwd=ROOT, capture_output=True, text=True)
try:
    report = json.loads(run.stdout)
except ValueError:
    report = {}
if run.returncode or not report.get("projects") or report.get("problems"):
    print("The dependency check itself failed, so nothing was checked. Did `dotnet restore` run?", run.stdout, run.stderr, sep="\n", file=sys.stderr)
    sys.exit(2)

accepted = {}
for e in json.loads((ROOT / "security-exceptions.json").read_text())["exceptions"]:
    if not all(e.get(k) for k in ("advisory", "reason", "owner", "expires")):
        sys.exit("Every entry in security-exceptions.json needs: advisory, reason, owner, expires")
    accepted[e["advisory"]] = e

found = {}                                                     # each problem once, however many projects use it
for project in report["projects"]:
    for fw in project.get("frameworks", []):
        for kind, how in (("topLevelPackages", "added directly"), ("transitivePackages", "brought in by another package")):
            for p in fw.get(kind, []):
                for v in p["vulnerabilities"]:
                    found.setdefault((p["id"], p["resolvedVersion"], v["advisoryurl"]), (v["severity"], how))

blocked = []
for (name, version, url), (severity, how) in sorted(found.items()):
    e = accepted.get(url)
    if e and date.fromisoformat(e["expires"]) >= date.today():
        print(f"ACCEPTED until {e['expires']}: {name} {version}, {url}\n  {e['reason']} ({e['owner']})")
        continue
    blocked.append(name)
    print(f"{severity.upper()}: {name} {version}, {how}\n  {url}" + (f"\n  Its exception ended {e['expires']}." if e else ""))

if not blocked:
    print("PASS: no package has a known vulnerability that isn't already accepted.")
    sys.exit(0)
if os.environ.get("TF_BUILD"):
    print(f"##vso[task.logissue type=error]Vulnerable packages: {', '.join(sorted(set(blocked)))}. Update them before merging.")
print("""
BLOCKED: the packages above have known vulnerabilities.

What to do:
  1. Open the link to see which version fixes it.
  2. Update it: dotnet add src/TsmDemoPortal package NAME
     This also works for a package brought in by another one.
  3. Commit the .csproj and every packages.lock.json that changed.
  No fix yet? RUNBOOK.md says how to record an exception.""")
sys.exit(1)
