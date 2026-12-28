# TSM Demo Portal

A small .NET 10 web app and Azure DevOps pipeline that show three things:

| Problem | What solves it here |
|---|---|
| Sign-in works in Test but breaks in Production | `scripts/auth-parity-check.py` compares the two setups and fails the build if they've drifted |
| Production gets a different build than the one tested | One build, one checksum. The same file goes to Test, then to Production after an approval |
| Secrets and vulnerable packages slip through | Free security gates that block the merge and say how to fix it |

Presenting it: [DEMO.md](DEMO.md). Day-to-day use: [RUNBOOK.md](RUNBOOK.md).

**What's simulated:** there's no Azure subscription or Entra tenant behind this. "Deploying" starts the real artifact on the build agent, in Test or Production mode, and checks which build answers. The sign-in code is real, but nobody can sign in until you add a tenant.

## Run it on your computer
You need the .NET 10 SDK, Python 3 and Git. On Windows, run the `.sh` scripts in WSL.
```bash
dotnet dev-certs https --trust              # once per computer
dotnet run --project src/TsmDemoPortal      # https://localhost:7180
dotnet test
python3 scripts/auth-parity-check.py
python3 scripts/auth-parity-check.py --prod demo/config-drift-example.json    # should fail
./scripts/secret-scan.sh
python3 scripts/dependency-check.py
```

## Set it up in Azure DevOps
**Do these in order.** Azure DevOps creates a missing Environment by itself with no approval on it, so step 2 has to come before the first run.

1. **Push the code**, open a pull request into `main`, and complete it.
   ```bash
   git push -u origin feature/demo-portal
   ```
2. **Create the Environments.** Pipelines > Environments > New environment, with Resource set to None. Make `TSM Development` (the Test stage uses it) and `TSM Production`, spelled exactly that way.
   On `TSM Production`: Approvals and checks > Approvals > add yourself. If you're demoing alone, allow approvers to approve their own runs. A real team should turn that off.
3. **Create the pipeline.** Pipelines > New pipeline > Azure Repos Git > `tsm-demo-portal` > Existing Azure Pipelines YAML file > `/azure-pipelines.yml`. Run it on `main`, and choose Permit if it asks to use an Environment.
4. **Turn on the branch policies** below.

If the run says there's no hosted parallelism, the organization has no free build agent yet. Microsoft's free one needs a linked Azure subscription, so sort this out well before a demo.

### Branch policies for `main`
Project settings > Repositories > `tsm-demo-portal` > Policies > Branch policies > `main`

- [ ] **Require a minimum number of reviewers:** 1. Alone, also tick "Allow requestors to approve their own changes"
- [ ] **Reset votes when there are new changes**
- [ ] **Check for linked work items:** Required
- [ ] **Build validation:** add this pipeline, Trigger Automatic, Policy requirement Required. Azure Repos ignores `pr:` in YAML, so this is what runs the gates on pull requests
- [ ] **No direct pushes:** any required policy already blocks them. Under Security, also check that nobody has "Bypass policies when pushing" or "Bypass policies when completing pull requests"

## See it pass, then see it blocked
- **Green:** run the pipeline on `main`. It builds, deploys to Test, then waits for you to approve Production.
- **Red:** make a branch with a fake secret and a vulnerable package, push it, and open a pull request into `main`.
  ```bash
  git switch main && git pull
  ./demo/make-blocked-branch.sh
  git push -u origin demo/blocked-pr
  ```
  Never merge it. The fake secret is random and opens nothing.

## The gates
| Gate | Tool | Cost |
|---|---|---|
| Secrets | gitleaks | Free |
| Vulnerable packages | `dotnet list package --vulnerable` | Free |
| Test and Production sign-in match | `scripts/auth-parity-check.py` | Free |
| Packages, settings and secrets again | Trivy. Off unless you tick it when you run the pipeline | Free |
| CodeQL and dependency alerts in Azure DevOps | GitHub Advanced Security for Azure DevOps. Commented out in `azure-pipelines.yml`, ready to turn on | Paid |

## Connect a real tenant
Nothing real goes in the JSON files. Set these as environment variables, or in the web app's settings: `AzureAd__Instance`, `AzureAd__Domain`, `AzureAd__TenantId`, `AzureAd__ClientId`. Outside Development, the app won't start without them. Older Azure AD B2C tenants also need their policy names (`SignUpSignInPolicyId`).

**What the parity check can't see:** it compares these files, not Entra itself. If someone changes a redirect URI in the Entra portal, update the file too.

## Practice on GitHub
CodeQL, secret scanning and push protection are free here only while the repo is **public**, so everything in it can be seen by anyone.

- **CodeQL:** `.github/workflows/codeql.yml` runs on each push to `main`, each pull request, and every Monday. Results are under Security. Leave GitHub's "default setup" for CodeQL off, because it conflicts with this file.
- **Security gates:** `.github/workflows/security-gates.yml` runs the same three gates as the Azure pipeline. A rule on `main` blocks merging unless they and CodeQL pass.
- **Push protection:** run `./demo/make-blocked-branch.sh`, then `git push -u origin demo/blocked-pr`. GitHub uses its own rules, so it may or may not stop this fake.
