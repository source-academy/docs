# Conductor

[`conductor`](https://github.com/source-academy/conductor) is the standard communication interface for languages: the one way in which a host and an evaluator talk, whatever the language. Checked against version 1.0.1 of the repository on 31 December 2026.

## Terms

- **Host**: an environment from which runners are created, such as the browser frontend, a command line, or the [grader](./grader).
- **Runner**: an environment where user code runs.
- **Evaluator**: a program that processes user code and produces the results.
- **Channel**: a named, bidirectional data stream between a host and a runner.
- **Chunk**: a piece of user code that belongs to no file (for example a line typed in the REPL).
- **Plugin**: a program loaded on demand that can receive messages and send on declared channels.

## How the parts fit

The host creates a `Conduit` for a Web Worker (or a worker thread) and registers a host plugin; the runner's entry file creates its own `Conduit` and registers the runner plugin with the evaluator (`initialise(MyEvaluator)`). The standard output channel (`__stdio`) carries output, results, errors and input, and `__status` carries the status. An evaluator implements `IEvaluator`; the abstract class `BasicEvaluator` needs only `evaluateChunk`, and `evaluateFile` can be overridden. The runner asks its host for files (`requestFile`) and for plugins to be loaded (`hostLoadPlugin`); the frontend answers in `src/features/conductor`.

## The module interface

Modules make no assumption about an evaluator's memory model. The evaluator provides functions with which a module reads, builds and calls values: the standard data types (void, boolean, number, integer, string, empty list, pair, array, closure, opaque, list), some passed as JavaScript values and some as identifiers, and a standard library. Errors thrown by modules and evaluators use the classes in `conductor/common` (such as `EvaluatorRuntimeError` and `EvaluatorSyntaxError`), so that hosts can recognise and show them.

## Using it

The frontend and the evaluators depend on Conductor as the npm package `@sourceacademy/conductor`. To write an evaluator, follow [Writing a language](../slangs/).
