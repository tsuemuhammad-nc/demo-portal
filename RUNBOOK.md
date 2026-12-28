# Runbook

## Promote a release
1. Merge the pull request into `main`. The pipeline builds once and deploys to Test.
2. Check Test. Open the run's **release-notes** artifact to see what's in it.
3. Open the run, choose **Review**, then **Approve**. The same file goes to Production.
4. In both deploy logs, "Check it's the exact file that was built" should show the same checksum.

**To roll back:** open the last good run and rerun its Production stage. That puts back the file it built then. It works only while Azure DevOps still keeps that run.

## Fix a blocked secret
1. **Replace it first**, where it was made, and turn off the old one. Treat it as stolen, even on a private branch.
2. Put the new one in Key Vault or a secret pipeline variable.
3. Take it out of the branch's history. Deleting the line isn't enough, because the scan reads every commit. This squashes your branch into one clean commit:
   ```bash
   git fetch origin
   git reset --soft $(git merge-base origin/main HEAD)
   # delete the secret from the file, then:
   git add -A && git commit -m "Describe your change"
   ./scripts/secret-scan.sh && git push --force-with-lease
   ```
   If it's already in `main`, don't rewrite history alone. Replace the secret, tell the team, and log an exception.

## Fix a blocked package
1. Open the link in the log to see which version fixes it.
2. `dotnet add src/TsmDemoPortal package NAME`
3. `python3 scripts/dependency-check.py && dotnet test`
4. Commit the `.csproj` and each `packages.lock.json` that changed.

## Log a security exception
Only for a false alarm, or a risk the team accepts for now. It goes in a pull request, so somebody else approves it and there's a record.

- **Package:** add it to `security-exceptions.json`. It stops working after the expiry date, so use 30 days or less.
  ```json
  { "advisory": "https://github.com/advisories/GHSA-...", "reason": "Why it's safe for now", "owner": "Who will fix it", "expires": "2027-01-31" }
  ```
- **Secret:** copy the `Fingerprint` from the log into a file called `.gitleaksignore`, with a `#` comment above it saying why and who approved it.

## Keep Test and Production sign-in in sync
1. Changing a redirect URI, logout URI, scope or claim? Change `appsettings.Test.json` **and** `appsettings.Production.json` in the same pull request.
2. Run `python3 scripts/auth-parity-check.py`. The pipeline runs it too.
3. Make the same change in both Entra app registrations. The check reads the files, not Entra.
4. Never put real IDs or secrets in the files. They belong in each environment's settings.
