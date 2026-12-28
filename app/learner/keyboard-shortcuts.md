# Keyboard shortcuts

The shortcuts of the Source Academy editor and REPL. On a Mac, use <kbd>Command</kbd> where the table says <kbd>Ctrl</kbd>, unless the Mac column says otherwise.

## In the editor

These work while the editor has the keyboard focus: click in it first.

| Windows and Linux                                 | Mac                                                  | Action                                                                              |
| ------------------------------------------------- | ---------------------------------------------------- | ----------------------------------------------------------------------------------- |
| <kbd>Shift</kbd> + <kbd>Enter</kbd>               | <kbd>Shift</kbd> + <kbd>Enter</kbd>                  | Run the program, like the Run button.                                               |
| <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>S</kbd> | <kbd>Command</kbd> + <kbd>Shift</kbd> + <kbd>S</kbd> | Share: open the Share popover and generate the link (Playground, on a wide screen). |

The Share shortcut opens the same popover as the Share button. In it, click **Get Link**, and then the copy button.

A language can add shortcuts of its own, for example for looking at a name in your program. They are described in the documentation of the language, which the welcome message in the REPL links to. In the Playground, the **Shortcuts** button next to the Share button lists the shortcuts of the editor, including those of the language that you have selected.

## In the REPL

For what an entry can use and what an error leaves behind, see [The REPL](./repl).

| Key                                 | Action                                                                                                                                               |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| <kbd>Shift</kbd> + <kbd>Enter</kbd> | Run what you typed.                                                                                                                                  |
| <kbd>Enter</kbd>                    | Start a new line, so that you can enter several lines at once.                                                                                       |
| <kbd>Up</kbd> and <kbd>Down</kbd>   | Recall the previous and the next entry. In an entry of several lines they first move between its lines, and recall only from the first or last line. |

A recalled entry has the cursor at its end.

## Editor key bindings

The editor can behave like Vim or Emacs. Choose it in **Settings**, under **Editor Binding**. The choice is kept in your browser.

## Shortcuts of the Ace editor

The editor is [Ace](https://ace.c9.io/). It brings its own shortcuts, which work in Source Academy too. The most useful:

| Windows and Linux                                                         | Mac                                                                          | Action                                         |
| ------------------------------------------------------------------------- | ---------------------------------------------------------------------------- | ---------------------------------------------- |
| <kbd>Ctrl</kbd> + <kbd>Space</kbd> (or <kbd>Alt</kbd> + <kbd>Space</kbd>) | <kbd>Ctrl</kbd> + <kbd>Space</kbd> (or <kbd>Option</kbd> + <kbd>Space</kbd>) | Show suggestions for the text at the cursor.   |
| <kbd>Ctrl</kbd> + <kbd>/</kbd>                                            | <kbd>Command</kbd> + <kbd>/</kbd>                                            | Comment or uncomment the selected lines.       |
| <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>/</kbd>                         | <kbd>Command</kbd> + <kbd>Shift</kbd> + <kbd>/</kbd>                         | Comment or uncomment the selection as a block. |
| <kbd>Ctrl</kbd> + <kbd>]</kbd> and <kbd>Ctrl</kbd> + <kbd>[</kbd>         | <kbd>Ctrl</kbd> + <kbd>]</kbd> and <kbd>Ctrl</kbd> + <kbd>[</kbd>            | Indent and outdent the selected lines.         |
| <kbd>F2</kbd>                                                             | <kbd>F2</kbd>                                                                | Fold or unfold the block at the cursor.        |

Ace's [full list of default shortcuts](https://github.com/ajaxorg/ace/wiki/Default-Keyboard-Shortcuts) has many more.
