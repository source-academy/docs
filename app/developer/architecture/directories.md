# Directories

Three static JSON files tell the frontend what exists: the **language directory**, the **plugin directory** and the **modules directory**. All three are published on GitHub Pages and read by the browser at run time, so that adding a language, a tool or a module does not mean changing the frontend. Checked against the repositories and the published files on 30 December 2026.

## Language directory

[`language-directory`](https://github.com/source-academy/language-directory); published at <https://source-academy.github.io/language-directory/directory.json>.

- A **language definition** (`ILanguageDefinition`) has an id, a name, the evaluators that can run it, and optional settings: an editor configuration, a `textbook` (its label, route, base URL, cover image, and the `chapters` of the book that are written in this language, so that a snippet in a chapter runs in the right language), and `documentation` (the language's own documentation URL and its modules documentation URL, which make the frontend show a Documentation tab).
- An **evaluator definition** (`IEvaluatorDefinition`) has an id, a name, the URL of the evaluator's entry file, its capabilities, and optionally a `plugin`: an id in the plugin directory whose tab presents what the evaluator computes. The host hides such an evaluator from the evaluator dropdown and selects it when the user opens that plugin's tab. This is how the Stepper, the E-Stepper and the CSE machine are offered: as evaluators of the same language that name a plugin.
- Today it has 18 languages: Python §1, §2, §3, §4, §4 Typed and full Python; JavaScript §1 to §4; Scheme §1 to §4 and full Scheme; Java; OCaml; C. Python has several evaluators per language (compiled to JavaScript, a virtual machine, WebAssembly, CPython through Pyodide, and one for each tool). The evaluator URLs point to the GitHub Pages sites of the evaluator repositories (see [Evaluators](./evaluators)).
- To add a language, add its definition to `src/languages.ts`.

## Plugin directory

The plugins are in [`language-directory`](https://github.com/source-academy/language-directory), next to the languages, because the two refer to each other: an evaluator names a plugin by its id. Until December 2026 they were in a repository of their own, `plugin-directory`, which is now archived.

- A **plugin definition** (`IPluginDefinition`) has an id, a name, an optional description, an optional `tab`, and `resolutions`. The `tab` gives the tab's id, label and icon, and whether the tab hides the host's REPL (`hidesRepl`) or keeps the side content from being resized (`resizable`), so that the host can show a placeholder and know how the tab behaves before the plugin loads. `resolutions` maps the kind of environment (web, runner, module) to the URL of the plugin's entry file; a plugin meant for the frontend's API has a web resolution, and one meant for Conductor's module API a module resolution.
- Today it has four plugins: `stepper`, `e-stepper`, `data-visualizer` and `cse-machine`. To add one, add its definition to `src/plugins.ts` of `language-directory`; its test fails if an evaluator names a plugin that is not there, or if ids are not unique.
- **Two files are published, and the frontend reads the second.** `language-directory` publishes `https://source-academy.github.io/language-directory/plugins.json` (the definitions as written there), and the `plugins` repository publishes `https://source-academy.github.io/plugins/directory.json`, which that repository builds from its own packages (the ids, descriptions and the paths of the bundles that it deploys), taking the `tab` of each plugin from the definitions in `language-directory`. The frontend's default for `directory.plugin.url` is the second. The source of truth for a plugin's tab, and for which ids an evaluator may name, is `language-directory`; `plugins` takes the tabs from the tagged package. The old files of `plugin-directory` on GitHub Pages stay as they were at the last deployment, and nothing reads them.

## Modules directory

[`modules`](https://github.com/source-academy/modules) publishes `https://source-academy.github.io/modules/modules.json`, the list of the default modules (`rune`, `plotly`, `curve`, `midi`, `repl`, `robot_simulation`, ...). A program's `import` is resolved against it; see [Plugins and modules](./plugins-and-modules).

## Using a directory

The frontend bundles a copy of the language and plugin directories at a pinned tag (`@sourceacademy/language-directory` in its `package.json`, one dependency for both) and reads the published files at run time. The directory can be imported as a package (bundled at build time, with the caution to pin a commit or tag; the plugins alone from `language-directory/dist/plugins.js`, which loads no language data), fetched as JSON at run time (`directory.json` for the languages, `plugins.json` for the plugins), or imported from its `index.js` as an external dependency. The README of `language-directory` describes the ways and how to test a change locally (`yarn start`, then set the feature flag to the local URL).

The directories say what exists. What the users of a course can choose out of them is set per course: see [Course languages](./course-languages).
