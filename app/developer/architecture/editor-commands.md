# Editor commands

**Status: implemented.**

An editor command is a keyboard shortcut of the editor that depends on the language, such as bringing the cursor to the declaration of a name. A language declares its editor commands, implements them and documents them. The frontend knows no language: it binds exactly the commands that the selected evaluator declares. The REPL's keys, and the shortcuts that a tool shows in its own tab, are not covered.

## The design in one paragraph

The evaluator tells the host which editor commands it offers. The host binds exactly those, and when one is used, sends the evaluator the code and the cursor. The evaluator answers with **effects**, which are data: move the cursor, select ranges, highlight ranges, open a page. The host applies them, and builds the in-app list of shortcuts from the commands that the evaluator reported. The documentation of a language's commands is published by the language's repository, and the language's welcome text links to it.

## The contract

A package in the `plugins` monorepo, next to the autocomplete plugin, with a `common` part (the types), a `runner` part (what an evaluator uses) and a `web` part (what the host uses), as the other plugins are made. An evaluator opts in by loading the runner part. How a language does that is in [Declaring editor commands](../declaring-editor-commands).

**A command descriptor:**

- `id`, for example `bring-to-declaration`;
- `title` and `description`, in plain text for learners;
- `keys`, in an editor-neutral form, `Mod-Shift-H`, where `Mod` is Control, or Command on a Mac. A letter or digit needs `Mod`, because with Shift or Alt alone it still types a character. The host converts the keys for the editor. This keeps the contract free of Ace, so that it holds if the editor moves from Ace to Monaco ([frontend#4642](https://github.com/source-academy/frontend/issues/4642));
- `opensPage`, true for a command whose effect can be to open a page;
- `opensDocumentation`, true for a command whose effect can be to open the documentation of the language at the entry for a name.

**Running a command.** The host sends `{ commandId, code, cursor, selection }`, with positions that are 0-based, as in the Language Server Protocol. The evaluator answers with a list of effects: `moveCursor`, `select`, `highlight`, `openUrl`, and `openDocumentation` with an optional name, which opens the documentation of the language at the entry for the name. The host knows where the documentation is (the language directory says), so an evaluator knows no address. Other effects, such as `showMessage`, are added when a command needs them.

**Versioning.** The handshake carries a version. A host ignores the commands of an evaluator that speaks another version, and an evaluator that never declares commands offers none.

## The host

- **A registry for the selected evaluator.** It binds the evaluator's commands in the editor and removes them when another evaluator is selected. A command that a language does not have is **not bound**, so its key keeps the meaning that Ace or the browser gives it.
- **One generic executor** applies the effects. It drops an answer if the code, the cursor, the editor session or the evaluator has changed since the question.
- **Core keys stay in the frontend.** Run and share, the setting for Vim and Emacs keys, and Ace's own shortcuts do not depend on a language. A key that a language asks for and a core key already uses is ignored, with a warning in the console.
- **A list of shortcuts in the app** (the Shortcuts button of the Playground), made from the core list and the commands of the selected evaluator, so that what is shown is what is bound.

## The directory

No new field is needed for the commands: an evaluator reports them when it starts. The language directory holds what the frontend needs of a language's documentation: the address of the documentation, which the host uses to open a page for a name, and the **welcome text**, which links the document that describes the language's commands. The welcome text is already written per language and per evaluator, and it is shown where a learner starts.

## The documentation

- **Each language repository documents its editor commands in its `docs` folder,** and its documentation workflow publishes the document with the rest of the language's documentation. What the commands are, how they are implemented and how to try them is that repository's business, and this site does not describe it.
- **The welcome text of the language links to it.** A learner of one language sees the documentation of that language only.
- **The format is the one the repository's pipeline already produces.** A document can be written by hand, or generated from the descriptors that the evaluator exports, so that it cannot disagree with the code. Each repository decides.
- **This repository** has a learner page for the shortcuts that do not depend on a language, and a [guide to declaring editor commands](../declaring-editor-commands) that is the same for every language. Neither names a language.

## Decisions

- **A package of its own.** The analysis lives in the autocomplete plugin, which is about completion and the syntax mode. The editor commands are a separate package (`common`, `runner`, `web`).
- **Who picks the keys.** The language suggests, the host decides. A key that a core command uses is ignored. Remapping by the learner is not part of this design.
- **Opening a page.** Browsers let a page open a tab only a moment after a key press, and an evaluator answers later. So the host opens an empty tab before it asks, and fills in the address when the answer comes, or closes it. `opensPage` lets the host do that for any command.
- **Opening the documentation.** `opensPage` is not enough for a command that usually does something else, such as moving the cursor to a declaration: the host would open a tab on every key press, an empty one for a variable. And `openUrl` would make each language know where its documentation is published. So `openDocumentation` carries a name and no address, and `opensDocumentation` tells the host to open the tab ahead only if the name under the cursor has a page of the documentation.
- **How much an effect may do.** The effects are safe because they are data. An `edit` effect, which changes the learner's code, is not part of this design: it needs thought about undo.
