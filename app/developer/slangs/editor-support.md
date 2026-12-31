# Editor support

How a language gets syntax highlighting, indentation, completion, hover documentation and the highlighting of a name's occurrences. Checked against `plugins` (`common-autocomplete`, `runner-autocomplete`, `web-autocomplete`), the frontend and `py-slang` on 31 December 2026.

## One runner plugin

The evaluator provides all of these with one class, a subclass of `BaseAutoCompleteRunnerPlugin` (`@sourceacademy/runner-autocomplete`). The web half is built into the frontend.

| Member                      | Gives                                                               |
| --------------------------- | ------------------------------------------------------------------- |
| `get mode()` (required)     | Highlighting, folding, indentation                                  |
| `autocomplete()` (required) | Completion, with documentation; return `[]` if there is none        |
| `occurrences()` (optional)  | The uses of the name under the cursor are highlighted               |
| `hover()` (optional)        | Documentation when the pointer rests on a name                      |
| `definition()`, `scope()`   | Part of the protocol; the frontend does not ask for them at present |

The plugin tells the host which of the optional methods it has, and the host asks only for those. The methods are called while the learner types, so the code usually does not parse: use a parser that tolerates errors (`py-slang` uses [Lezer](https://lezer.codemirror.net/)), or a simple scan, and return nothing rather than throw.

`src/editor.ts` of [the minimal evaluator](./evaluator#a-minimal-evaluator), with `@sourceacademy/common-autocomplete` and `@sourceacademy/runner-autocomplete`:

```ts
import {
  CompletionItemKind,
  WEB_PLUGIN_ID,
  type AnalysisHover,
  type AnalysisPosition,
  type AutoCompleteEntry,
  type SyntaxHighlightData,
} from "@sourceacademy/common-autocomplete";
import type { IRunnerPlugin } from "@sourceacademy/conductor/runner";
import { BaseAutoCompleteRunnerPlugin } from "@sourceacademy/runner-autocomplete";

const DOCS: Record<string, string> = {
  print: "<h4>print(x)</h4><p>Shows x.</p>",
};

class MyAutoCompletePlugin extends BaseAutoCompleteRunnerPlugin {
  get mode(): SyntaxHighlightData {
    return {
      id: "ace/mode/mylanguage",
      highlightRules: {
        start: [
          { token: "comment", regex: "#.*$" },
          { token: "constant.numeric", regex: "\\d+\\b" },
          {
            token: {
              map: { "support.function": "print", keyword: "if|else" },
              defaultToken: "identifier",
            },
            regex: "[a-zA-Z_]\\w*\\b",
          },
        ],
      },
      foldingRules: { hookFrom: "ace/mode/folding/cstyle", args: [] },
      lineCommentStart: "#",
      pairQuotesAfter: {},
      // the hooked folding mode is for brace languages, so take indentation from one
      indents: { hookFrom: "ace/mode/javascript" },
      outdents: { hookFrom: "ace/mode/javascript" },
      autoOutdent: { hookFrom: "ace/mode/javascript" },
    };
  }

  autocomplete(
    _code: string,
    _row: number,
    _column: number,
  ): AutoCompleteEntry[] {
    return Object.entries(DOCS).map(([name, docHTML]) => ({
      name,
      meta: CompletionItemKind.Function,
      docHTML,
    }));
  }

  override hover(
    code: string,
    { line, character }: AnalysisPosition,
  ): AnalysisHover | null {
    for (const match of (code.split("\n")[line] ?? "").matchAll(
      /[a-zA-Z_]\w*/g,
    )) {
      const end = match.index + match[0].length;
      if (character < match.index || character >= end) continue;
      const docHTML = DOCS[match[0]];
      const range = {
        start: { line, character: match.index },
        end: { line, character: end },
      };
      return docHTML ? { range, docHTML } : null;
    }
    return null;
  }
}

export function registerAutoCompletePlugin(conductor: IRunnerPlugin): void {
  conductor.registerPlugin(MyAutoCompletePlugin);
  void conductor.hostLoadPlugin(WEB_PLUGIN_ID);
}
```

Call `registerAutoCompletePlugin` in the evaluator's constructor. Without the `hostLoadPlugin` call nothing happens.

## Highlighting

`mode` describes an [Ace mode](https://ace.c9.io/#nav=higlighter) as data:

- `highlightRules` are Ace's states and rules. Start in `start`; `next` changes the state, for example inside a string that spans lines. In one state the first rule that matches wins, and within one regular expression the first alternative wins, so put `**` before `*`. A rule whose `token` is `{ map, defaultToken }` sorts words into token types, with the words joined by `|`.
- `foldingRules`, `indents`, `outdents` and `autoOutdent` are taken from a mode that Ace has: `hookFrom` names it. A function instead of a hook is not supported by the frontend, which then behaves like a plain text editor for that step.
- `id` must differ from Ace's own modes, and between your variants (`ace/mode/python1`, `ace/mode/python2`), so that each has its own keywords.
- `snippetFileId` names Ace snippets to reuse.

Some token types mean more than a color: the editor opens documentation for a name colored `support.function`, `builtinconsts` or `storage.type` (see [Declaring editor commands](../declaring-editor-commands#opening-a-page)). Color the library's functions `support.function`. A sublanguage can color the words that it rejects `invalid.illegal`.

**Before the evaluator has loaded**, the editor uses `editorConfig.aceMode` from your directory entry, the id of one of Ace's stock modes. Set it to the closest one. A language that sends no mode keeps it.

## Completion

`autocomplete(code, row, column)` gets the whole program; `row` and `column` count from 1. It returns entries:

| Field     | Meaning                                                           |
| --------- | ----------------------------------------------------------------- |
| `name`    | The text that is inserted                                         |
| `meta`    | The kind, a `CompletionItemKind` such as `Function` or `Variable` |
| `score`   | Higher comes first                                                |
| `docHTML` | Documentation shown beside the list                               |

Offer the names that are in scope at the cursor, then the library and the keywords of the variant. The frontend matches them against what has been typed. It gives up after 3 seconds.

The code that the frontend sends can begin with the course's prepended program, with `row` shifted to match, so prepended names are completed too.

## Hover and occurrences

The positions of these differ from completion: `line` and `character` count from 0, as in the [Language Server Protocol](https://microsoft.github.io/language-server-protocol/), and a range does not include its `end`.

- `hover(code, position)` returns `{ range, docHTML }` or `null`. `docHTML` is sanitized before it is shown.
- `occurrences(code, position)` returns the ranges of every use of that name within its scope. Two variables of the same name in different scopes are not the same.

The existing languages show the documentation of **library** names on hover, and nothing for a name that the program declares, even one that hides a library name.

## Editor commands

Shortcuts such as "go to declaration" or "select all occurrences to rename" are a separate plugin: see [Declaring editor commands](../declaring-editor-commands).

## Type warnings

A language with an optional type checker can show findings about a program that still runs, over `common-type-warnings`. `TypeWarningsPlugin` in [`py-slang`](https://github.com/source-academy/py-slang/tree/main/src/conductor/plugins) is the runner half.

## Implementations to read

| Language   | Where                                                                                                                                  |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Python     | [`src/conductor/plugins/autocomplete`](https://github.com/source-academy/py-slang/tree/main/src/conductor/plugins/autocomplete)        |
| JavaScript | [`src/conductor/plugins/autocomplete`](https://github.com/source-academy/js-slang/tree/main/src/conductor/plugins/autocomplete)        |
| Scheme     | [`src/conductor/autocomplete`](https://github.com/source-academy/scm-slang/tree/main/src/conductor/autocomplete)                       |
| OCaml      | [`src/conductor/autocomplete`](https://github.com/source-academy/ocaml-slang/tree/main/src/conductor/autocomplete) (highlighting only) |
