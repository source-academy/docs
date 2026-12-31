# Writing a language

For developers of a **slang**: a language implementation that runs in Source Academy, such as `py-slang` or `js-slang`. This guide goes from an empty repository to a language that learners can choose. Checked against the repositories on 31 December 2026.

## How a language fits in

The frontend knows no language. It reads the [language directory](../architecture/directories), starts the evaluator named there in a Web Worker, and talks to it through [Conductor](../architecture/conductor). Everything that is specific to the language, from running a program to coloring a keyword, comes from the language's repository.

| What the learner sees                             | What you provide                              | Where it is explained                                         |
| ------------------------------------------------- | --------------------------------------------- | ------------------------------------------------------------- |
| Run, output, errors, the REPL, input              | An evaluator                                  | [The evaluator](./evaluator)                                  |
| Highlighting, indentation, completion, hover      | An autocomplete runner plugin                 | [Editor support](./editor-support)                            |
| Keyboard shortcuts such as "go to declaration"    | An editor commands runner plugin              | [Declaring editor commands](../declaring-editor-commands)     |
| The Documentation tab, completion and hover texts | Documentation, published by your repository   | [Language documentation](./documentation)                     |
| The language in the menu                          | An entry in the language directory            | [Testing and releasing](./publishing)                         |
| A tool tab that shows the execution               | A visualizer plugin, or an existing one       | [Writing a visualizer plugin](../writing-a-visualizer-plugin) |
| Libraries that programs import                    | A data interface for modules in the evaluator | [The evaluator](./evaluator#modules)                          |

Only the evaluator and the directory entry are needed for a language to run.

## An order of work

1. [Run a minimal evaluator](./evaluator#a-minimal-evaluator), and [try it in the frontend](./publishing#try-it-in-the-frontend).
2. Make errors, output and the REPL [behave as expected](./evaluator#checklist).
3. [Add highlighting](./editor-support#highlighting), then completion and hover.
4. [Publish the documentation](./documentation).
5. [Deploy and add the language](./publishing) to the directory.
6. Add modules, editor commands, tools and [grading](./publishing#grading) as your courses need them.

## What the existing languages support

For the editor, read the implementation that is closest to what you want.

| Language   | Highlighting       | Completion | Hover | Occurrences | Editor commands |
| ---------- | ------------------ | ---------- | ----- | ----------- | --------------- |
| JavaScript | evaluator          | yes        | yes   | yes         | yes             |
| Python     | evaluator          | yes        | yes   | yes         | yes             |
| Scheme     | evaluator          | yes        | yes   | no          | no              |
| Java       | evaluator          | yes        | no    | no          | no              |
| OCaml      | evaluator          | no         | no    | no          | no              |
| C          | Ace's `c_cpp` mode | no         | no    | no          | no              |

The repositories are listed on [Languages and tools](../languages-and-tools). A small template is [`conductor-runner-example`](https://github.com/source-academy/conductor-runner-example); it depends on an old version of Conductor, so take its layout from it and the code from [the minimal evaluator](./evaluator#a-minimal-evaluator).

## A visual introduction

[Inside Conductor](https://aaravmalani.github.io/conductor-tutorial/), by Aarav Malani, follows a Python program through the frontend, the worker, the plugins and a module, one animated slide at a time. It is a simulation for new contributors ([source](https://github.com/AaravMalani/conductor-tutorial)).
