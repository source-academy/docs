# Editor commands

**Status: the design, agreed on 16 December 2026; all four phases are implemented for JavaScript and Python, which declare their commands themselves; Scheme, Java and OCaml declare none (see Phases).** It makes the keyboard shortcuts of the editor that depend on the language a feature of the language: the language declares them, implements them and documents them. Written on 16 December 2026 from the code of the `frontend`, `plugins` and `js-slang` repositories and from running the Playground in Chrome.

**Scope: the editor's shortcuts only.** The REPL's keys, and the shortcuts that a tool shows in its own tab (the Stepper lists its own, which work while its tab has the focus), are not covered.

**The principle:** Source Academy knows no language. Languages and evaluators are found in the language directory and loaded when they are needed, and so is their documentation. The design keeps to it: no page of the frontend, and no page of this site, describes the shortcuts of a language.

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

## The design in one paragraph

The evaluator tells the host which editor commands it offers. The host binds exactly those, and when one is used, sends the evaluator the code and the cursor. The evaluator answers with **effects**, which are data: move the cursor, select ranges, highlight ranges, open a page. The host applies them, and builds the in-app list of shortcuts from the commands that the evaluator reported. The documentation of a language's commands is published by the language's repository, as its specifications are, and the language's welcome text links to it.

## The contract

A new package in the `plugins` monorepo, next to the autocomplete plugin, with a `common` part (the types), a `runner` part (what an evaluator uses) and a `web` part (what the host uses), as the other plugins are made. An evaluator opts in by loading the runner part.

**A command descriptor:**

