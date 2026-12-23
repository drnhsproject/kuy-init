# kuy-init

An Agent Skill that prepares a project for AI coding agents in one run: it installs a rules folder, registers it in
`AGENTS.md`, keeps every agent document wikilinked, and builds a compact symbol index so agents can find code without
reading whole files.

*Kuy* is Indonesian slang for "let's go".

It is a plain `SKILL.md` folder (plus scripts that need only Python 3), so it works with any agent that supports Agent Skills.

```
/kuy-init                         detect, preview, ask once, install
/kuy-init --standard=<text|file>  use your own standard instead of the default
/kuy-init --dry-run               preview only, write nothing, no interview
/kuy-init --yes                   skip the interview and the confirmation question
/kuy-init --local                 ignore via .git/info/exclude instead of .gitignore
/kuy-init --code-analysis=auto|force|skip
/kuy-init --full-standard         existing project: also install the bundled stack and style rules
/kuy-init --domain=<name>         also write the rule carrier of one domain
/kuy-init --domain=<name> --prefix=ORD    rule ID prefix, 2 to 6 capitals or digits (default BC)
```

## Install

With the [`skills`](https://github.com/vercel-labs/skills) CLI (works for Claude Code, Codex, Cursor, Gemini CLI and other agents):

```bash
npx skills add drnhsproject/kuy-init
```

Or manually, by copying the skill folder into your agent's skills directory:

```bash
git clone https://github.com/drnhsproject/kuy-init.git
# Claude Code, available in every project
cp -R kuy-init/skills/kuy-init ~/.claude/skills/
# or only for one project
cp -R kuy-init/skills/kuy-init <your-project>/.claude/skills/
```

Requirements: Python 3.9 or newer and git. Restart the agent session after installing, then run `/kuy-init` inside the project you want to prepare.

## What happens when you run it

1. **Detect.** It checks whether the project is new (no manifest and only documentation or repository meta files, even with commits) or existing, and which stack (manifests up to 3 folders deep, so monorepos count), folders, configs and commit style it has.
2. **Choose the rule source.** Your own standard if you gave one, otherwise the project's existing conventions (existing code), otherwise the bundled neutral standard (new project).
3. **Interview (new project only).** It asks about stack, architecture, testing and git workflow, one question each, with a recommended answer and a `Leave neutral` option. Each answer becomes a draft of the matching bundled rule; a topic you leave neutral keeps the neutral rule. Skipped with `--standard`, `--yes`, `--dry-run`, on an existing project, and when those four rules are already installed.
4. **Preview and ask once.** It shows exactly which files it will create and which it will leave alone, and whether each topic came from your answer or the bundled standard. Nothing is written until you confirm (skipped with `--yes`; `--dry-run` stops here).
5. **Install.** It creates `.agents/` with the rules, helper scripts and symbol index, adds a managed block to `AGENTS.md`, and appends `.agents/` and `AGENTS.md` to `.gitignore`.
6. **Verify.** It checks that every doc is wikilinked, spot-checks the symbol index against the source, and confirms your old `AGENTS.md` text is intact.
7. **Report and stop.** It summarizes what was created and kept. It never commits, pushes or deletes.

After that, any agent that opens the project reads `AGENTS.md`, follows the linked rules, and uses `.agents/code-analysis/` to find functions and classes with `grep` instead of reading whole files.
Re-running is safe: rule files you edited are kept, the rest is refreshed.

## Where the rules come from

| Project | Rules |
|---|---|
| New, no instruction | A neutral bundled standard (14 short rules: stack, coding, architecture, folders, workflow, testing, performance, documentation, exceptions, security and data, tracking, UI best practices, code analysis, wikilinks). Stack and layout are filled from what is detected. Before writing, it interviews you on stack, architecture, testing and git workflow (skipped with `--yes`); each answered topic gets your answer in its rule, and a topic left neutral keeps the bundled text. |
| New, you give a standard | Your wording wins; the bundled rules only fill the topics you did not cover. |
| Existing (brownfield) | The project's own conventions, read from its configs, CI, contribution guide, commit history and a small sample of the source code (at most 5 files per language, 20 in total), written as descriptive rules. Only process rules (documentation, exceptions, tracking, code analysis, wikilinks) come from the template; the installer enforces this unless you pass `--full-standard`. |

All rules are plain Markdown owned by you after install; edit them freely. Re-running the skill never overwrites a file
you edited (a hash manifest in `.agents/.kuy-init.json` tells it apart).

## What it writes

- `.agents/rules/*.md`, `.agents/scripts/{wikilinks,code-index}.py`, `.agents/code-analysis/`, `.agents/.kuy-init.json`
- `AGENTS.md`: created, or extended with a managed block; your existing text is untouched
- `.gitignore`: `.agents/` and `AGENTS.md` appended (skipped for anything git already tracks, and `.agents/` is not ignored when it already holds your own files, such as skills; an `AGENTS.md` you already had is not ignored either)

It never changes your source, configs or lockfiles, and never commits or deletes. Because `.agents/` is ignored by
default, teammates do not receive the rules unless they run the skill too or you remove the lines from `.gitignore`.

## Domain carrier

`/kuy-init --domain=sales-order --prefix=ORD` writes `.agents/rules/domain-sales-order.md`: who decides, the domain's
language, what it owns, what it must never do, and what is still open. It is written only on request. The agent fills it
from your statements only; every gap stays `[NEEDS CLARIFICATION: …]`. A filled rule looks like this:

```markdown
## ORD-001 — Only the sales order domain changes an order's status
Severity: HIGH
Forbidden: update the order status from billing
Prefer: publish a payment event and let sales order decide
```

## Wikilinks

Every `.md` under `.agents/` must be reachable from its folder hub, and hubs from `AGENTS.md`. Skill folders (`skills/`, or any
folder with a `SKILL.md`) are left alone.
`python3 -I .agents/scripts/wikilinks.py` regenerates the hubs; `--check` exits 1 when anything is orphaned or stale, or a link
points to no file.

## Code analysis

`python3 -I .agents/scripts/code-index.py` writes one line per function, method, class, type, enum and constant:
`name | kind | path:line | signature | doc`, split per directory, incremental by file hash.
Search it with `grep -n -i "<name>" .agents/code-analysis/*.md`. Python is parsed exactly; TypeScript/JavaScript, PHP, Go,
Java, Kotlin, C#, Rust, Ruby and Swift use best-effort patterns. Files git ignores and dependency folders are not indexed. When graphify is installed with a graph, the index is
skipped unless you pass `--force`.

## Tests

`evals/triggers-kuy-init.json` holds trigger queries; run `python3 evals/run-triggers.py evals/triggers-kuy-init.json`
(drives the `claude` CLI; billed sessions). `evals/fixtures/` holds a small mixed-language project for the scripts.
Installer tests: `python3 -m unittest discover -s evals -p 'test_*.py'`.

MIT licensed.
