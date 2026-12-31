# Project Eagle: for every coding agent

Read [CLAUDE.md](CLAUDE.md). It holds the rules, folders and commands for all agents, not only Claude, and leads to the other documents.

Rules for code in this project:

- Python 3.14 with its standard library only. Extend the tool that exists before writing a new one.
- The first line of a tool says what it does and how it is called. Settings go to `config/`, results to `analysis/` or `data/`, never to `root/` except through an install.
- Same input, same output: no unseeded chance.
- A tool that changes the game has a dry run, writes a receipt with checksums, refuses an unexpected state, and can put the old state back.
- Every new check or format gets a test in `tests/`.
- Tell apart what was measured, what was seen in the game, and what is assumed.