- `id`, for example `bring-to-declaration`;
- `title` and `description`, in plain text for learners;
- `keys`, in an editor-neutral form, `Mod-Shift-H`, where `Mod` is Control, or Command on a Mac. A letter or digit needs `Mod`, because with Shift or Alt alone it still types a character. The host converts the keys for the editor. This keeps the contract free of Ace, in the spirit of the analysis protocol, which is already "shaped after the Language Server Protocol and does not depend on the editor", and it holds if the editor moves from Ace to Monaco ([frontend#4642](https://github.com/source-academy/frontend/issues/4642));
- `opensPage`, true for a command whose effect can be to open a page (see the decisions);
- `opensDocumentation`, true for a command whose effect can be to open the documentation of the language at the entry for a name (see the decisions).

**Running a command.** The host sends `{ commandId, code, cursor, selection }`, with positions that are 0-based as in the analysis protocol. The evaluator answers with a list of effects. The first version needs only four, which is what the three commands of today do: `moveCursor`, `select`, `highlight` and `openUrl`. A fifth, `openDocumentation`, with an optional name, opens the documentation of the language at the entry for the name; the host knows where the documentation is (the language directory says), so an evaluator need not (published in 0.0.2 of the packages). How a language declares a command is in [Declaring editor commands](../declaring-editor-commands). Others, such as `showMessage` or `edit`, are added when a command needs them.

**Compatibility.** The old protocol maps to three commands, `bring-to-declaration`, `modify-occurrences` and `highlight-scope`, with the same default keys. An evaluator that answers the analysis requests and declares no commands then works without a change, and the host declares the three for it. js-slang and py-slang declare their own now, and still answer the analysis requests.

**Versioning.** A host asks only for what an evaluator has said it knows: an evaluator that does not know the channel never answers (the analysis protocol says so). The handshake therefore carries a version, and an evaluator that does not answer within a timeout counts as offering no commands.

## The host

- **A registry for the selected evaluator.** It binds the evaluator's commands in the editor and removes them when another evaluator is selected. A command that a language does not have is **not bound**, so its key keeps the meaning that Ace or the browser gives it.
- **One generic executor** replaces the three hooks. It keeps what they do today for answers that come late: an answer is dropped if the code, the cursor, the editor session or the evaluator has changed since the question (`captureAnalysisRequest` in `useAnalysis.ts`).
- **Core keys stay in the frontend.** Run and share, the setting for Vim and Emacs keys, and Ace's own shortcuts do not depend on a language. A key that a language asks for and a core key already uses is ignored, with a warning in the console.
- **A list of shortcuts in the app,** made from the core list and the commands of the selected evaluator, so that what is shown is what is bound.

## The directory

No new field is needed for the commands: an evaluator reports them when it starts, as it reports the analysis it answers today. Nothing has to know them before the evaluator runs.

The documentation is linked from the **welcome text** of the language (or of an evaluator) in the language directory. It is the place for it: it is already written per language and per evaluator, it is shown where a learner starts, and it already links to documents that the language's repository deploys. The welcome text of Python §1, for example, links to the Python Style Guide on `docs.sourceacademy.org/python`.

## The documentation

- **Each language repository documents its editor commands in its `docs` folder,** next to its specifications (`docs/specs` in js-slang and in py-slang), and its documentation workflow publishes the document with the specifications: js-slang's to `/javascript` and py-slang's to `/python` of `docs.sourceacademy.org`. The Python Style Guide is the existing example of a document beside the specifications that a welcome text links to.
- **The welcome text of the language links to it.** A learner of one language sees the documentation of that language only.
- **The format is the one the repository's pipeline already produces.** The specifications are LaTeX built into PDF, and js-slang also has Markdown pages. A document can be written by hand, or generated from the descriptors that the evaluator exports, so that it cannot disagree with the code. js-slang already works this way for its autocomplete data: it regenerates the builtins, and CI fails when they are out of date. Each repository decides.
- **This repository** has a learner page for the shortcuts that do not depend on a language. It names no language and links to none; it says that a language's own shortcuts are in the language's documentation, which the welcome message links to.

## Phases

1. **Done.** The contract and the mapping of the old protocol, in `plugins`, with tests that run the two together.
2. **Done.** The registry and the executor in the frontend. The three hooks, and the three keys in `EditorHotkeys.ts`, are gone; run and share stay.
3. **Done.** The list of shortcuts in the app (the Shortcuts button of the Playground), built from what the selected evaluator reports, or from the mapping for one that answers the analysis requests.
4. **Done for JavaScript and Python.** Each language documents its commands in its `docs/specs` folder, published with its specifications, and the welcome texts in the language directory link to the documents (JavaScript §1 to §4, Python §1 to §4 and §4 Typed). js-slang ([#2176](https://github.com/source-academy/js-slang/pull/2176)) and py-slang ([#762](https://github.com/source-academy/py-slang/pull/762)) each have a runner plugin, `src/conductor/plugins/editorCommands`, that declares the three commands with the keys of their documents and runs them with the analysis that they already had. A language can now change its keys, titles or descriptions without a release of the frontend. Scheme, Java and OCaml declare none.

## Decisions

- **A package of its own.** The analysis already lives in the autocomplete plugin, which is about completion and the syntax mode. The editor commands are a new package in `plugins` (`common`, `runner`, `web`). The analysis protocol is not changed; the mapping in "Compatibility" let js-slang work unchanged until it declared its commands itself.
- **Who picks the keys.** The language suggests, the host decides. A key that a core command uses is ignored. Remapping by the learner is not part of this design.
- **Opening a page.** Today the code opens an empty tab before it waits for the evaluator, because browsers let a page open one only a moment after a key press, and it then fills in the address. `opensPage` lets the host do the same for any command.
- **Opening the documentation.** Trying to let js-slang declare _bring to declaration_ itself showed that `opensPage` is not enough: the host would open a tab on every key press, an empty one for a variable, where today it opens one only for a name of the library or a keyword. And `openUrl` would make each language know where its documentation is published. So `openDocumentation` carries a name and no address, and `opensDocumentation` tells the host to open the tab ahead only if the name under the cursor has a page, by the rule that it uses today.
- **How much an effect may do.** The four effects are safe because they are data. An `edit` effect, which changes the learner's code, is not part of this design: it needs thought about undo.

## What is not checked

Before the implementation I ran the three commands in the Playground for Python §1 (py2js, PVML, WASM, CPython) and for JavaScript §1 (the default evaluator and the stepper), calling them through the editor and not by pressing the keys. After it, I pressed the keys in Chrome on a Mac (Command): first through the mapping, and then through the plugins of js-slang and py-slang, built locally and served through a copy of the language directory, for JavaScript §1 (js2js) and Python §1 (py2js) only. Windows and Linux keys and other browsers are not checked. The other evaluators of the two languages (the stepper, the CSE machine, the E-Stepper, PVML, WASM, CPython, and §2 to §4) register the same plugin, and I did not run them in the browser; they are where a difference between evaluators of one language would show.

How the documentation is published I read in the workflow of js-slang (`deploy-docs.yml`, which publishes to `/javascript`) and in the language directory's welcome texts; I did not read py-slang's workflow, or run either.
