# Declaring editor commands in a language

An **editor command** is a keyboard shortcut of the editor that depends on the language: "bring me to the declaration of this name" is one. A language declares its commands, implements them, and documents them; the frontend knows no language, and binds only what an evaluator declares. This guide is for someone who is adding commands to a language. The reasons for the design are on the [Editor commands](./architecture/editor-commands) page.

An evaluator that does not declare any commands offers none, unless it answers the older analysis requests, which the frontend maps to three commands. js-slang and py-slang declare their own, as described here, and still answer those requests; a language that declares commands replaces the mapping. The plugins of the two languages, `src/conductor/plugins/editorCommands` in each repository, are the examples.

## The parts

| Part                                    | Where it lives                          | What it is                                                         |
| --------------------------------------- | --------------------------------------- | ------------------------------------------------------------------ |
| `@sourceacademy/common-editor-commands` | `plugins`, `src/common/editor-commands` | The types, the keys and the ids of the channel and of the plugins. |
| `@sourceacademy/runner-editor-commands` | `plugins`, `src/runner/editor-commands` | The evaluator's half: a base class that you extend.                |
| `@sourceacademy/web-editor-commands`    | `plugins`, `src/web/editor-commands`    | The host's half. The frontend has it built in; you do not use it.  |
| The evaluator                           | the language's own repository           | Registers your plugin and asks the host to load the web plugin.    |
| A document for learners                 | the language's `docs/specs` folder      | Describes the commands, published with the specifications.         |
| The welcome text                        | `language-directory`                    | Links the document.                                                |

## 1. Describe the commands

A command is a descriptor:

| Field                | Meaning                                                                                                                                                                             |
| -------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                 | Identifies the command among yours, for example `bring-to-declaration`.                                                                                                             |
| `title`              | A short name, in plain text for learners. The Shortcuts list of the Playground shows it.                                                                                            |
| `description`        | What the command does, in plain text for learners.                                                                                                                                  |
| `keys`               | The keys that you suggest, in an editor-neutral form: modifiers `Mod` (Control, or Command on a Mac), `Shift` and `Alt`, in that order, then one key, joined by `-`: `Mod-Shift-H`. |
| `opensPage`          | `true` if an effect of the command can be to open a page (see below).                                                                                                               |
| `opensDocumentation` | `true` if an effect of the command can be to open the documentation of the language at the entry for a name (see below).                                                            |

A key is a letter, a digit, or one of `Enter`, `Tab`, `Up`, `Down`, `Left`, `Right`, `F1` to `F12`. A letter or a digit needs `Mod`, because with `Shift` or `Alt` alone it still types a character. `isValidKey` in the common package says whether a key is valid, and the host drops a command whose keys are not.

The language only suggests. The host decides, and ignores a key that one of its own commands uses (today Shift-Enter, which runs the program, and Mod-Shift-S, which opens the Share popover). Choose keys that a learner can type on any keyboard, and write them down in the document for learners.

## 2. Implement them

Extend `BaseEditorCommandsRunnerPlugin`. It has a getter `commands`, which lists the descriptors, and a method `run`, which is given the id of a command and a context, and answers with a list of **effects**. The context has `code` (the code in the editor), `cursor` (the position of the cursor) and `selection` (a range, or `null` if nothing is selected). Positions are 0-based, a line and a character, as in the Language Server Protocol.

```ts
import {
  type EditorCommandDescriptor,
  type EditorCommandEffect,
  WEB_PLUGIN_ID,
} from "@sourceacademy/common-editor-commands";
import type { IChannel, IConduit } from "@sourceacademy/conductor/conduit";
import type { IRunnerPlugin } from "@sourceacademy/conductor/runner";
import {
  BaseEditorCommandsRunnerPlugin,
  type EditorCommandContext,
} from "@sourceacademy/runner-editor-commands";

const COMMANDS: EditorCommandDescriptor[] = [
  {
    id: "bring-to-declaration",
    title: "Bring to declaration",
    description: "Move the cursor to where the name under it is declared.",
    keys: ["Mod-B"],
    opensDocumentation: true,
  },
];

export default class MyEditorCommandsPlugin extends BaseEditorCommandsRunnerPlugin {
  // The arguments after the channels are the ones that `registerPlugin` is given.
  constructor(_conduit: IConduit, channels: IChannel<any>[], variant: number) {
    super(_conduit, channels);
    // ...whatever the language needs to know about its variant.
  }

  get commands(): EditorCommandDescriptor[] {
    return COMMANDS;
  }

  run(
    commandId: string,
    { code, cursor }: EditorCommandContext,
  ): EditorCommandEffect[] {
    switch (commandId) {
      case "bring-to-declaration": {
        const declaration = findDeclaration(code, cursor); // the language's own analysis
        return declaration
          ? [{ type: "moveCursor", position: declaration.start }]
          : [];
      }
      default:
        throw new Error(`The command "${commandId}" is not offered.`);
    }
  }
}

// In the evaluator's constructor, next to the other plugins:
export function registerEditorCommandsPlugin(
  conductor: IRunnerPlugin,
  variant: number,
): void {
  conductor.registerPlugin(MyEditorCommandsPlugin, variant);
  void conductor.hostLoadPlugin(WEB_PLUGIN_ID);
}
```

