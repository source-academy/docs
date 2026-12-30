# Instructions for AI agents

## Commands

Use the scripts in `package.json`. The repository uses Yarn 4 (`corepack enable`), VitePress and Node 24 (`.node-version`).

- Build: `yarn build` (passes); preview with `yarn dev`. CI builds the site and deploys it on a push to the default branch (`deploy.yml`).
- Format: `yarn format`; Prettier checks the whole repository, so format the Markdown you add (bullets are `-`).
- Spelling: `yarn lint:spell` (cspell, configured in `cspell.config.js`). Add a word to the configuration only if it is not an error.
- Links: `links.yml` builds the site and runs lychee (`lychee.toml`) on every pull request and every Monday. The folders that other repositories publish into this site (`/backend`, `/javascript`, `/ocaml`, `/python`, `/scheme`, `/torch`) are not in the build, so links to them are excluded in `lychee.toml`; add a new one there.
- The pages are Markdown under `app/` (`app/developer` is `/developer/`, and so on); the navigation is in `.vitepress/config.ts`. `app/developer/writing-documentation.md` says where a new page goes.
- `tools/org-health` is the monthly organisation scan (`org-health.yml`).
- How to work on one repository's code is documented in that repository's `docs/` folder. This site is for how the repositories fit together and for readers outside any one of them: contributors to any repository, educators and learners.
- Other repositories publish their documentation into folders of the `docs.sourceacademy.org` repository, not into this one: do not put their pages here.

- Names: say "Source Academy" for the system, and "the backend" and "the frontend" for its parts; "Cadet" is a version and a name in code (`app/learner/versions-and-names.md`).

## Comments

- Write no comment by default. Add one only to say why: a constraint, a non-obvious decision, a workaround, an invariant, or a trap.
- Never say what the code already says. Never tell history: no issue or pull request numbers (a TODO is the exception, below), review findings, "used to" or "previously". That belongs in the commit message and the pull request.
- No commented-out code. Delete it; git remembers.
- A TODO links an issue: `TODO(#123): ...`. This is the one place for an issue number in a comment, because the link is what keeps the TODO from rotting.
- When you change or delete code, fix or delete the comments about it.
- Leave alone when cleaning up comments: `c-viz/` and `ctowasm/external/wabt/` (submodules, owned by other repositories)
- This repository is documentation: the writing rules for comments apply to the code in `.vitepress/` and `tools/`, not to the pages.
- Leave alone when cleaning up comments: `app/` (the pages) when you clean up comments
- To clean up existing comments, follow the guide <https://docs.sourceacademy.org/developer/comment-cleanup> (source: `app/developer/comment-cleanup.md` in the `docs` repository).
