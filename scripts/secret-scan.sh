#!/usr/bin/env bash
# Looks for passwords and keys in every commit of the current branch. Fails if it finds one.
set -euo pipefail
cd "$(dirname "$0")/.."
GITLEAKS=$(./scripts/get-scanner.sh gitleaks)
# HEAD: only this branch's history, so somebody else's blocked branch can't fail main.
# --redact: the log never repeats the secret.
CODE=0
"$GITLEAKS" git --no-banner --no-color --redact --verbose --log-opts=HEAD . || CODE=$?
[ $CODE != 0 ] || { echo "PASS: no secrets found."; exit 0; }
[ $CODE = 1 ] || { echo "The secret scan itself failed (code $CODE), so nothing was checked." >&2; exit $CODE; }
[ -z "${TF_BUILD:-}" ] || echo "##vso[task.logissue type=error]A secret was committed. This change can't be merged until it's replaced and removed."
cat <<'TEXT'

BLOCKED: a secret was committed. The file, line and commit are listed above.

What to do, in this order:
  1. Replace the secret where it was made (Entra, Azure, and so on) and turn off the old one.
     Anyone with access to the repo may have copied it, so deleting the line isn't enough.
  2. Put the new one in Key Vault or a secret pipeline variable. The app reads it from an environment variable.
  3. Remove it from the branch's history. RUNBOOK.md has the commands.
  Not a real secret? RUNBOOK.md says how to record an exception.
TEXT
exit 1
