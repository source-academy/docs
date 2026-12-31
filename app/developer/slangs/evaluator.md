# The evaluator

How Conductor connects a language to the frontend, and what an evaluator has to do. Checked against `conductor` 1.0.1, the frontend (`src/features/conductor`, `src/commons/sagas`) and `py-slang` on 31 December 2026.

## The parts

- The **host** is the program that runs code: the frontend in the browser, or the [grader](../architecture/grader) under Node.
- The **runner** is where your code runs: a Web Worker, or a worker thread.
- A **conduit** is each side's end of the link between them.
- A **channel** is a named line of messages on the conduit.
- A **plugin** is a class registered on a conduit that uses one or more channels.

Conductor itself is two plugins: `RunnerPlugin` in the worker and a host plugin (`BasicHostPlugin`) in the host. `RunnerPlugin` creates your **evaluator** and gives it itself as `this.conductor`.

The package is [`@sourceacademy/conductor`](https://www.npmjs.com/package/@sourceacademy/conductor). Its repository documents the interface in [Working with conductor](https://github.com/source-academy/conductor/blob/main/docs/development.md).

## A minimal evaluator

This language has numbers and variables. An entry is a list of lines such as `x = 3` or `x`. It needs `@sourceacademy/conductor`, and Rollup with its TypeScript and node-resolve plugins to build it. The editor plugin that it registers is in [Editor support](./editor-support); leave out that import and call until you have written it.

`src/MyEvaluator.ts`:

```ts
import { EvaluatorRuntimeError } from "@sourceacademy/conductor/common";
import {
  BasicEvaluator,
  type IRunnerPlugin,
} from "@sourceacademy/conductor/runner";

import { registerAutoCompletePlugin } from "./editor";

export class MyEvaluator extends BasicEvaluator {
  // the state that REPL entries share
  private readonly variables = new Map<string, number>();

  constructor(conductor: IRunnerPlugin) {
    super(conductor);
    registerAutoCompletePlugin(conductor);
  }

  async evaluateChunk(chunk: string): Promise<number | undefined> {
    try {
      let value: number | undefined;
      for (const [index, line] of chunk.split("\n").entries()) {
        if (line.trim() === "") continue;
        value = this.evaluateLine(line.trim(), index + 1);
      }
      return value; // BasicEvaluator sends it: do not call sendResult too
    } catch (error) {
      // An error that escapes ends the REPL session and its message is lost.
      this.conductor.sendError(error as EvaluatorRuntimeError);
      return undefined;
    }
  }

  private evaluateLine(line: string, lineNumber: number): number {
    const [, name, text] = /^(?:(\w+)\s*=\s*)?(\w+)$/.exec(line) ?? [];
    const value = /^\d+$/.test(text ?? "")
      ? Number(text)
      : this.variables.get(text);
    if (value === undefined) {
      const error = new EvaluatorRuntimeError(
        `Line ${lineNumber}: cannot evaluate "${line}"`,
      );
      throw Object.assign(error, { line: lineNumber, column: 0 });
    }
    if (name) this.variables.set(name, value);
    this.conductor.sendOutput(`${name ?? text} is ${value}`);
    return value;
  }
}
```

`src/index.ts`, the entry point:

```ts
import { initialise } from "@sourceacademy/conductor/runner";

import { MyEvaluator } from "./MyEvaluator";

initialise(MyEvaluator);
```

`rollup.config.js`:

```js
import nodeResolve from "@rollup/plugin-node-resolve";
import typescript from "@rollup/plugin-typescript";

export default {
  input: "src/index.ts",
  output: { file: "dist/index.js", format: "iife" },
  plugins: [nodeResolve({ browser: true }), typescript()],
};
```

### The bundle is one file

The frontend downloads the file at the evaluator's URL and starts a worker from a `blob:` copy of it. So:

- Bundle everything into one script. A relative `import` in it cannot be resolved.
- Do not find other files relative to `self.location` or `import.meta.url`, which are the `blob:` address. Use absolute URLs.
- A file that fails while it loads fails before Conductor is connected, and no error reaches the learner. Try the built file, not only the sources.

### One entry file for each variant

A sublanguage, or another way of running the same language, is its own file. `py-slang` and `js-slang` have a base class that takes the chapter and a subclass for each chapter, and build one bundle from each.

## What happens in a run

1. The host creates the worker. Your entry file calls `initialise`, which creates the conduit and `RunnerPlugin`, which creates your evaluator.
2. The two sides shake hands. The evaluator's constructor asks for its plugins with `hostLoadPlugin`.
3. On Run, the host calls `startEvaluator("/main.py")`, with the name of the entry file.
4. `BasicEvaluator` asks for that file with `requestFile` and passes it to `evaluateFile`, which calls `evaluateChunk`.
5. Output, errors and the result go to the host, and the status `EVAL_READY` says that the evaluator waits.
6. Each REPL entry arrives as a chunk: the status is `RUNNING` while `evaluateChunk` runs it, then `EVAL_READY` again.

The frontend creates the worker, and so the evaluator, before the learner presses Run: highlighting and completion come from it. **Do no work for a run in the constructor** beyond what the editor and the run need, and make heavy loading (a WebAssembly runtime, say) lazy.

Stop ends the worker (`terminate`), so an evaluator needs no code to interrupt itself. The next Run starts a new evaluator.

## The channels

You use these through the methods of `this.conductor`, not directly.

| Channel      | Carries                                                |
| ------------ | ------------------------------------------------------ |
| `__service`  | The handshake, and the name of the entry file          |
| `__file_rpc` | `requestFile`                                          |
| `__chunk`    | REPL entries, from the host                            |
| `__stdio`    | Output, results, errors and input requests; input back |
| `__status`   | Status changes                                         |
| `__plugin`   | `hostLoadPlugin` and `hostQueryPluginResolutions`      |

Each runner-to-host message on `__stdio` has a `kind`, so the four keep their order. Status has its own channel and can arrive first; it carries the number of messages sent before it, and the host waits for them.

Host and evaluator are deployed separately. When they connect, each says which protocol version it speaks and which is the oldest it accepts, so an evaluator built on an incompatible version fails with a `ConductorConnectionError`. The current protocol version is 1.

## What the evaluator calls

| Call                             | Use                                                                                               |
| -------------------------------- | ------------------------------------------------------------------------------------------------- |
| `sendOutput(text)`               | Text that the program prints. The frontend shows each call as its own entry, so send whole lines. |
| `sendResult(value)`              | `BasicEvaluator` calls it with what `evaluateChunk` returns                                       |
| `sendError(error)`               | An error                                                                                          |
| `requestInput(prompt)`           | Waits for a line of input (the frontend shows a dialog)                                           |
| `tryRequestInput()`              | Input that has already arrived, or `undefined`, without waiting                                   |
| `requestFile(name)`              | The content of a file of the workspace                                                            |
| `updateStatus(status, isActive)` | `BasicEvaluator` does this for you                                                                |
| `registerPlugin(class, ...args)` | Adds a runner plugin                                                                              |
| `hostLoadPlugin(id)`             | Asks the host for the web half of a plugin                                                        |

## Errors

- Catch what a program can cause in `evaluateChunk`, and report it with `sendError`. If it escapes, the status becomes `ERROR`, the frontend ends the session, and `BasicEvaluator` sends no error of its own.
- Use the classes of `@sourceacademy/conductor/common`, such as `EvaluatorSyntaxError` and `EvaluatorRuntimeError`, or subclass `ConductorError`.
- Give the error numeric `line` and `column` properties (lines from 1). The host runs a course's prepended code and the learner's program as one, and uses `line` to subtract the prepended lines. If the message quotes the line, write it as `Line 3:`, `at line 3` or `(line 3,` so that the host can correct it too.
- The message is what the learner reads. Say what is wrong in the learner's terms.

## The REPL

The [behaviour that learners are told to expect](../../learner/repl) is part of the contract:

- Keep the state in the evaluator object: `evaluateChunk` is called once for each entry.
- An entry with an error that is found before running leaves the state as it was.
- After a runtime error, keep the changes made before it, and accept further entries.

If every run is a whole program and nothing is kept, set `replInput: false` in the directory entry, and the frontend offers no REPL input.

If work goes on after `evaluateChunk` has returned (a timer, an animation), call `beginPendingWork()` when you schedule it and `endPendingWork()` when it is done, so that the host does not take the run as finished.

## Files, breakpoints and local imports

`BasicEvaluator` fetches the entry file and passes its name to `evaluateFile(fileName, content)`, which by default calls `evaluateChunk(content)`. Override it to know the file's name, which a program with imports of local files needs; get the other files with `requestFile`.

The lines with breakpoints are in a virtual file, `/__run_config__`. See [the run configuration](../writing-a-visualizer-plugin#_3-the-evaluator).

## Modules

[Modules](../architecture/plugins-and-modules) are written once for all languages, so they know nothing of your values. To support `import`:

1. Implement `IDataHandler` (`@sourceacademy/conductor/types`): how a module makes, reads and calls pairs, arrays, closures and the other data types. Set `hasDataInterface` on the object that has these methods.
2. Register `ModuleLoaderRunnerPlugin` (`@sourceacademy/runner-module-loader`) with that object.
3. Turn the language's `import` into a call of the loader, and the module's exports into names of your language.

Check the types of the arguments of your closures when a module calls them: a bare identifier does not tell what it is. The data types and the standard library are described in [the module interface](https://github.com/source-academy/conductor/blob/main/docs/development.md#module-interface); `GenericDataHandler` in [`py-slang`](https://github.com/source-academy/py-slang/tree/main/src/conductor) is an implementation.

## Checklist

- [ ] A program's output, result and errors appear, with the right line numbers.
- [ ] A REPL entry sees the names of the program and of earlier entries.
- [ ] An error in an entry does not end the session.
- [ ] A syntax error is reported, not thrown.
- [ ] `input`, if the language has it, waits for the learner.
- [ ] The built bundle works, not only the tests of the sources.

## Testing without a browser

Test the language itself as any library, apart from Conductor. To test the evaluator with Conductor, connect a subclass of `BasicHostPlugin` to the built bundle over a `Conduit` in a Node worker thread, send it a program and a few entries, and compare the output, the errors and the statuses. The [grader](https://github.com/source-academy/grader/blob/main/src/conductorGrader.ts) is such a host.
