# Writing documentation

Where a new page goes, and the conventions for pages on this site.

## Where a page goes

**What changes with the code stays with the code; what belongs to the whole system is here.**

| The page is about                                             | It goes in                                                                                |
| ------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| Working on one repository: setup, build, tests, its internals | The `docs/` folder or the README of that repository                                       |
| A language, library or tool: its reference and specification  | Its repository, which publishes it; [Languages and tools](./languages-and-tools) links it |
| How the repositories fit together                             | [Architecture](./architecture/)                                                           |
| Contributing to or maintaining any repository                 | [Developers](./)                                                                          |
| Teaching with Source Academy                                  | [Educators](../educator/)                                                                 |
| Learning with Source Academy                                  | [Learners](../learner/)                                                                   |
| A design that spans several repositories                      | `plans/` in this repository: see [Design documents](./design-documents)                   |

Do not copy a page from one place to the other: link to it.

## The sections

- **Developers** (`app/developer/`): for people who build and maintain Source Academy. The architecture pages are in `app/developer/architecture/`.
- **Educators** (`app/educator/`): for people who run a course.
- **Learners** (`app/learner/`): for people who take one, or who use the Playground.

Each section has an `index.md` that lists its pages with a sentence on each.

The language documentation (`/javascript`, `/python`, `/scheme`, `/ocaml`) and the library documentation (`/torch`) are published into this site by their own repositories. Where a language has sublanguages (§1 to §4), each has its own pages there.

## Conventions

- A file is named in lower case with hyphens, such as `keyboard-shortcuts.md`.
- A page starts with a `#` title and a sentence saying what it covers. The folder says who it is for.
- Describe how things work now. History belongs in commit messages and issues.
- A page that describes code says which files it was checked against and when, so that a maintainer can tell what to update.
- Link to a page in another repository with a plain link to its default branch.
- A diagram is an inline SVG that uses the theme's colors (see the [architecture overview](./architecture/)), so that it reads in light and dark mode. A screenshot is an image file.

## Adding a page

1. Write the page under `app/`.
2. Add it to the sidebar in `.vitepress/config.ts` and to the `index.md` of its section.
3. Run `yarn format`, `yarn build` and `yarn lint:spell`.
