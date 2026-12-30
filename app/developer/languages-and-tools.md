# Languages and tools

Each language implementation and tool keeps its reference, specifications and build instructions in its own repository. This page says where to find them.

## Languages in Source Academy

| Language   | Documentation                                                                                                                                                                            | Repository                                                     |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| JavaScript | [Specifications and libraries](https://docs.sourceacademy.org/javascript/)                                                                                                               | [`js-slang`](https://github.com/source-academy/js-slang)       |
| Python     | [Specifications](https://docs.sourceacademy.org/python/)                                                                                                                                 | [`py-slang`](https://github.com/source-academy/py-slang)       |
| Scheme     | [Specifications](https://docs.sourceacademy.org/scheme/)                                                                                                                                 | [`scm-slang`](https://github.com/source-academy/scm-slang)     |
| OCaml      | [OCaml for Source Academy](https://docs.sourceacademy.org/ocaml/)                                                                                                                        | [`ocaml-slang`](https://github.com/source-academy/ocaml-slang) |
| Java       | [README](https://github.com/source-academy/java-slang#readme), [specification sources](https://github.com/source-academy/java-slang/tree/main/docs/specs)                                | [`java-slang`](https://github.com/source-academy/java-slang)   |
| C          | [C to WebAssembly compiler](https://github.com/source-academy/c-slang/tree/main/ctowasm#readme), [interpreter](https://github.com/source-academy/c-slang/tree/main/c-interpreter#readme) | [`c-slang`](https://github.com/source-academy/c-slang)         |

## Other languages

These are not in the [language directory](./architecture/directories), so a course cannot choose them in Source Academy.

- **Pie**, the language of _The Little Typer_: [`pie-slang`](https://github.com/source-academy/pie-slang), with a [playground](https://source-academy.github.io/pie-slang/) and a [language specification](https://github.com/source-academy/pie-slang/blob/main/docs/pie_language/pie_language_spec.md).
- **Go**: [`go-slang`](https://github.com/source-academy/go-slang), an implementation with a virtual machine.

## Programs on robots and microcontrollers

- [`ev3-source`](https://github.com/source-academy/ev3-source): the system image for LEGO Mindstorms EV3 robots. Its [guide](https://source-academy.github.io/ev3-source/) says how to install it and connect a robot to Source Academy, and its [library reference](https://source-academy.github.io/ev3-source/library.html) describes the `ev3_*` functions for JavaScript and Python.
- [`sinter`](https://github.com/source-academy/sinter): a virtual machine for compiled JavaScript programs on microcontrollers, with a [web demo](https://source-academy.github.io/sinter/), [implementation notes](https://github.com/source-academy/sinter/blob/main/vm/docs/impl.md), and the specifications of its [virtual machine language](https://github.com/source-academy/sinter/blob/main/docs/svml-specification.md) and [instruction set](https://github.com/source-academy/sinter/blob/main/docs/svml-instruction-set.md).
- [`pynter`](https://github.com/source-academy/pynter): the same for Python §3, with a [web demo](https://source-academy.github.io/pynter/) and a [developer guide](https://github.com/source-academy/pynter/blob/main/docs/development.md).

## Libraries and examples

- [`torch`](https://github.com/source-academy/torch): a PyTorch-style library, with [API documentation](https://docs.sourceacademy.org/torch/).
- [`nbody`](https://github.com/source-academy/nbody): n-body simulations in the browser, with [documentation](https://source-academy.github.io/nbody/).
- [`modules`](https://github.com/source-academy/modules): the libraries that programs can import, with their [documentation](https://source-academy.github.io/modules/documentation/).
- [`source-programs`](https://github.com/source-academy/source-programs) (archived): notable programs written for SICP JS.
