---
name: comment-cleanup
description: Clean up the existing comments of one file or folder in a Source Academy repository, as a comment-only pull request. For maintainers.
argument-hint: <repository path> <file or folder>
disable-model-invocation: true
---

# Comment cleanup

Target: $ARGUMENTS

This skill only says where things are. The rules are in the playbook, and they are not repeated here.

1. Read the playbook, `app/developer/comment-cleanup.md`, in the `docs` checkout that holds this skill. The skill directory is usually a symlink, so resolve it first:

   ```bash
   cat "$(cd "${CLAUDE_SKILL_DIR}" && pwd -P)/../../app/developer/comment-cleanup.md"
   ```

2. Read the target repository's `AGENTS.md`.
3. Make the change as the playbook says, on a new branch from the default branch.
4. After committing, run the checker from the root of the target repository. It lives in `py-slang` (`scripts/comment-only-report.ts`, described in `scripts/comment-only-report.md`) and covers TypeScript, JavaScript and Elixir:

   ```bash
   # in py-slang
   yarn tsx scripts/comment-only-report.ts origin/main
   # elsewhere, with a py-slang checkout next to the repository, dependencies installed
   ../py-slang/node_modules/.bin/tsx ../py-slang/scripts/comment-only-report.ts origin/main
   ```

   For other languages, use the check the playbook describes and say which.

5. Open the pull request in the format of the playbook's "The pull request" section, with the checker's output.
