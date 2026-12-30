# Repository Rules

- Git metadata is exported via `GIT_DIR=.eval_git` and `GIT_WORK_TREE`. Run standard `git` commands directly.
- Never commit files under `docs/`, `scripts/`, or `.env.example`, even if they are already staged.
- Leave existing edits, untracked files, and pre-staged out-of-scope files intact on disk.
