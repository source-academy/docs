# Testing and releasing a language

How to try an evaluator in the frontend, deploy it, add it to the language directory, and have it grade. Checked against `language-directory`, the frontend and the grader on 31 December 2026.

## Try it in the frontend

The frontend finds evaluators only through the language directory, so point it at a copy of yours.

1. Build your evaluator and serve the folder with CORS allowed, for example `npx http-server dist -p 8123 -c-1 --cors`.
2. In a clone of [`language-directory`](https://github.com/source-academy/language-directory), add [your entry](#the-directory-entry) with `path: "http://localhost:8123/index.js"`.
3. Run `yarn start` there. It serves `http://localhost:8125/directory.json`.
4. In the frontend, set the feature flag `directory.language.url` to that address, as the directory's [Local testing](https://github.com/source-academy/language-directory#local-testing) describes.

After a rebuild, reload the page. Messages that your evaluator writes to the console appear in the browser's developer tools.

## Deploy the evaluator

Publish the built files on your repository's GitHub Pages, from a workflow that runs on a push to the default branch: check out, install, test, build, `actions/upload-pages-artifact`, `actions/deploy-pages`. [`java-slang`'s workflow](https://github.com/source-academy/java-slang/blob/main/.github/workflows/build-deploy.yml) is a short example.

The frontend reads your evaluator at run time, so **a merge to your default branch reaches all learners at once**. Run the tests in the workflow before the deployment.

## The directory entry

A language is defined in `language-directory` under `src/languages`, and listed in `src/languages.ts`:

```ts
export const myLanguage: ILanguageDefinition = {
  id: "mylanguage",
  name: "My Language",
  editorConfig: { aceMode: "python" },
  documentation: {
    languageUrl: "https://docs.sourceacademy.org/mylanguage/",
  },
  evaluators: [
    {
      id: "mylanguageDefault",
      name: "Default",
      path: "https://source-academy.github.io/mylanguage-slang/index.js",
      capabilities: [],
    },
  ],
  defaultFileExtension: "my",
  foldersEnabled: false,
  defaultProgram: "# Type your program in here!\n",
  welcome: "You have chosen **My Language**.",
};
```

- **Ids are permanent.** Saved programs, share links, course configurations and grading questions name them.
- The first evaluator is the default.
- An evaluator that serves a tool names it with `plugin`; it is left out of the evaluator menu and selected when the learner opens the tool's tab.
- Set `foldersEnabled: false` unless programs can import local files.
- `textbook` and `roomScript` (for the game) are optional. All fields are documented in [`src/types`](https://github.com/source-academy/language-directory/tree/main/src/types).

The frontend also has a copy of the directory built in, at a version pinned in its `package.json`; the published file is read at run time. A course that has [chosen its languages](../architecture/course-languages) does not offer a new one until an administrator adds it.

## Grading

The [grader](../architecture/grader) runs test cases in evaluators that it keeps copies of. A new language is not graded until it is added there:

- The evaluator runs under Node in a worker thread. It has no `self`, so give `initialise` a link made from `parentPort`, as [`ocaml-slang`](https://github.com/source-academy/ocaml-slang/blob/main/src/conductor/initialise.ts) does, or follow how the grader's manifest loads the other languages. Skip editor plugins there.
- A test case's expected answer is compared with the last line that the program prints (or, for JavaScript, with the value of the last expression), so make the printed form of values stable.
- Vendor the evaluator with `scripts/vendor-evaluator.sh` ([README](https://github.com/source-academy/grader#readme)), and again after each fix that grading needs.

## Before you announce it

- [ ] The [evaluator's checklist](./evaluator#checklist) holds on the deployed bundle.
- [ ] Highlighting is right before and after the first run.
- [ ] The welcome text and the documentation tab point to pages that exist.
- [ ] The repository has the protections and security settings of the [others](../contributing#for-maintainers-a-new-repository).
- [ ] The language is listed on [Languages and tools](../languages-and-tools) and [Evaluators](../architecture/evaluators).
