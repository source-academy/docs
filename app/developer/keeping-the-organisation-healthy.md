# Keeping the organisation healthy

A clean-up does not last by itself. The principle is: prevent first, detect second, automate the nagging, and keep a light rhythm. Tools find things; the rhythm on this page makes someone act on them.

## Duty holder

**[@martin-henz](https://github.com/martin-henz)**, since 27 November 2026. Once there is a team, the duty rotates each semester.

To hand over, change the name in these places:

- this page;
- the [contributing guide](./contributing);
- the [README of the organisation scan](https://github.com/source-academy/docs/blob/main/tools/org-health/README.md#who-looks-at-it);
- `DUTY_HOLDER` in [`scan.py`](https://github.com/source-academy/docs/blob/main/tools/org-health/scan.py), which decides who the report is assigned to.

## Every month: ten minutes

The scan runs on the first of each month, and assigns the [Organisation health](https://github.com/source-academy/docs/issues/75) issue to the duty holder.

1. Read what is new since the last scan.
2. Fix each new finding, or, if the repository fails the check on purpose, add an [exception](https://github.com/source-academy/docs/blob/main/tools/org-health/health-exceptions.toml) with a reason and an expiry date.

In a quiet month there is nothing to do.

## Every semester: before the student projects start

- [ ] Run the scan: **Run workflow** on [Organisation health](https://github.com/source-academy/docs/actions/workflows/org-health.yml).
- [ ] Clear the failing checks in the report: fix each one, or add an exception.
- [ ] Review the [exceptions](https://github.com/source-academy/docs/blob/main/tools/org-health/health-exceptions.toml) that expire before the semester ends: renew them with a current reason, or delete them.
- [ ] Merge or close the grouped dependency updates, and look at the major updates that wait on each repository's Dependency Dashboard issue.
- [ ] Check that the default branch of every active repository is green.
- [ ] Update the [versions page](../learner/versions-and-names).
- [ ] Update the [contributors page](https://sourceacademy.org/contributors). The list of people comes from GitHub; the versions and the leadership are written by hand in [`ContributorsDetails.tsx`](https://github.com/source-academy/frontend/blob/main/src/pages/contributors/subcomponents/ContributorsDetails.tsx).

To keep a record of a run, copy the checklist into an issue in the `docs` repository.

## Where the tools are

| Tool                                                                                            | What it does                                                                                                                 |
| ----------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| [Organisation scan](https://github.com/source-academy/docs/tree/main/tools/org-health)          | Checks every public, active repository each month and keeps one report up to date.                                           |
| [Shared Renovate preset](https://github.com/source-academy/.github/blob/main/default.json)      | Groups the minor and patch updates of a repository into one pull request each week. Dependabot is kept for security updates. |
| [Repository baseline](https://github.com/source-academy/.github#checklist-for-a-new-repository) | The settings and branch protection of a new repository.                                                                      |
| [Link check](https://github.com/source-academy/docs/blob/main/.github/workflows/links.yml)      | Checks the links of this site on every pull request and every week.                                                          |