`findDeclaration` stands for the language's own analysis. This sample is shortened from the plugin of js-slang, which has all three commands; the library and the other files that it uses are there.

### Testing it

`web-editor-commands` has the host's half, `EditorCommandsWebPlugin`. A test connects it to the plugin over a pair of channels, as the host does, and calls `run` on it. Both plugins have such a test (`src/conductor/plugins/editorCommands/__tests__` in js-slang, `src/tests/editor-commands-plugin.test.ts` in py-slang); a small `IChannel` that hands each message to the other side is all that it needs. This tests the declaration, the keys and the effects. It does not test how the host binds them: for that, serve the evaluator that you built through a copy of the language directory with your evaluator's `path` changed, and point the frontend at it with `REACT_APP_LANGUAGE_DIRECTORY_URL`.

`findDeclaration` and `nameAt` stand for your own code. The base class declares the commands to the host without being asked, refuses a command that it does not offer, and sends an error to the host if `run` throws. A host that speaks another version of the protocol (`EDITOR_COMMANDS_PROTOCOL_VERSION`) ignores the declaration, so that the two disagreeing offers no commands and breaks nothing.

### The effects

An effect is data: the evaluator never touches the editor. The host applies the effects in order.

| Effect                                 | What the host does                                                                                                |
| -------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `{ type: "moveCursor", position }`     | Moves the cursor.                                                                                                 |
| `{ type: "select", ranges }`           | Selects the ranges. The first is the main selection.                                                              |
| `{ type: "highlight", ranges }`        | Marks the ranges, until the learner edits the code or moves the cursor.                                           |
| `{ type: "openUrl", url }`             | Opens a page in a new tab.                                                                                        |
| `{ type: "openDocumentation", name? }` | Opens the documentation of the language in a new tab, at the entry for `name` (a name of the language's library). |

There is no effect that changes the learner's code.

### Opening a page

A browser lets a page open a tab only for a moment after a key press, and an evaluator answers later. So the host opens an empty tab **before** it asks, and gives it the address when the answer comes, or closes it if no page is opened. It does that only for a command that says so:

- `opensPage`: the host opens a tab for every key press of the command. Use it for a command that almost always opens a page.
- `opensDocumentation`: the host opens a tab only if the name under the cursor has a page of the language's documentation, that is, if the editor gives it the token type `support.function` (a function of the library), `builtinconsts` or `storage.type` (a keyword such as `const`), and the language has a documentation address in the language directory. A command that usually does something else (move the cursor to a declaration) and falls back to the documentation for a name of the library uses this one, so that a variable does not flash an empty tab. The evaluator has to agree with that rule: answer `openDocumentation` only for a name or a keyword that the editor colors in one of those ways, and read the name with the language's own parser, so that text of a string or a comment, and an attribute such as `x.print`, give nothing. An answer for a name that the host did not reserve a tab for opens the page as an ordinary window, which a browser may block.

`openDocumentation` carries no address: the host builds it from the language directory. With a name, the page is `<documentation address>global.html#<name>`, which is the layout that JSDoc gives; without a name, the start of the documentation. An evaluator therefore knows no URL. (The page for a name of the library must exist: for Python the documentation address is `https://docs.sourceacademy.org/python/python_1/`, and `global.html#print` is its entry for `print`.)

If the tab could not be opened ahead (a blocked popup), the host opens the page as an ordinary window instead.

## 3. What the host does for you

- Binds a command as `language:<id>`, for the selected evaluator only, and removes it when another evaluator is selected or the editor goes.
- Lists it in the **Shortcuts** button of the Playground, with its title, description and keys for the learner's platform.
- Passes the code, the cursor and the selection of the editor as they were when the key was pressed. If the learner has changed the code or the cursor by the time that the answer comes, or the editor has gone, the answer is dropped.
- Warns in the browser console, and changes nothing, if a command fails.

## 4. Document the commands

Write a document for learners in the language's `docs/specs` folder (LaTeX, built to PDF with the specifications) and list it in the `Makefile`. The workflow that publishes the specifications publishes it, and the welcome text of the language in `language-directory` links to it. The [JavaScript](https://docs.sourceacademy.org/javascript/javascript_editor_shortcuts.pdf) and [Python](https://docs.sourceacademy.org/python/python_editor_shortcuts.pdf) documents are the examples. They name no other language.

## What is not checked

This guide follows the code of `plugins` (0.0.2), of the frontend, and of the plugins of js-slang and py-slang. I have run those two plugins under the real host in Chrome on a Mac, built locally, for JavaScript §1 (js2js) and Python §1 (py2js) only; the other evaluators register the same plugin and I did not run them. The sample above is shortened from the plugin of js-slang and I have not compiled it as it stands.

<!-- cspell:ignore builtinconsts -->
