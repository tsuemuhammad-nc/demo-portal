# Demo script, about 4 minutes

## Before the call
- [ ] The pipeline has run on `main` and is **waiting for approval** at Production. Don't approve it yet.
- [ ] An older run is fully green, as a backup.
- [ ] The pull request from `demo/blocked-pr` is open, and its check has already failed.
- [ ] A terminal is open in the repo, with large text.
- [ ] Nothing private is showing: other tabs, notifications, bookmarks.

## Opening, 20 seconds
> "I built a small version of your setup around three problems: sign-in that breaks between Test and Production, builds that aren't the same in each, and security checks people can miss. I'll show you each one."

## Tab 1: the blocked pull request, 75 seconds
**Show** the pull request with its failed check.
> "Nobody can push straight to main. It takes a review, a linked work item and a passing build. This one tried to add a client secret and an outdated package."

**Open** the failed run, then *Gate: secrets*.
> "The secret scan caught it. The log hides the secret, and tells the developer what to do in plain English. Replace it first, because deleting the line isn't enough."

**Click** *Gate: vulnerable packages*.
> "The other gates still ran, so they see every problem at once instead of one per attempt. The sign-in check caught the secret in the settings file too."

**Show** `azure-pipelines.yml` at the GHAzDO comments.
> "These gates are free and work today. GitHub Advanced Security is already written in here. Once licensing is confirmed, we turn it on and uncomment three tasks."

## Tab 2: build once, deploy many, 75 seconds
**Show** the run that's waiting for approval.
> "It built once. Test and Production use the same short template, and it never compiles anything."

**Open** the Test log at *Check it's the exact file that was built*.
> "This is the file's checksum. Production checks the same one, so what you tested is what ships."

**Open** the release-notes artifact.
> "It lists every commit and pull request since the last production release. Nobody writes it by hand."

**Approve** Production.
> "A person decides when it goes live, and Azure DevOps records who and when. For this demo the build agent stands in for the server. With your subscription, that one step becomes an App Service deployment."

## Tab 3: sign-in and handoff, 60 seconds
**Run** `python3 scripts/auth-parity-check.py`
> "This compares Test and Production sign-in: redirect addresses, scopes, claims and client IDs. They match."

**Run** `python3 scripts/auth-parity-check.py --prod demo/config-drift-example.json`
> "Here's one that drifted. Production is using Test's client ID and redirect address, and a scope is missing. Users would have found that. Now the pipeline does. There are no real IDs or secrets in these files."

**Show** `RUNBOOK.md`.
> "And this is one page your team keeps: how to release, how to fix a blocked build, and how to record an exception."

## Close, 10 seconds
> "It's small on purpose, so your team can read all of it and own it. Which of these hurts most right now?"

## Optional Tab 4: public GitHub copy, 30 seconds
**Show** the CodeQL run under Actions, then the Security tab.
> "This is the same scanning engine, running live on a public copy."

A clean app may have no CodeQL alerts. Say so if asked: that's the result you want.

## If they ask
- **"Is sign-in live?"** "The code is real, but there's no tenant connected. I'd connect yours with four settings."
- **"Can the check see changes made in Entra?"** "Not yet. It compares the files. Reading the app registrations through Microsoft Graph would be the next step."
- **"What if there's no fix for a package?"** "You log an exception with an owner and an end date. When it expires, the build blocks again."
- **If the pipeline is slow or down:** use the older green run, and run the scripts in the terminal.
