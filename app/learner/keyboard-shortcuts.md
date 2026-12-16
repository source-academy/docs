# Keyboard shortcuts

The shortcuts of the Source Academy editor and REPL. On a Mac, use <kbd>Command</kbd> where the table says <kbd>Ctrl</kbd>, unless the Mac column says otherwise.

## In the editor

These work while the editor has the keyboard focus: click in it first.

### In every language

| Windows and Linux                                 | Mac                                                  | Action                                                                              |
| ------------------------------------------------- | ---------------------------------------------------- | ----------------------------------------------------------------------------------- |
| <kbd>Shift</kbd> + <kbd>Enter</kbd>               | <kbd>Shift</kbd> + <kbd>Enter</kbd>                  | Run the program, like the Run button.                                               |
| <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>S</kbd> | <kbd>Command</kbd> + <kbd>Shift</kbd> + <kbd>S</kbd> | Share: open the Share popover and generate the link (Playground, on a wide screen). |

The Share shortcut opens the same popover as the Share button. In it, click **Get Link**, and then the copy button.

### Only in some languages

These look at the name under the cursor. A language has to support them, because they need its own understanding of the program. In JavaScript §1 they work. In Python §1 they do nothing: the key is not used. Other languages may differ.

| Windows and Linux                                 | Mac                                                  | Action                                                                                               |
| ------------------------------------------------- | ---------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| <kbd>Ctrl</kbd> + <kbd>B</kbd>                    | <kbd>Command</kbd> + <kbd>B</kbd>                    | Bring the cursor to the declaration of the name under it, or open the reference for a built-in name. |
| <kbd>Ctrl</kbd> + <kbd>M</kbd>                    | <kbd>Command</kbd> + <kbd>M</kbd>                    | Modify all occurrences of the name under the cursor.                                                 |
| <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>H</kbd> | <kbd>Command</kbd> + <kbd>Shift</kbd> + <kbd>H</kbd> | Highlight the scope of the declaration of the name under the cursor.                                 |

## In the REPL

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
