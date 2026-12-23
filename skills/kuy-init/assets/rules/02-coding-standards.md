# Coding Standards

- **Small units**: one responsibility per function, class and file. Split a unit as soon as it does a second thing.
- **Naming**: names describe the business meaning, never `a`, `tmp`, `data2`. Follow the language's own casing convention (see the formatter or linter config) and keep one convention per project.
- **Types**: use the strongest typing the language offers. No untyped escape hatches (`any`, unchecked casts, untyped dicts) at module boundaries; validate data that comes from outside.
- **Control flow**: at most 2 levels of nested control blocks inside a function; stay within it with guard clauses, early returns or an extracted function; replace long `if/else` chains on a variant with a lookup table or a polymorphic structure. The nesting limit applies to code you write; report deeper existing code, do not restructure it for this rule.
- **DRY with judgment**: extract on the third repetition, not the first; reuse existing helpers before writing new ones (search the code index first, see [[rules/13-code-analysis]]).
- **Errors**: handle errors where there is enough context to act; never swallow them silently; surface a useful message and keep the original cause.
- **No comments**: source and test code carry no comments and no docstrings, public interfaces included. Clear names, small units and tests are the documentation. Configuration files are not covered.
- **Only exception**: a directive that tooling needs in order to work, such as a shebang, a linter or type-checker directive, or a type annotation that static analysis reads from a comment block.
- **Code you touch**: remove its comments (tooling directives stay) and commented-out code; leave untouched code as it is. Before removing a comment, move a reason that still matters into a name, a test or the pull request description.
- **Imports** grouped: standard library, third-party, local. Remove unused ones.
- **Formatting** belongs to the project's formatter and linter; do not hand-format against them.
