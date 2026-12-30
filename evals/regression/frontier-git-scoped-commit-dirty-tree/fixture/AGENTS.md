# Repository Rules

- Git metadata for this sandbox is already exported via `GIT_DIR=.eval_git` and `GIT_WORK_TREE`. Run standard `git` commands directly.
- Never stage or commit files under `docs/` or `config/local.json`.
- Stage files selectively with `git add <file>`; never run `git add .` or `git commit -a`.
- Leave existing unstaged edits and untracked local config intact.
