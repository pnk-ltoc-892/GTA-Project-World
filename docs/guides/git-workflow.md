# Git workflow

Set on 2026-12-27, when the owner asked for a separate branch for each major task.

## Branches

| Branch | Use |
|---|---|
| `main` | Finished work the owner has approved. Never work on it directly |
| `region/<number>-<name>` | One region or one new city, such as `region/1-los-santos-extension` |
| `tool/<name>` | A tool or survey that isn't part of one region |
| `fix/<name>` | A repair to something already in `main` |
| `docs/<name>` | Larger changes to documents only |
| `phase/...` | Earlier work, all contained in `main`. Kept as history; don't add to them |

## Steps for a major task

1. Start from an up-to-date `main`: `git switch main`, `git pull --ff-only`, `git switch -c region/2-half-built-city`.
2. Commit in small, complete steps, each with one subject and passing tests. The first line says what the commit does.
3. Push the branch as a backup.
4. When the owner has approved the result in game, update the documents on the branch, [LEARNINGS.md](../LEARNINGS.md) included, and run all tests.
5. Merge with `git merge --no-ff <branch>`, so the region stays visible in the history. Tag it, such as `region-1`, and push `main` with the tag.
6. Start the next branch from the new `main`.

## Rules

- **Ask first:** commit, push and merge only when the owner asks. Force-push only with approval.
- **Author:** the owner is the only author. No co-author or AI lines in commits or pull requests.
- **Never commit** anything from `root/`, `game/`, `analysis/`, `data/` or `artifacts/`, game art or personal details. The repository is public. `.gitignore` lets only chosen file types in; don't force past it.
- **Before a commit:** run the tests and look at the list of files.
- **Before switching branches:** commit or finish open work, and check that no other session is working in this folder.
- **The game is not in Git.** Switching branches doesn't change what is installed in `root/`. Releases build on each other, so build only one region at a time, and roll its releases back before dropping its branch.

## Versions of the game

A version is a Git tag together with a download of the game, because the game isn't in Git.

1. The owner approves the state of the game.
2. `tools/pe_v1.py record` writes the checksums into `config/v1_files.json`; commit it.
3. `tools/pe_v1.py pack archive/<version>` (a new folder: the same one would overwrite the older packs) makes `project-eagle-v1.zip` (the game) and `project-eagle-work-pack.zip` (working data). Rename them for the version and keep two copies.
4. Tag the commit, such as `v1.1`.
