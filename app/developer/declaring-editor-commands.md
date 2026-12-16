# Declaring editor commands in a language

An **editor command** is a keyboard shortcut of the editor that depends on the language: "bring me to the declaration of this name" is one. A language declares its commands, implements them, and documents them; the frontend knows no language, and binds only what an evaluator declares. This guide is for someone who is adding commands to a language. The reasons for the design are on the [Editor commands](./architecture/editor-commands) page.

An evaluator that does not declare any commands offers none. (js-slang and py-slang answer the older analysis requests instead, and the frontend maps those to three commands; that keeps working, and a language that declares its own commands replaces it.)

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
  WEB_PLUGIN_ID,
  type EditorCommandEffect,
} from "@sourceacademy/common-editor-commands";
import {
  BaseEditorCommandsRunnerPlugin,
  type EditorCommandContext,
} from "@sourceacademy/runner-editor-commands";

class MyEditorCommands extends BaseEditorCommandsRunnerPlugin {
  get commands() {
    return [
      {
        id: "bring-to-declaration",
        title: "Bring to declaration",
        description: "Move the cursor to where the name under it is declared.",
        keys: ["Mod-B"],
        opensDocumentation: true,
      },
    ];
  }

  run(
    commandId: string,
    { code, cursor }: EditorCommandContext,
  ): EditorCommandEffect[] {
    // Look at the code, and say what the host should do.
    const declaration = findDeclaration(code, cursor);
    return declaration
      ? [{ type: "moveCursor", position: declaration }]
      : [{ type: "openDocumentation", name: nameAt(code, cursor) }];
  }
}

// In the evaluator's constructor, as for any plugin:
conductor.registerPlugin(MyEditorCommands);
void conductor.hostLoadPlugin(WEB_PLUGIN_ID);
```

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
- `opensDocumentation`: the host opens a tab only if the name under the cursor has a page of the language's documentation, that is, if the editor colors it as a name of the library (a built-in function or constant) or as a keyword, and the language has a documentation address in the language directory. A command that usually does something else (move the cursor to a declaration) and falls back to the documentation for a name of the library uses this one, so that a variable does not flash an empty tab.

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

This guide follows the code of `plugins` (0.0.2) and of the frontend. I have not run an evaluator that declares its own commands under a real Conductor host in a browser: the commands of js-slang and py-slang work through the mapping of the analysis requests. The code of the example above is a sketch that I have not compiled.
