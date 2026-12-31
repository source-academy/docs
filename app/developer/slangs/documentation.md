# Language documentation

What to write about a language, how to publish it, and how the frontend finds it. Checked against `language-directory`, the frontend and the documentation workflows of `py-slang`, `js-slang`, `scm-slang` and `ocaml-slang` on 31 December 2026.

## What to write

| Document                                     | For                                                                                |
| -------------------------------------------- | ---------------------------------------------------------------------------------- |
| A specification                              | Saying exactly what the language is: syntax, meaning, what is left out             |
| A reference of the library, a page a variant | Learners, while they program                                                       |
| The editor shortcuts                         | Learners, if the language declares [editor commands](../declaring-editor-commands) |
| The README and `docs/` of the repository     | Developers of the language                                                         |

The first three are published from your repository. Keep them there: this site only links them (see [Writing documentation](../writing-documentation)).

## One source for the library

Write the documentation of each library function once, and generate both the reference pages and the `docHTML` of [completion and hover](./editor-support) from it, so that they cannot disagree. `py-slang` and `js-slang` write it as JSDoc comments on stubs in `docs/lib`, make the pages with JSDoc (`scripts/jsdoc.sh`, `scripts/docs.mjs`) and the completion data with `scripts/autocomplete.sh` or `scripts/autocomplete.mjs`.

## Publishing

The pages are published at `https://docs.sourceacademy.org/<language>/`. A workflow in your repository builds them and pushes them into a folder of the [`docs.sourceacademy.org`](https://github.com/source-academy/docs.sourceacademy.org) repository:

```yaml
- uses: peaceiris/actions-gh-pages@v4
  with:
    deploy_key: ${{ secrets.DOCS_DEPLOY_SSH_KEY }}
    publish_dir: docs/mylanguage
    external_repository: source-academy/docs.sourceacademy.org
    publish_branch: main
    destination_dir: mylanguage
    # without this, the deployment removes what other repositories published
    keep_files: true
```

The deploy key needs to be set up by an owner of the organisation. Because `keep_files` keeps everything, a page that you rename or remove stays online under its old name.

For a new folder, also change this repository:

- add the folder to the excluded paths in `lychee.toml`,
- add the language to the **Languages** menu in `.vitepress/config.ts` and to [Languages and tools](../languages-and-tools).

## Linking it from the frontend

These fields of your [directory entry](./publishing#the-directory-entry) connect the documentation:

| Field                       | Effect                                                                                  |
| --------------------------- | --------------------------------------------------------------------------------------- |
| `documentation.languageUrl` | Shows a **Documentation** tab, with this page in a frame                                |
| `documentation.modulesUrl`  | Adds the modules documentation to that tab; leave it out if the language has no modules |
| `specificationUrl`          | A link to the document that defines the language                                        |
| `welcome`                   | Markdown shown when the language, or an evaluator, is selected                          |

The welcome text is the first thing that a learner reads. Say which language this is, link the textbook and the documentation, give the keys of your editor commands, and say what is unusual (no REPL input, no `printf`, experimental).

## Documentation of a name

An editor command can answer `openDocumentation` with a name. The frontend then opens `<languageUrl>global.html#<name>`, so end `languageUrl` with `/` and have an entry with that anchor for each name. JSDoc's pages have this layout.
