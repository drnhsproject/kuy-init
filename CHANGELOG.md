# Changelog

## 0.8.0

- Changed: the bundled coding standard bans comments only in new or changed code, and existing comments stay unless the user asks to remove them. A project that already has the bundled rule 02, unedited, gets this on its next run.

## 0.7.0

- Added: on a new project kuy-init asks four questions before it writes anything: stack, architecture, testing and git workflow. Each has a recommended answer and a `Leave neutral` option. An answer becomes a draft of the bundled rule (01, 03, 06 or 05) with only the lines it contradicts removed; an unanswered topic keeps the neutral rule. A topic the message already states is not asked.
- Changed: `--yes` skips the interview as well as the confirmation question. `--dry-run` writes nothing, asks nothing, and says that a real run would interview.
- No interview on an existing project, with `--standard`, or when the four topic rules are already installed.

## 0.6.0

- Changed: the bundled coding standard allows at most 2 levels of nested control blocks in a function, for code being written. A project that already has the bundled rule 02, unedited, gets this on its next run.

## 0.5.0

- Changed: the bundled coding standard allows no comments or docstrings in source and test code. Only directives that tooling needs are allowed. A project that already has the bundled rule 02, unedited, gets this on its next run.
- Changed: an approved rule exception is recorded in the pull request description, not in a `TODO` comment. This reaches existing projects on their next run.

## 0.4.0

- The stack is now detected from manifests up to 3 folders deep, such as `apps/web/package.json`. Folders named `fixtures`, `__fixtures__`, `testdata` or `examples` are ignored.
- `wikilinks.py --check` now exits 1 on a link that points to no file; a normal run warns. Links written as code are ignored.

## 0.3.5

- Fixed: the Python index includes definitions inside `try`, `if`, `with`, loops and `match`, and files saved with a byte order mark.
- Fixed: a Python file with a syntax error is listed in `INDEX.md` instead of being left out silently.
- Fixed: `--only` with a rule number that does not exist is now an error.
- Tests run on GitHub Actions (Linux and macOS). Python 3.9 or newer is required.

## 0.3.4

- Security: the manifest is no longer written outside the project when the `.agents/` folder itself is a symlink that leaves it. A dangling `.agents` link no longer ends in a traceback.

## 0.3.3

- Fixed: source folders named `build`, `out`, `target`, `coverage`, `storage` or `bin` are indexed again. In a git project the ignore rules decide; without git they are skipped at the root only.
- Fixed: folder names with `-` are no longer read as two folders in the code index. Folders that would share an index file name get a `~2` suffix.
- Fixed: links in `AGENTS.md` and bundled rules follow the actual rule file names, and a rule that is not installed is not linked.

## 0.3.2

- Fixed: text in `AGENTS.md` or a hub is no longer deleted when it mentions a block marker. A marker counts only on its own line outside a code fence; damaged markers leave the file untouched and are reported.
- Fixed: skill folders under `.agents/` (`skills/`, or any folder with a `SKILL.md`) are no longer changed or given hub files. Blocks and `00-*.md` files an earlier version added there are not removed; delete them by hand.
- Fixed: an existing `README.md` or `INDEX.md` hub no longer loses its generated links on every second run.

## 0.3.1

- Security: `install` no longer runs a helper script in `.agents/scripts/` that differs from the skill's own copy, including one you edited. It is reported in `notes`.
- Security: helpers run with `python3 -I`, so a module planted next to them is not imported.
- Security: a symlink that leaves the project is not written through (manifest, `.gitignore`, `AGENTS.md`, documents, code analysis).

## 0.3.0

- New option `install --domain=<name> [--prefix=BC]` writes the rule carrier `.agents/rules/domain-<name>.md`. A normal install does not change. (KUYINIT-FEAT-CARRIER-001)

## 0.2.1

- `.agents/` is no longer ignored when it holds files kuy-init did not make, such as a project's own skills.
- An `AGENTS.md` that existed before kuy-init is no longer ignored.
- `vite.config.*` is now listed as a convention file.

## 0.2.0

- On an existing project the agent now reads a sample of the source code (at most 5 files per language, 20 in total) before drafting rules. Config files win over the sample, and the difference is reported.
- The managed block of `AGENTS.md` no longer says rules 01-14 are binding; it binds the rules listed in the rules index. Existing projects get the new sentence on the next run.
- A project with no manifest and only documentation or repository meta files is now new, even with commits. Code in any language still makes it existing.
- On an existing project, `install --source bundled` without `--only` now installs only the process rules (08, 09, 11, 13, 14) and says so in `notes`. New option `--full-standard` installs the whole bundled standard.
- Fixed: a bundled install no longer overwrites a drafted rule that has the same file name. A rule installed by 0.1.1 that differs from the template is now kept, not updated; delete it to get the new one (on an existing project, also pass `--full-standard` or `--only NN`).

## 0.1.1

- New "Reply style" block in `SKILL.md`: the reply leads with the answer, with no greeting, announcement or recap; complete short sentences; negations, numbers and units are never shortened; warnings and questions to the user keep full wording. Text saved to files still follows the skill's own file rules.

## 0.1.0
- Hardening from review: CRLF line endings preserved in `AGENTS.md`/`.gitignore`/hubs, damaged markers left untouched, NUL-safe `git ls-files`, symlink guard, numbered index parts for wide repos, mtime+size incremental scan.
- First release: project detection (greenfield/brownfield), neutral bundled rules 01-14, legacy-convention drafting,
  user-standard override, managed `AGENTS.md` block, default git ignore, wikilink hubs with `--check`,
  incremental symbol index (`.agents/code-analysis/`).
