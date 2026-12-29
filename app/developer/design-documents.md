# Design documents

Where the designs and plans of Source Academy are, and how far each one has got. Checked against the repositories on 29 December 2026.

| Status          | Meaning                                              |
| --------------- | ---------------------------------------------------- |
| **Proposal**    | Put forward; not being built yet.                    |
| **In progress** | Being built; parts may already work.                 |
| **Implemented** | Built. The code, not the document, says how it works |
| **Superseded**  | Replaced by another design.                          |

## Languages and tools

| Design                                                                                                                 | Repositories                   | Status                         |
| ---------------------------------------------------------------------------------------------------------------------- | ------------------------------ | ------------------------------ |
| [Languages, textbooks and tools per course](https://github.com/source-academy/frontend/issues/4793)                    | frontend, backend, directory   | In progress                    |
| [Language groups, names and tools per course](https://github.com/source-academy/frontend/issues/4614)                  | frontend                       | Superseded by the design above |
| [Scheme §1 to §4 and Full Scheme](https://github.com/source-academy/scm-slang/issues/282)                              | scm-slang, directory, frontend | In progress                    |
| [Python §4 Typed](https://github.com/source-academy/py-slang/blob/main/docs/typed-python-4.md)                         | py-slang                       | In progress                    |
| [OCaml in Source Academy](https://github.com/source-academy/ocaml-slang/blob/main/docs/ocaml-slang.md)                 | ocaml-slang                    | In progress                    |
| [The environment stepper](https://github.com/source-academy/py-slang/blob/main/docs/e-stepper.md)                      | py-slang, plugins              | Implemented                    |
| [The environment stepper for full Python](https://github.com/source-academy/py-slang/blob/main/docs/full-e-stepper.md) | py-slang                       | In progress                    |
| [A JIT for pynter-wasm](https://github.com/source-academy/py-slang/blob/main/docs/pynter-jit.md)                       | pynter, py-slang               | In progress                    |
| [Room scripts in any language](https://github.com/source-academy/language-directory/issues/126)                        | directory, frontend, modules   | Implemented                    |

## Textbooks

| Design                                                                                     | Repositories | Status      |
| ------------------------------------------------------------------------------------------ | ------------ | ----------- |
| [Restoring the Scheme edition of SICP](https://github.com/source-academy/sicp/issues/1451) | sicp         | In progress |
| [Automatic foreign-language editions](https://github.com/source-academy/sicp/issues/1240)  | sicp         | Proposal    |

## Courses, grading and stories

| Design                                                                                                           | Repositories      | Status                        |
| ---------------------------------------------------------------------------------------------------------------- | ----------------- | ----------------------------- |
| [Grading states](https://github.com/source-academy/frontend/issues/2522)                                         | frontend, backend | Implemented, but for one case |
| [Retrieval-augmented generation for the textbook chatbot](https://github.com/source-academy/backend/issues/1293) | backend           | Proposal                      |
| [Multi-tenancy for stories](https://github.com/source-academy/stories-backend/issues/15)                         | stories-backend   | Proposal                      |
| [Access control for stories](https://github.com/source-academy/stories-backend/issues/16)                        | stories-backend   | Proposal                      |

## Writing a design document

- A design for one repository stays in that repository, as a file in `docs/` or as an issue.
- A design that spans several repositories can be an issue in the repository that does most of the work, or a file in [`plans/`](https://github.com/source-academy/docs/tree/main/plans) of the documentation repository. A file there that is superseded moves to `archive/`.
- Start from the [template](https://github.com/source-academy/docs/blob/main/plans/template.md): the goal, the decisions and the open questions, with a status at the top.
- Add a row to this page, and change its status when the work moves on.
