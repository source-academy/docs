# Cleaning up comments

This guide is for one job: going through existing code and removing comment clutter, in a pull request that changes comments and nothing else.

It applies to every Source Academy repository. Each repository's `AGENTS.md` has the short rules for writing new comments, and the facts that differ from repository to repository: which files are generated, and which commands to run. This guide says how to judge the comments that are already there. If a repository has no `AGENTS.md` yet, see [When there is no `AGENTS.md`](#when-there-is-no-agents-md).

## What a cleanup pull request is

- **Comment-only.** No code changes, no renames, no reformatting.
- **One file, or one folder, per pull request.** Do not split a file into several pull requests: where the repository has the comment-only checker (see [Before you open the pull request](#before-you-open-the-pull-request)), it proves that no code changed, so the reviewer reads comments only, and a stack of small pull requests costs a rebase after every merge. If a file is so large that nobody can review it in one sitting, split it by function or class and say so in the pull request.
- **Not in generated files.** The repository's `AGENTS.md` lists them.

## When there is no `AGENTS.md`

Not every repository has one yet (this documentation repository does not). Then use these defaults, and say in the pull request which you used:

- **Generated files** are those whose first lines say so, those in `.gitignore`, and those that `.gitattributes` marks `linguist-generated`. When in doubt, ask in the issue.
- **Checks** are the scripts of `package.json` (format, lint, test, build), or the commands in the README.
- Writing the `AGENTS.md` is a good pull request of its own.

## For each comment

Read the code first, then ask in this order. Stop at the first question that decides it.

1. **Is it true?** If it contradicts the code, fix it or delete it. A wrong comment is worse than none.
2. **Would a user of the package see it in their editor or in generated documentation?** That is the comment of any exported symbol, and of any member of one: a method, property, enum member or parameter of an exported class, interface, type or enum. Keep it, and only fix the wording. This question comes before the next one, because such a comment often just says what the symbol is or does, and is still wanted.
3. **Does it say why?** A reason, a constraint, an invariant, a workaround, a trap, the format of some data. If it only says what the next lines do, or tells the history ("previously", "used to", "fixed per review"), delete it.
4. **Is it as short as it can be?** Shorten it to the reason. Drop issue and pull request numbers and the names of reviewers or review tools. Keep one `see #123` only if the issue holds context that the comment cannot carry.
5. **Is it in the right place?** An explanation of a whole module's model belongs at the top of that module. Anything else longer than about ten lines belongs in a document, with a one-line pointer.

When unsure, keep the comment and say so in the pull request.

### What the first cleanups found

Look for these; each turned up in the py-slang pilot.

- **A doc comment above the wrong declaration.** Two doc comments in a row, or a doc comment above a plain `//` comment: the first one belongs to something further down. Move it, and shorten it there.
- **A sentence that tells how the code came to be.** "now", "no longer", "previously", "used to", "the deleted ...", "as of ...": it describes a change, not the code. Keep what is true today.
- **A claim the code does not make.** For example a comment saying that an error message matches the wording of another one, when the message differs. Check every "matches", "mirrors" and "same as" against the code (question 1).
- **A sentence that stops in the middle.** A doc comment can end with half of an older sentence. Rewrite it.
- **A long paragraph for a small rule.** If twenty lines explain why a one-line check exists, keep the reason and cut the walk through the code.

### Examples

These are from `py-slang`.

| Comment                                                                                                              | Decision                                        | Why                                                    |
| -------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------- | ------------------------------------------------------ |
| the 52-line header of `src/engines/py2js/runtime.ts` (`int -> bigint`, `float -> number`, `None -> null`, and so on) | keep                                            | it states an invariant that the whole file relies on   |
| "... `enclosingPreludeFunction` (py-slang#397). Unset for both native/bridged ..."                                   | keep the sentence, drop `(py-slang#397)`        | the explanation is the value; the number is history    |
| "... forever (issue #341). Populating the memo before descending means a ..."                                        | keep the sentence, drop `(issue #341)`          | it explains a trap (infinite recursion on cyclic data) |
| `// String concatenation: str + str only.` above `if (typeof l === "string" \|\| ...`                                | check that it is true, then keep, fix or delete | question 1 comes first                                 |

## Directives are code

Some comments are instructions to a tool, not text for people. Leave them exactly as they are: `eslint-disable...`, `@ts-expect-error`, `@ts-ignore`, `istanbul ignore ...`, `prettier-ignore`, `@jest-environment ...`, `#!` lines, license headers, `/// <reference ...>`, and the equivalents in other languages (for example Credo's `# credo:disable-for-next-line`).

## Never

- Change code, rename anything, or reformat.
- Delete a `TODO` that is still true. Open the issue and write `TODO(#123): ...`, or leave it as it is.
- Delete the only record of why a workaround or a test exists. Shorten it instead.

## Before you open the pull request

1. The repository's format, lint and test commands pass (see its `AGENTS.md`). Install the dependencies with the repository's own package manager, at the version that its lockfile and `packageManager` field name, so that Prettier is the version that CI uses. A newer Prettier reformats lines that your pull request did not touch, and `format:ci` fails.
2. The code is unchanged. Where the repository has the comment-only checker (py-slang does: `scripts/comment-only-report.ts`), run it from the root of the checkout, after you commit, because it compares commits and ignores edits in the working tree:

   ```bash
   yarn tsx scripts/comment-only-report.ts origin/main
   ```

   The checker parses each changed file before and after, prints it without ordinary comments, and compares the two; it also checks that directives are unchanged (`eslint-*`, `@ts-*`, `prettier-ignore`, license headers, shebangs, `/// <reference>`; in TypeScript a JSDoc comment with `@internal` or `@deprecated`, and every JSDoc comment in JavaScript), and that nothing but comments changed in the text (so a formatting change mixed in is caught). The best answer is "Candidate comment-only changes; manual review required": it cannot judge whether a comment is right, so a person still reads the diff. "Not comment-only" lists the reasons. Pull requests run it in CI as a report, which never fails the build; paste its result into the pull request.

   Without the checker, print every TypeScript file without its comments, once on the base commit and once on your branch, and compare. The printer keeps types, interfaces and imports; compiling to JavaScript would drop them, and a changed type could go unnoticed: once on the base commit and once on your branch, and compare. The printer keeps types, interfaces and imports; compiling to JavaScript would drop them, and a changed type could go unnoticed:

   ```bash
   # on the base commit (> /tmp/before.txt), then on your branch (> /tmp/after.txt)
   yarn node -e '
   const ts = require("typescript"), fs = require("fs");
   const printer = ts.createPrinter({ removeComments: true });
   for (const f of process.argv.slice(1)) {
     const sf = ts.createSourceFile(f, fs.readFileSync(f, "utf8"), ts.ScriptTarget.Latest, true);
     console.log("//// " + f + "\n" + printer.printFile(sf));
   }' $(git ls-files -- '*.ts' '*.tsx' '*.mts' '*.cts') > /tmp/before.txt
   diff /tmp/before.txt /tmp/after.txt
   ```

   **Open `/tmp/before.txt` first: if it is empty, no file was compared** and the check proves nothing (the list above takes every tracked TypeScript file of the repository, not only those under `src`). Leave out the generated files that the repository's `AGENTS.md` lists, in both runs, with an exclude pattern such as `':!src/parser/python-grammar.ts'` after the extensions.

   No difference means that no code and no type changed. The printer normalizes whitespace, so a reformatting does not show here: the diff of your pull request does. The check does not cover directives (they are comments too), so leave those alone.

## The pull request

- **Title:** `Comments: <path>`.
- **Body:** the number of comment lines before and after; the long comments you kept, one line each on why; the comments you rewrote (before and after); the judgement calls a person should check; and "No code changed", with the output of the check.

## Afterwards

If the same clutter comes back, make the rules in the repository's `AGENTS.md` sharper. Do not add to this guide.
