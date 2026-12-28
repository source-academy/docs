# Organisation health scan

A monthly, read-only scan of the `source-academy` organisation ([docs#66](https://github.com/source-academy/docs/issues/66)). It writes **one issue**,
[Organisation health](https://github.com/source-academy/docs/issues/75), edited in place: a table of checks, the repositories that fail each, and what changed
since the last scan. Every month the issue is assigned to the duty holder and gets a short comment that @-mentions them (what is newly
failing, what is fixed, or "nothing changed"), even in a quiet month. Email delivery depends on their notification settings.

## The checks

| check            | fails when                                                     |
| ---------------- | -------------------------------------------------------------- |
| `licence`        | the repository has no licence                                  |
| `readme`         | no README                                                      |
| `protection`     | the default branch has no branch protection and no ruleset     |
| `alerts`         | there are open high or critical Dependabot alerts              |
| `scanning`       | code scanning is not set up                                    |
| `stale-prs`      | open pull requests older than six months                       |
| `stale-branches` | a non-default branch tip is older than six months              |
| `ci`             | an active workflow’s latest eligible default-branch run failed |
| `branches`       | more than 30 branches                                          |
| `inactive`       | no commit on the default branch for over a year                |
| `empty`          | the repository has no commits (nothing to check on a branch)   |
| `cache`          | the Actions cache is above 80% of its limit (10 GB by default) |
| `links`          | the README has a dead link (404, 410, or a host that is gone)  |

For branches and pull requests, six months means more than 180 days in UTC. Pull requests are dated by
creation, branches by the tip commit's committer date. Protected branches count too; the default
branch is checked separately for inactivity. Empty repositories have no branch or CI result.

The `ci` check uses the latest default-branch run of each active GitHub Actions workflow across
`push`, `schedule` and `workflow_dispatch`. File-backed workflows must still exist on the default
branch. Pull request runs and GitHub's built-in Dependabot update workflow do not count; an ordinary
workflow triggered by a bot does. For the report workflow itself, only scheduled runs count, excluding
the current run: a successful manual preview cannot hide a failed scheduled run. A success in one
workflow cannot mask a failure in another.

A completed failure, timeout, required action, startup failure or stale run counts as failing. Only
success is a pass. A missing, pending, cancelled, skipped or neutral result is **Not checked**;
known failures still appear. An inconclusive result cannot clear a last-known failure. This check
does not cover external CI providers or branch protection requirements.

The `cache` check needs the App's **Actions: read** permission, which the App has (granted on 27 November 2026) and the token step of `.github/workflows/org-health.yml` requests. It compares the size of a repository's Actions cache with its limit: the configured limit where GitHub reports one (a paid plan can raise it), else the default of 10 GB. If the App cannot read a repository's cache usage for lack of permission, the scan skips that repository's cache check, says so in the report, keeps its **last known result** (so nothing reads as fixed), and carries on. When you grant a new permission to the App, grant it first and request it in the workflow second: the token action asks for exactly the permissions it lists, and GitHub refuses a token that asks for one the App lacks, which would fail the whole scan. The default-branch CI check uses the same permission.

The `links` check reads each repository's README and checks absolute HTTP(S) links in it (placeholders such as `localhost` and `example.com` are skipped, and so is everything in a fenced code block (also one that is never closed), in an indented code block, between backticks or in an HTML comment: an example or a command is not a link that a reader follows; an indented block is recognised only outside lists, since there such lines continue an item). Requests go directly to public addresses on standard web ports, without credentials or proxies; each redirect is checked too. A link is **dead** only on a definite sign: the answer 404 or 410, or a host that does not exist (the name is not found; a resolver that is merely unavailable does not count), on two tries. A site that refuses automated clients (403, 429), a timeout, a TLS error or a server error is **not** reported: the network is noisy, and a link that is really gone is found by a later scan. (This differs on purpose from the calls to GitHub, whose failure stops the scan.) The report lists README source lines under "Dead links in READMEs", not the URLs, which may identify private resources; the table and the baseline count only repositories. It checks the README only, not the other Markdown files of a repository, and not the links inside a repository's own files. The docs repository's own pages are checked on every pull request by `.github/workflows/links.yml`.

The checks and thresholds are at the top of `scan.py`. Keep the list short:
a report that has to be read has few checks.

## Run it

```sh
python3 tools/org-health/scan.py --dry-run   # prints the report; writes nothing
```

It uses your `gh` login, or `READ_TOKEN` if set. You need Python 3.11 or newer and a GitHub CLI with
`gh api --paginate --slurp`. A login that cannot read security alerts cannot produce a complete report.
Pull requests run the unit tests and syntax check, **with no secret**: a pull request's own code must never run with the App's
token. To try a change against the real organisation, run `--dry-run` on your machine. Scheduled runs (the first of
each month at 02:00 UTC) and manual runs on the default branch run the scan. Publication runs are
serialized; a manual run with _dry_run_ ticked only prints the report (to the log and job summary) and
has no issue write permission.

To test the parts that decide what counts as healthy: `python3 -m unittest discover tools/org-health`.

A failing API call is never counted as healthy: an expected absence (a feature that is off for a repository) is told
apart from a real failure, which **stops the scan before it writes anything**. Only rate limits and
transient failures are retried. A failed run is the alarm; GitHub can email failed-workflow notifications.

The scan reads the baseline from the tracking issue. It does not create a replacement if the issue
or its state marker is missing. A newly added check is a first measurement, not a new failure.
The report names the repositories with new, fixed, changed, exempted or no longer applicable findings.
It confirms the duty holder as sole assignee, posts the monthly mention, then updates the issue and
its baseline. These writes are not atomic: if a write fails or its response is lost, inspect the
issue before retrying. An assignment or comment may already be visible.

Only **public, active** repositories are scanned and named: the report goes to a public repository (an issue and a
job summary), so a private or internal repository is never scanned. Public forks are included; archived repositories are
left out too. The inventory is checked again before publication. Only names still in scope can appear
from a previous report or the exceptions file.

## Exceptions

A repository that fails a check on purpose goes in [`health-exceptions.toml`](health-exceptions.toml), with a reason
and an **expiry date**. The scan stops reporting it; when the date passes, the check applies again and the report
says so. Duplicate repository/check pairs, unknown checks, blank reasons and invalid dates stop the scan.
An exception is a decision that is reviewed, not a way to hide a problem.

## Who looks at it

The duty holder reads the issue once a month (about ten minutes) and does nothing when it is quiet.
**Duty holder: @martin-henz** (since 27 November 2026). To hand over, follow [Keeping the organisation healthy](https://docs.sourceacademy.org/developer/keeping-the-organisation-healthy#duty-holder). App ownership is separate.

## The GitHub App

The scan reads other repositories with a short-lived token from the GitHub App **source-academy-health**
(owned by the `source-academy` organisation; App ID 5949427). The App is **read-only** everywhere: administration
(to read branch protection), contents, issues, pull requests, code scanning alerts, Dependabot alerts, metadata
and Actions (for workflow results and cache usage).
It never writes: the report issue is written with the workflow's own `GITHUB_TOKEN`.

- **Owner:** the organisation owners (currently @martin-henz).
- **Secrets:** `APP_PRIVATE_KEY` (secret) and the variable `APP_CLIENT_ID` of this repository.
- **Who can use the secret:** anyone with write access to this repository can use its Actions secrets, for example
  through a workflow on a branch of their own. The App is read-only and its token lives for an hour, but it reads every
  repository's security alerts. When the key is next rotated, store it as a secret of an _environment_ (say `org-health`)
  that only the default branch may use (environment settings, _Deployment branches_), and set `environment: org-health`
  on the `scan` and `preview` jobs.
- **Rotate the key** (once a year, or when someone with access leaves): organisation settings, _Developer settings_,
  _GitHub Apps_, `source-academy-health`, _Credentials_, _Generate a private key_. Store it with
  `gh secret set APP_PRIVATE_KEY --repo source-academy/docs < the-file.pem`, delete the file, then delete the
  old key on the same page. Never paste a key into an issue, a chat or a commit.
