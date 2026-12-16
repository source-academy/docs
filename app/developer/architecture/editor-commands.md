# Editor commands (proposal)

**Status: a proposal. Nothing here is built.** It makes the keyboard shortcuts of the editor that depend on the language a feature of the language: the language declares them, implements them and documents them. Written on 16 December 2026 from the code of the `frontend`, `plugins` and `js-slang` repositories and from running the Playground in Chrome.

**Scope: the editor's shortcuts only.** The REPL's keys, and the shortcuts that a tool shows in its own tab (the Stepper lists its own, which work while its tab has the focus), are not covered.

## Today

Five shortcuts are bound in the editor. [`EditorHotkeys.ts`](https://github.com/source-academy/frontend/blob/main/src/commons/editor/EditorHotkeys.ts) of the frontend lists them: run, share, and three that look at the name under the cursor (bring to its declaration, modify all its occurrences, highlight its scope).

Run and share do not depend on the language. The other three do, and they are implemented in the frontend in three hooks (`UseNavigation`, `UseRefactor`, `UseHighlighting`). Each hook asks the selected evaluator one question through the analysis protocol of the autocomplete plugin ([`analysis.ts`](https://github.com/source-academy/plugins/blob/main/src/common/autocomplete/src/analysis.ts) in `plugins`): `occurrences`, `definition` or `scope`. An evaluator says which of the three it answers (`AnalysisCapabilities`), and js-slang answers them (`src/conductor/plugins/autocomplete/analysis`). When the selected evaluator answers none, each hook returns at once.

What a learner sees, checked in the Playground on 16 December 2026 by running the three commands:

| Language and evaluator                              | Bring                    | Modify                  | Highlight scope |
| --------------------------------------------------- | ------------------------ | ----------------------- | --------------- |
| Python §1: py2js, PVML, WASM, CPython               | nothing                  | nothing                 | nothing         |
| JavaScript §1, the default evaluator                | moves to the declaration | selects the occurrences | marks the scope |
| JavaScript §1, the stepper (opened through its tab) | moves to the declaration | selects the occurrences | not tried       |

Three things are wrong with this:

- **The keys are fixed in the frontend,** although only some languages have anything to do with them. A key that does nothing is also taken from the editor: the editor handles it, so Ace's own meaning of the key and the browser's are lost.
- **The frontend knows what the commands mean.** A language that wants a different command, such as one that explains the error at the cursor, has to change the frontend.
- **The documentation is separate from the code.** The shortcuts were described on a wiki page that listed one that did not exist (type information), and it did not say that the three only work for some languages.

## The proposal in one paragraph

The evaluator tells the host which editor commands it offers. The host binds exactly those, and when one is used, sends the evaluator the code and the cursor. The evaluator answers with **effects**, which are data: move the cursor, select ranges, highlight ranges, open a page. The host applies them. The same descriptors, which are in the code of the evaluator, produce the language's documentation, and the host builds the in-app list of shortcuts from them.

## The contract

A new package in the `plugins` monorepo, next to the autocomplete plugin, with a `common` part (the types), a `runner` part (what an evaluator uses) and a `web` part (what the host uses), as the other plugins are made. An evaluator opts in by loading the runner part. Whether this is a package of its own or a more general version of the analysis protocol of `common-autocomplete` is the first thing to decide.

**A command descriptor:**

- `id`, for example `bring-to-declaration`;
- `title` and `description`, in plain text for learners;
- `keys`, in an editor-neutral form, `Mod-Shift-H`, where `Mod` is Control, or Command on a Mac. The host converts them for the editor. This keeps the contract free of Ace, in the spirit of the analysis protocol, which is already "shaped after the Language Server Protocol and does not depend on the editor", and it holds if the editor moves from Ace to Monaco ([frontend#4642](https://github.com/source-academy/frontend/issues/4642));
- `opensPage`, true for a command whose effect can be to open a page (see the open decisions).

**Running a command.** The host sends `{ commandId, code, cursor, selection }`, with positions that are 0-based as in the analysis protocol. The evaluator answers with a list of effects. The first version needs only four, which is what the three commands of today do: `moveCursor`, `select`, `highlight` and `openUrl`. Others, such as `showMessage` or `edit`, are added when a command needs them.

**Compatibility.** The old protocol maps to three commands, `bring-to-declaration`, `modify-occurrences` and `highlight-scope`, with the same default keys. An evaluator that answers the analysis requests, such as js-slang, then works without a change, and the host declares the three for it.

**Versioning.** A host asks only for what an evaluator has said it knows: an evaluator that does not know the channel never answers (the analysis protocol says so). The handshake therefore carries a version, and an evaluator that does not answer within a timeout counts as offering no commands.

## The host

- **A registry for the selected evaluator.** It binds the evaluator's commands in the editor and removes them when another evaluator is selected. A command that a language does not have is **not bound**, so its key keeps the meaning that Ace or the browser gives it.
- **One generic executor** replaces the three hooks. It keeps what they do today for answers that come late: an answer is dropped if the code, the cursor, the editor session or the evaluator has changed since the question (`captureAnalysisRequest` in `useAnalysis.ts`).
- **Core keys stay in the frontend.** Run and share, the setting for Vim and Emacs keys, and Ace's own shortcuts do not depend on a language. A key that a language asks for and a core key already uses is ignored, with a warning in the console.
- **A list of shortcuts in the app,** made from the core list and the commands of the selected evaluator, so that what is shown is what is bound.

## The directory

The language definition in the language directory gets an optional `editorCommands`, the same descriptors, so that the host and the documentation know the commands before an evaluator has started. This follows the plugin tabs, whose behaviour the directory also declares so that the host can show a placeholder before the plugin has loaded. The manifest is a hint, and what an evaluator reports when it runs is the truth.

It is on the **language**, not on each evaluator. The directory lists several evaluators for a language (five for Python §1, for example), but in the evaluators of Python §1 and JavaScript §1 that I tried, the commands depend on the language, not on the evaluator. The runtime report is per evaluator anyway, as the analysis already is. If a language is found whose evaluators differ, an evaluator can override the manifest then.

## The documentation

- **Each language repository generates its commands page from the descriptors** that its evaluator exports, and publishes it with its other documentation (js-slang under `/javascript`, py-slang under `/python`). The documentation cannot disagree with the code. js-slang already works this way for its autocomplete data: it regenerates the builtins, and CI fails when they are out of date.
- **This repository** keeps the learner page for the shortcuts that do not depend on a language, and links to each language's page. Later, the build could read the directory and list the commands of every language.

## Phases

1. The contract and the mapping of the old protocol, in `plugins`, with tests that run the two together.
2. The registry and the executor in the frontend. The three hooks, and the three keys in `EditorHotkeys.ts`, go; run and share stay.
3. The `editorCommands` field in the language directory, and the list of shortcuts in the app.
4. A language repository declares its own commands and generates its page, js-slang first.

## Open decisions

- **A new package, or a more general analysis protocol?** The analysis already lives in the autocomplete plugin, which is about completion and the mode of the syntax. A package of its own is cleaner; extending the existing one is less work.
- **Who picks the keys?** The language suggests, the host decides, and a learner could remap in Settings later. Does a language get keys that the browser or Ace use?
- **Opening a page.** Today the code opens an empty tab before it waits for the evaluator, because browsers let a page open one only a moment after a key press, and it then fills in the address. `opensPage` lets the host do the same for any command.
- **How much an effect may do.** The four effects are safe because they are data. A later `edit` changes the learner's code, and needs thought about undo.

## What is not checked

I ran the three commands in the Playground only for Python §1 (py2js, PVML, WASM, CPython) and for JavaScript §1 (the default evaluator and the stepper), calling them through the editor and not by pressing the keys. The other evaluators (the CSE machine and E-Stepper evaluators, Scheme, Java, OCaml, full Python) are not checked, and they are where a difference between evaluators of one language would show.
