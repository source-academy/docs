# The REPL

The REPL, on the right of the editor, runs what you type in it on top of the program that you last ran. This page describes how it behaves. The Python examples apply in the same way to the other languages.

## A session

**Run** starts a new session: it runs the program in the editor, without anything left over from earlier runs. Each entry in the REPL then runs in that session:

- It can use the names that the program and earlier entries declared.
- A function sees the current value of a name of the program, also one that a later entry changed.
- Earlier code is not run again, so its output does not appear again.

For example, after running this program

```python
x = 10
print("setup")
```

the entry

```python
x = x + 1
print(x)
```

prints `11`, and a following `print(x)` prints `11` again. `setup` is printed only once, by **Run**.

To start over, press **Run** again. Changes in the editor reach the REPL only then.

## Errors

An error does not end the session. What is left behind depends on when the error is found.

**Before the entry runs**, for example a syntax error or a name that is not declared anywhere: nothing of the entry is run, so the session is as it was before. For example, this entry does not change `x`, because `y` is not declared:

```python
x = 0
print(y)
```

**While the entry runs**, for example a division by zero or a recursion that goes too deep: the entry stops at the error. What it did before the error stays done. This entry leaves `x` with the value `0`:

```python
x = 0
1 / 0
x = 99
```

If the REPL no longer responds after an error, press **Run** to start a new session.

## Differences from Python's own REPL

Python finds an undeclared name only when it reaches it, so in Python the first example under [Errors](#errors) would set `x` to `0` before reporting the error. In Source Academy, the whole entry is rejected.

The exception is **Python Full**, which runs real Python and behaves as Python does here: the entry runs up to the undeclared name, and what it did before stays done.
