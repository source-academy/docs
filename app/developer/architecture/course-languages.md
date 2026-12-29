# Course languages

A course chooses what its users can select out of the [language directory](./directories): languages, evaluators, tools and textbooks, arranged in **menu groups**. The directory says what exists; the course configuration says what is offered. What an educator does with it is in [Languages of your course](../../educator/languages). Checked against the frontend and the backend on 29 December 2026.

## The configuration

The backend stores one JSON value per course, `courses.language_config`:

```json
{
  "version": 1,
  "languages": [
    {
      "id": "python4",
      "name": "Python §4",
      "textbook": true,
      "evaluators": [{ "id": "python4Py2js", "name": "Default" }],
      "tools": [{ "plugin": "cse-machine", "name": "CSE Machine" }]
    }
  ],
  "groups": [{ "id": "g_k3x9", "name": "Python", "languages": ["python4"] }]
}
```

- `id` of a language and of an evaluator, and `plugin` of a tool, are ids of the directory. The names are the course's own.
- The order of `evaluators`, `tools`, `groups` and of the ids in a group is the order on screen. The first evaluator is the default.
- `groups` are the menu groups. A group's `id` is made by the frontend and never changes, because saved programs are filed under it.
- There are three states. `null`: the course was never configured and offers everything. Empty `languages` and `groups`: the course offers nothing, which is how a new course starts. Otherwise: the course offers what is listed.

The configuration can only select, rename, order and group. It cannot add a language or change where an evaluator or a plugin is loaded from.

## Backend

The value is part of the course configuration that the frontend receives, under `languageConfig`. A course admin writes it as a whole with `PUT /v2/courses/{course_id}/admin/config`; the last write wins.

`Cadet.Courses.LanguageConfig` checks the **structure** only: the exact keys, the format of ids, the length of names, size limits, that every offered language is in a menu group and that menu groups list only offered languages. The backend does not read the language directory, so it does not check that an id exists, and a deployment can use any directory.

## Frontend

| Code                                                   | What it does                                                       |
| ------------------------------------------------------ | ------------------------------------------------------------------ |
| `src/features/directory/languageMenu.ts`               | The menu groups, from the directory and the configuration          |
| `src/features/directory/courseLanguages.ts`            | What the configuration lets a user choose                          |
| `src/features/directory/programKey.ts`                 | Which menu group's program the editor holds                        |
| `src/commons/sagas/LanguageDirectorySaga.ts`           | The selected language and evaluator, and the switching of programs |
| `src/features/adminPanel/subcomponents/languagesPanel` | The **Languages** tab of the Admin Panel                           |

**Choice, not execution.** The full directory stays loaded. The configuration filters the menus, the default selection, the tool tabs and the textbook pages. A language that an assessment, a share link or a textbook snippet names still runs, offered or not; where no evaluator is named, the course's default is used. Keep new code to this rule: filter where a user chooses, not where a program runs.

**Ids that the directory does not have** are ignored. If none of a language's chosen evaluators exists any more, all of its evaluators are offered.

**Without a configuration** (a visitor who is not logged in, or a course with `null`), every language of the directory is offered, grouped by the first word of its name, under ids of the form `default:Python`.

**Saved programs.** The browser keeps one Playground program per menu group. The program shown is that of the chosen menu group if it contains the selected language, else of the first one that does; a language in no menu group has a program of its own.

**The default language** is the course's `sourceChapter`, a 1-based position in the directory despite its name, set in Ground Control. It applies if the course offers that language; otherwise the first language of the menu does.

**Tool tabs** are filtered twice: the placeholders that the frontend shows from the plugin directory, and the tabs that loaded plugins register themselves.

## Deployments

A deployment does not need a language directory of its own to restrict what a course sees: that is the course's configuration. `directory.language.url` (see [Frontend](./frontend)) is for offering languages that the common directory does not have, such as one under development.
