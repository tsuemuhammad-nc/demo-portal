#!/usr/bin/env bash
# Makes a local branch, demo/blocked-pr, that both security gates should block:
#   - a made-up client secret in appsettings.Test.json
#   - an old Newtonsoft.Json with a known high-severity vulnerability
# The secret is random and opens nothing. It's made here, not stored here, so main always scans clean.
# Never merge the branch. It isn't pushed until you push it.
set -euo pipefail
cd "$(dirname "$0")/.."
BRANCH=demo/blocked-pr
[ -z "$(git status --porcelain)" ] || { echo "Commit or stash your changes first." >&2; exit 1; }
! git show-ref -q --verify "refs/heads/$BRANCH" || { echo "$BRANCH already exists. To remake it: git branch -D $BRANCH" >&2; exit 1; }
START=$(git branch --show-current)
git switch -q -c "$BRANCH"
python3 - <<'PY'
import random, string
path = "src/TsmDemoPortal/appsettings.Test.json"
letters = string.ascii_letters + string.digits
pick = lambda n: "".join(random.choices(letters, k=n))
fake = pick(3) + "8Q" + "~" + pick(34)                          # the shape of an Entra client secret
line = '    "ClientId": "__TEST_CLIENT_ID__",\n'
text = open(path).read()
assert line in text, "ClientId line not found"
open(path, "w").write(text.replace(line, line + f'    "ClientSecret": "{fake}",\n'))
PY
dotnet add src/TsmDemoPortal package Newtonsoft.Json --version 12.0.3 >/dev/null
dotnet restore >/dev/null
git commit -qam "Fix Test sign-in quickly (demo: this should be blocked)"
git switch -q "$START"
echo "Made $BRANCH, and you're back on $START."
echo "Push it and open a pull request into main: git push -u origin $BRANCH"
