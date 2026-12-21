#!/usr/bin/env python3
"""kuy-init helper: detect the project state and install the .agents/ scaffold safely.

  kuy-init.py detect [--root DIR]
      Print JSON: greenfield/brownfield, stack, layout, legacy-convention files, graphify state.
  kuy-init.py install [--root DIR] [--source bundled|DIR] [--only meta|NN,NN] [--dry-run] [--local] [--no-ignore]
                      [--full-standard] [--code-analysis auto|force|skip] [--domain NAME [--prefix BC]]
      Copy rule files from SOURCE into .agents/rules/, the helper scripts into .agents/scripts/,
      write the managed block of AGENTS.md, ignore .agents/ and AGENTS.md in git, then run the
      wikilink and code-index scripts. Never overwrites a file the user edited (hash manifest in
      .agents/.kuy-init.json) and never touches an existing file outside the managed block.
      Run it first with a DIR of rules you drafted (user standard or legacy rules), then with
      `--source bundled`, which only fills in rule files that are still missing.
      On an existing project, `--source bundled` without `--only` installs the process rules only;
      `--full-standard` installs the whole bundled standard.
      `--domain` also writes the carrier .agents/rules/domain-<name>.md for that domain's rules.

Standard library only. Prints a JSON report.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
BUNDLED_RULES = SKILL / "assets" / "rules"
CARRIER = SKILL / "assets" / "templates" / "domain-carrier.md"
SCRIPTS = ["wikilinks.py", "code-index.py"]
META_RULES = ["08", "09", "11", "13", "14"]  # process rules that never conflict with a legacy stack or style
MANIFEST = ".kuy-init.json"
# a project holding only these, and no manifest, is new: any other file counts, whatever its language
DOC_SUFFIXES = {".md", ".markdown", ".rst", ".adoc", ".txt"}
META_FILES = {".gitignore", ".gitattributes", ".editorconfig", ".gitkeep", ".DS_Store"}
LICENSE_NAMES = {"license", "licence", "copying", "unlicense"}
LICENSE_SUFFIXES = {"", ".mit", ".apache", ".bsd", ".gpl", ".lesser"} | DOC_SUFFIXES
AGENT_DIRS = {".claude", ".codex", ".cursor", ".gemini"}
BLOCK_START, BLOCK_END = "<!-- kuy-init:start -->", "<!-- kuy-init:end -->"
IGNORE_LINES = [".agents/", "AGENTS.md"]
SKIP = {".git", "node_modules", "dist", "vendor", "__pycache__", ".venv", "venv", ".agents", "graphify-out",
        ".next", ".idea", ".vscode"}
ROOT_OUTPUT_DIRS = {"build", "out", "target", "coverage"}  # without git, skipped at the root only
SOURCE_EXT = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte", ".php", ".go", ".java", ".kt",
              ".rs", ".rb", ".cs", ".swift"}
LEGACY_FILES = [".editorconfig", ".prettierrc", ".prettierrc.json", ".prettierrc.js", "eslint.config.js",
                "eslint.config.mjs", ".eslintrc", ".eslintrc.json", ".eslintrc.js", "tsconfig.json", "tsconfig.app.json",
                "pyproject.toml", "setup.cfg", "tox.ini", ".flake8", "ruff.toml", "phpcs.xml", "pint.json",
                "phpunit.xml", ".golangci.yml", "rustfmt.toml", ".rubocop.yml", "CONTRIBUTING.md", "CLAUDE.md",
                "AGENTS.md", "README.md", "Makefile", "package.json", "composer.json", "go.mod", "Cargo.toml",
                "pom.xml", "build.gradle", "Gemfile", "vitest.config.ts", "jest.config.js", "pytest.ini", ".github/workflows",
                "vite.config.ts", "vite.config.js", "vite.config.mjs", "vite.config.mts"]
NODE_HINTS = {"react": "React", "vue": "Vue", "svelte": "Svelte", "next": "Next.js", "nuxt": "Nuxt", "vite": "Vite",
              "express": "Express", "@nestjs/core": "NestJS", "typescript": "TypeScript", "tailwindcss": "Tailwind CSS",
              "bootstrap": "Bootstrap", "vitest": "Vitest", "jest": "Jest", "eslint": "ESLint", "prettier": "Prettier",
              "@tanstack/react-query": "TanStack Query", "axios": "Axios", "zod": "Zod"}
OTHER_MANIFESTS = (("go.mod", "Go"), ("Cargo.toml", "Rust"), ("Gemfile", "Ruby"), ("pom.xml", "Java (Maven)"),
                   ("build.gradle", "Java/Kotlin (Gradle)"))
MANIFESTS = {"package.json", "pyproject.toml", "requirements.txt", "Pipfile", "composer.json",
             *(name for name, _ in OTHER_MANIFESTS)}
MANIFEST_DEPTH = 3  # folders below the root
SAMPLE_DIRS = {"fixtures", "__fixtures__", "testdata", "examples"}  # their manifests are samples, not the stack
PY_HINTS = {"django": "Django", "fastapi": "FastAPI", "flask": "Flask", "pytest": "pytest", "sqlalchemy": "SQLAlchemy",
            "ruff": "Ruff", "black": "Black", "pydantic": "Pydantic"}
PHP_HINTS = {"laravel/framework": "Laravel", "symfony/framework-bundle": "Symfony", "phpunit/phpunit": "PHPUnit",
             "laravel/pint": "Laravel Pint"}


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def git(root: Path, *args: str) -> str | None:
    try:
        proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True)
        return proc.stdout
    except (OSError, subprocess.CalledProcessError):
        return None


def git_z(root: Path, *args: str) -> list[str] | None:
    """Run git with NUL-separated output; returns the entries, or None when git fails."""
    try:
        proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return [e.decode("utf-8", "surrogateescape") for e in proc.stdout.split(b"\0") if e]


def project_files(root: Path) -> list[str]:
    listed = git_z(root, "ls-files", "-z", "-co", "--exclude-standard")
    # an empty list for a folder inside another repository may mean that repository ignores it: walk it then
    if listed is not None and (listed or not (git(root, "rev-parse", "--show-prefix") or "").strip()):
        names = listed
    else:
        walked = (p.relative_to(root) for p in root.rglob("*") if p.is_file())
        names = [str(p) for p in walked if not (len(p.parts) > 1 and p.parts[0] in ROOT_OUTPUT_DIRS)]
    return [n for n in names if not set(Path(n).parts[:-1]) & SKIP]


def manifest_folders(root: Path, files: list[str]) -> list[str]:
    """Folders that hold a manifest: the root first, then nested ones such as `apps/web`."""
    found = {""}
    for name in files:
        path = Path(name)
        folders = path.parts[:-1]
        if (path.name in MANIFESTS and len(folders) <= MANIFEST_DEPTH and not SAMPLE_DIRS & set(folders)
                and (root / path).resolve().is_relative_to(root)):
            found.add(path.parent.as_posix() if folders else "")
    return sorted(found)


def detect_stack(root: Path, files: list[str]) -> list[str]:
    found: list[str] = []

    def add(label: str, source: str) -> None:
        line = f"{label} (from `{source}`)"
        if line not in found:
            found.append(line)

    for folder in manifest_folders(root, files):
        base = root / folder
        prefix = f"{folder}/" if folder else ""
        pkg = base / "package.json"
        if pkg.is_file():
            try:
                data = json.loads(pkg.read_text(encoding="utf-8-sig", errors="replace"))
                deps = {**(data.get("dependencies") or {}), **(data.get("devDependencies") or {})}
                add("Node.js / JavaScript", prefix + "package.json")
                for key, label in NODE_HINTS.items():
                    if key in deps:
                        add(f"{label} {str(deps[key]).lstrip('^~')}", prefix + "package.json")
            except (ValueError, TypeError, AttributeError):  # not the shape npm writes
                add("Node.js", prefix + "package.json")
        for name in ("pyproject.toml", "requirements.txt", "Pipfile"):
            path = base / name
            if path.is_file():
                text = path.read_text(encoding="utf-8", errors="replace").lower()
                add("Python", prefix + name)
                for key, label in PY_HINTS.items():
                    if re.search(rf"\b{re.escape(key)}\b", text):
                        add(label, prefix + name)
        comp = base / "composer.json"
        if comp.is_file():
            add("PHP", prefix + "composer.json")
            text = comp.read_text(encoding="utf-8", errors="replace")
            for key, label in PHP_HINTS.items():
                if key in text:
                    add(label, prefix + "composer.json")
        for name, label in OTHER_MANIFESTS:
            if (base / name).is_file():
                add(label, prefix + name)
    return found


def is_project_content(name: str) -> bool:
    path = Path(name)
    if AGENT_DIRS & set(path.parts[:-1]) or path.name in META_FILES:
        return False
    if path.name == "CMakeLists.txt":
        return True
    # the whole base name must be a license word: `LicenseManager.dart` and `license.c` are code
    if re.split(r"[.-]", path.name.lower())[0] in LICENSE_NAMES and path.suffix.lower() in LICENSE_SUFFIXES:
        return False
    return path.suffix.lower() not in DOC_SUFFIXES


def detect(root: Path) -> dict:
    files = project_files(root)
    sources = [f for f in files if Path(f).suffix.lower() in SOURCE_EXT]
    commits = git(root, "rev-list", "--count", "HEAD")
    stack = detect_stack(root, files)
    brown = bool(stack or any(is_project_content(f) for f in files))
    tops: dict[str, int] = {}
    for name in files:
        parts = Path(name).parts
        if len(parts) > 1:
            tops[parts[0]] = tops.get(parts[0], 0) + 1
    subjects = (git(root, "log", "-30", "--format=%s") or "").splitlines()
    conventional = sum(bool(re.match(r"^(feat|fix|docs|refactor|test|chore|perf|build|ci|style)(\(.+\))?!?:", s)) for s in subjects)
    graph_bin = subprocess.run(["which", "graphify"], capture_output=True, text=True).returncode == 0
    tracked = git_z(root, "ls-files", "-z", ".agents") or []
    return {
        "root": str(root),
        "mode": "brownfield" if brown else "greenfield",
        "stack": stack,
        "source_files": len(sources),
        "commits": int((commits or "0").strip() or 0),
        "top_dirs": dict(sorted(tops.items(), key=lambda kv: -kv[1])[:15]),
        "legacy_files_present": [f for f in LEGACY_FILES if (root / f).exists()],
        "commit_style": {"sampled": len(subjects), "conventional": conventional},
        "has_agents_md": (root / "AGENTS.md").is_file(),
        "has_agents_dir": (root / ".agents").is_dir(),
        "agents_tracked_in_git": len(tracked),
        "is_git_repo": git(root, "rev-parse", "--git-dir") is not None,
        "graphify_installed": graph_bin,
        "graphify_graph": (root / "graphify-out" / "graph.json").is_file(),
    }


def claimed_prefixes(text: str) -> set[str]:
    """Rule ID prefixes a rule file uses or has reserved; fenced examples do not count."""
    found: set[str] = set()
    fence = ""
    for line in text.splitlines():
        mark = re.match(r"\s*(`{3,}|~{3,})", line)
        if fence:
            if mark and mark.group(1).startswith(fence) and line.strip() == mark.group(1):
                fence = ""
        elif mark:
            fence = mark.group(1)
        else:
            used = re.match(r"(?:##\s+([A-Z0-9]{2,6})-\d{3}\s+—|Rule prefix:\s*([A-Z0-9]{2,6})\s*$)", line)
            if used:
                found.add(used.group(1) or used.group(2))
    return found


def carrier_text(root: Path, source: Path, name: str, prefix: str | None) -> str:
    """Render the carrier of one domain; exits before anything is written when the request is invalid."""
    if not re.fullmatch(r"[a-z0-9-]+", name):
        sys.exit(f"--domain must use only a-z, 0-9 and '-': {name!r}")
    target = root / ".agents" / "rules" / f"domain-{name}.md"
    unclaimed = False  # an existing file without a prefix is the user's: it is kept, so it takes none
    if prefix is None:  # a re-run keeps the prefix the carrier already has
        own = claimed_prefixes(target.read_text(encoding="utf-8-sig", errors="replace")) if target.is_file() else set()
        unclaimed = target.is_file() and not own
        prefix = min(own) if own else "BC"
    if not re.fullmatch(r"[A-Z0-9]{2,6}", prefix):
        sys.exit(f"--prefix must be 2 to 6 capitals or digits: {prefix!r}")
    others = [] if unclaimed else [*sorted((root / ".agents" / "rules").rglob("*.md")), *sorted(source.glob("*.md"))]
    for path in others:
        if path == target or not path.is_file():
            continue
        if prefix in claimed_prefixes(path.read_text(encoding="utf-8-sig", errors="replace")):
            sys.exit(f"prefix {prefix} is already used by {path}: choose another with --prefix")
    return CARRIER.read_text(encoding="utf-8").replace("{{DOMAIN}}", name).replace("{{PREFIX}}", prefix)


def layout_text(info: dict) -> str:
    if not info["top_dirs"]:
        return "No source layout yet. Record the top-level folders here as the project grows."
    return "\n".join(f"- `{d}/`: {n} files" for d, n in info["top_dirs"].items())


def stack_text(info: dict) -> str:
    if info["stack"]:
        return "\n".join(f"- {s}" for s in info["stack"]) + "\n- Anything not listed here is not yet agreed: ask before adding it."
    return ("- Stack not decided yet. Record it here when chosen: language, framework, package manager, "
            "formatter/linter, test runner.")


def relink(text: str, names: set[str]) -> str:
    """Point `[[rules/NN-...]]` links at the file that holds rule NN; unlink a rule that is not there."""
    def point(match: re.Match) -> str:
        name, number, label = match.group(1), match.group(2), match.group(3) or ""
        if number == "00" or name in names:  # 00 is the generated hub
            return match.group(0)
        same = sorted(n for n in names if n.startswith(number + "-"))
        if same:
            return f"[[rules/{same[0]}{label}]]"
        return label[1:] or f"`rules/{name}`"
    return re.sub(r"\[\[rules/((\d\d)-[a-z0-9-]+)(\|[^\]]*)?\]\]", point, text)


def managed_block(names: set[str], indexed: bool) -> str:
    index_link = " ([[code-analysis/INDEX|code-analysis index]])" if indexed else ""
    text = f"""{BLOCK_START}
## Project rules (kuy-init)

This project keeps its agent rules in `.agents/`. They are the reference for development; the user may edit them at any time.

- Read [[rules/00-rules|the rules index]] first, then only the rules that match the task. The rules listed there are binding for code-writing and review work.
- Find code through the generated symbol index before reading files: `grep -n -i "<name>" .agents/code-analysis/*.md`{index_link}. If graphify is installed, prefer `graphify query "<question>"`.
- Every Markdown document under `.agents/` must be wikilinked from its folder hub ([[rules/14-wikilinks]]). After adding or moving documents run `python3 -I .agents/scripts/wikilinks.py`.
- After changing code run `python3 -I .agents/scripts/code-index.py` to refresh the symbol index.
- Search long logs with `grep`, never read them whole. When a rule must be broken, follow [[rules/09-exceptions-override]].
{BLOCK_END}
"""
    return relink(text, names)


def find_block(text: str, start: str, end: str) -> tuple[int, int] | None:
    """Span of the managed block, or None when there is none. ValueError when the markers are damaged.

    A marker counts only on a line of its own outside a code fence: one that is merely mentioned is user text.
    """
    fence, offset, starts, ends = "", 0, [], []
    for line in text.splitlines(keepends=True):
        bare = line.lstrip("\ufeff").strip()
        mark = re.match(r"(`{3,}|~{3,})", bare)
        if fence:
            if mark and mark.group(1).startswith(fence) and bare == mark.group(1):
                fence = ""
        elif mark:
            fence = mark.group(1)
        elif bare == start:
            starts.append(offset + line.index(start))
        elif bare == end:
            ends.append(offset + line.index(end) + len(end))
        offset += len(line)
    if not starts and not ends and not fence:  # an open fence would swallow an appended block
        return None
    if len(starts) == 1 and len(ends) == 1 and starts[0] < ends[0]:
        return starts[0], ends[0]
    raise ValueError("damaged markers")


class Installer:
    def __init__(self, root: Path, dry: bool):
        self.root, self.dry = root, dry
        self.agents = root / ".agents"
        mf = self.agents / MANIFEST
        try:
            self.manifest = json.loads(mf.read_text(encoding="utf-8")) if mf.is_file() else {}
        except ValueError:
            self.manifest = {}
        self.manifest.setdefault("files", {})
        self.report = {"created": [], "updated": [], "kept_user_edited": [], "unchanged": [], "notes": []}

    def project_owned(self) -> int:
        """Files under .agents/ that kuy-init neither installed nor generates."""
        def ours(path: Path) -> bool:
            rel = path.relative_to(self.agents)
            return (f".agents/{rel.as_posix()}" in self.manifest["files"] or path.name in (MANIFEST, ".DS_Store")
                    or rel.parts[0] == "code-analysis" or "__pycache__" in rel.parts
                    or path.name == f"00-{path.parent.name}.md")
        return sum(1 for p in self.agents.rglob("*") if p.is_file() and not ours(p))

    def inside_root(self, path: Path) -> bool:
        try:
            path.resolve().relative_to(self.root.resolve())
            return True
        except ValueError:
            return False

    def refuse_link(self, path: Path, label: str) -> bool:
        """True when writing to path would follow a symlink out of the project."""
        if not path.is_symlink() or self.inside_root(path):
            return False
        self.report["notes"].append(f"{label} is a symlink that leaves the project: not written")
        return True

    def put(self, rel: str, content: str) -> None:
        path = self.agents / rel
        key = f".agents/{rel}"
        if not self.inside_root(path):
            self.report["notes"].append(f"{key} resolves outside the project (symlink?): skipped")
            return
        new_hash = sha(content)
        if not path.exists():
            self.report["created"].append(key)
        else:
            current = sha(path.read_text(encoding="utf-8", errors="replace"))
            if current == new_hash:
                self.manifest["files"][key] = new_hash
                self.report["unchanged"].append(key)
                return
            if self.manifest["files"].get(key) != current:
                self.report["kept_user_edited"].append(key)
                return
            self.report["updated"].append(key)
        self.manifest["files"][key] = new_hash
        if not self.dry:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def agents_md(self, names: set[str], indexed: bool) -> None:
        path = self.root / "AGENTS.md"
        if not self.inside_root(path):
            self.report["notes"].append("AGENTS.md resolves outside the project (symlink?): skipped")
            return
        if not path.exists():
            text = "# AGENTS.md\n\nOrchestrator for this project's agent rules and documents.\n\n" + managed_block(names, indexed)
            self.report["created"].append("AGENTS.md")
        else:
            with open(path, encoding="utf-8", newline="") as handle:
                old = handle.read()
            eol = "\r\n" if "\r\n" in old else "\n"
            block = managed_block(names, indexed).replace("\n", eol)
            try:
                span = find_block(old, BLOCK_START, BLOCK_END)
            except ValueError:
                self.report["notes"].append("AGENTS.md has damaged kuy-init markers or an unclosed code fence: "
                                            "left untouched, fix it and re-run")
                return
            if span:
                text = old[:span[0]] + block.rstrip(eol) + old[span[1]:]
            else:
                text = old.rstrip("\r\n") + eol + eol + block
            if text == old:
                self.report["unchanged"].append("AGENTS.md")
                return
            self.report["updated"].append("AGENTS.md (managed block only)")
        if not self.dry:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(text)

    def ignore(self, local: bool, info: dict, owned: int) -> None:
        if info["agents_tracked_in_git"]:
            self.report["notes"].append(f"git already tracks {info['agents_tracked_in_git']} file(s) under .agents/: left out of the ignore list")
            lines = [l for l in IGNORE_LINES if l != ".agents/"]
        else:
            lines = list(IGNORE_LINES)
        if (git(self.root, "ls-files", "AGENTS.md") or "").strip():
            lines = [l for l in lines if l != "AGENTS.md"]
            self.report["notes"].append("AGENTS.md is already tracked by git: not ignored")
        if local:
            target = git(self.root, "rev-parse", "--git-path", "info/exclude")
            if not target:
                self.report["notes"].append("--local needs a git repository: nothing ignored")
                return
            path = (self.root / target.strip()) if not Path(target.strip()).is_absolute() else Path(target.strip())
        else:
            path = self.root / ".gitignore"
        if self.refuse_link(path, path.name):
            return
        existing = ""
        if path.is_file():
            with open(path, encoding="utf-8", newline="") as handle:
                existing = handle.read()
        eol = "\r\n" if "\r\n" in existing else "\n"
        have = {l.strip() for l in existing.splitlines()}
        add = [l for l in lines if l not in have and l.rstrip("/") not in have]
        if owned and ".agents/" in add:
            add.remove(".agents/")
            self.report["notes"].append(f".agents/ holds {owned} file(s) not made by kuy-init: not ignored, so they stay shareable")
        if "AGENTS.md" in add and not self.manifest.get("agents_md_created"):
            add.remove("AGENTS.md")
            self.report["notes"].append("AGENTS.md existed before kuy-init: not ignored, so it stays shareable")
        if not add:
            self.report["unchanged"].append(str(path.relative_to(self.root)) if path.is_relative_to(self.root) else str(path))
            return
        self.report["updated"].append(f"{path.name}: +{', '.join(add)}")
        if not self.dry:
            path.parent.mkdir(parents=True, exist_ok=True)
            sep = "" if not existing or existing.endswith("\n") else eol
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(existing + sep + eol + "# agent rules (kuy-init)" + eol + eol.join(add) + eol)

    def save_manifest(self) -> None:
        if self.dry:
            return
        path = self.agents / MANIFEST
        if not self.inside_root(path):  # the file or the .agents folder itself may be the link
            self.report["notes"].append(f".agents/{MANIFEST} resolves outside the project (symlink?): not written")
            return
        self.agents.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.manifest, indent=1, sort_keys=True), encoding="utf-8")


def links_leaving(root: Path) -> list[str]:
    """Symlinks the helpers would write through to a place outside the project."""
    agents = root / ".agents"
    found = []
    for path in [agents, root / "AGENTS.md", *agents.rglob("*")]:
        if not path.is_symlink() or path.resolve().is_relative_to(root):
            continue
        written = path == agents or path.suffix == ".md" or "code-analysis" in path.relative_to(root).parts
        if written:
            found.append(path.relative_to(root).as_posix())
    return found


def run_helpers(root: Path, mode: str, report: dict) -> None:
    """Run the installed helpers, but never code or write targets that the project chose."""
    links = links_leaving(root)
    if links:
        report["notes"].append(f"helpers not run: {', '.join(links)} leaves the project through a symlink")
        return

    def run(name: str, *flags: str) -> subprocess.CompletedProcess | None:
        path = root / ".agents" / "scripts" / name
        bundled = (SKILL / "scripts" / name).read_text(encoding="utf-8")
        if not (path.is_file() and path.resolve().is_relative_to(root)
                and path.read_text(encoding="utf-8", errors="replace") == bundled):
            report["notes"].append(f".agents/scripts/{name} differs from the skill's copy: not run, review it first")
            return None
        # -I keeps the script's folder off sys.path, so a planted module there is never imported
        return subprocess.run([sys.executable, "-I", str(path), *flags], capture_output=True, text=True, cwd=root)

    if mode != "skip":
        proc = run("code-index.py", *(["--force"] if mode == "force" else []))
        if proc:
            report["notes"].append("code-index: " + (proc.stdout.strip() or proc.stderr.strip()))
    proc = run("wikilinks.py")
    if proc:
        report["notes"].append("wikilinks: " + (f"{len(proc.stdout.split())} hub(s) written" if proc.returncode == 0 else proc.stderr.strip()))
        if proc.returncode == 0 and proc.stderr.strip():
            report["notes"].append("wikilinks: " + proc.stderr.strip())


def install(args) -> dict:
    root = Path(args.root).resolve()
    info = detect(root)
    inst = Installer(root, args.dry_run)
    owned = inst.project_owned()  # counted before anything is written
    if not (root / "AGENTS.md").exists():
        inst.manifest["agents_md_created"] = True
    source = BUNDLED_RULES if args.source == "bundled" else Path(args.source).resolve()
    if not source.is_dir():
        sys.exit(f"source folder not found: {source}")
    if args.prefix is not None and args.domain is None:
        sys.exit("--prefix needs --domain")
    if args.domain is not None and len(args.domain) > 64:  # checked before any path holds the name
        sys.exit(f"--domain is longer than 64 characters: {len(args.domain)}")
    if args.domain is not None and (source / f"domain-{args.domain}.md").exists():
        sys.exit(f"the source folder already holds domain-{args.domain}.md: install it without --domain")
    only = {n for n in (META_RULES if args.only == "meta" else args.only.split(",")) if n} or None if args.only else None
    if args.only and args.only != "meta":
        known = {p.name[:2] for p in source.glob("[0-9][0-9]-*.md")}
        unknown = [n for n in args.only.split(",") if n and n not in known]
        if unknown:
            sys.exit(f"--only takes 'meta' or two-digit rule numbers found in the source, not: {args.only!r}")
    carrier = None if args.domain is None else carrier_text(root, source, args.domain, args.prefix)
    # rules an earlier run installed from the bundled template are still refreshed under the limit
    bundled = set(inst.manifest.get("bundled", []))
    refresh: set[str] = set()
    if args.source == "bundled" and only is None and info["mode"] == "brownfield" and not args.full_standard:
        only, refresh = set(META_RULES), bundled
        inst.report["notes"].append(f"existing project: bundled standard limited to rules {', '.join(META_RULES)}; "
                                    "use --full-standard to install all of it")
    carriers = set(inst.manifest.get("carriers", []))
    chosen: list[Path] = []
    for rule in sorted(source.glob("*.md")):
        key = f".agents/rules/{rule.name}"
        if only and rule.name[:2] not in only and not (key in refresh and (root / key).exists()):
            continue
        if args.source == "bundled":
            clash = [p for p in (inst.agents / "rules").glob("*.md") if p.name[:2] == rule.name[:2] and p.name != rule.name]
            if clash:
                continue  # a drafted rule with the same number already covers this topic
        chosen.append(rule)
    names = {p.stem for p in [*(inst.agents / "rules").glob("*.md"), *chosen]}
    for rule in chosen:
        key = f".agents/rules/{rule.name}"
        text = rule.read_text(encoding="utf-8")
        if args.source == "bundled":
            text = relink(text, names)
            text = text.replace("{{STACK}}", stack_text(info)).replace("{{LAYOUT}}", layout_text(info))
        target = inst.agents / "rules" / rule.name
        # the bundled template only updates a rule it is known to have written: a drafted one may share its name
        if args.source == "bundled" and key not in bundled and target.exists() \
                and target.read_text(encoding="utf-8", errors="replace") != text:
            inst.report["kept_user_edited"].append(key)
            continue
        inst.put(f"rules/{rule.name}", text)
        if key not in inst.report["kept_user_edited"]:
            carriers.discard(key)  # the source now owns this file, a later --domain must not replace it
        if args.source != "bundled":
            bundled.discard(key)
        elif key not in inst.report["kept_user_edited"]:
            bundled.add(key)
    inst.manifest["bundled"] = sorted(bundled)
    if carrier is not None:
        rel = f"rules/domain-{args.domain}.md"
        key, target = f".agents/{rel}", inst.agents / rel
        # the manifest also lists drafted rules: the blank template may only replace a carrier it wrote itself
        if target.exists() and key not in carriers:
            inst.report["kept_user_edited"].append(key)
        else:
            inst.put(rel, carrier)
            carriers.add(key)
    inst.manifest["carriers"] = sorted(carriers)
    for name in SCRIPTS:
        inst.put(f"scripts/{name}", (SKILL / "scripts" / name).read_text(encoding="utf-8"))
    graphed = info["graphify_installed"] and info["graphify_graph"]
    indexed = args.code_analysis == "force" or (args.code_analysis == "auto" and not graphed) \
        or (inst.agents / "code-analysis" / "INDEX.md").is_file()
    inst.agents_md(names, indexed)
    if not args.no_ignore:
        inst.ignore(args.local, info, owned)
    inst.save_manifest()
    if not args.dry_run:
        mode = args.code_analysis
        run_helpers(root, mode, inst.report)
    inst.report["mode"] = info["mode"]
    return inst.report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("detect")
    d.add_argument("--root", default=".")
    i = sub.add_parser("install")
    i.add_argument("--root", default=".")
    i.add_argument("--source", default="bundled")
    i.add_argument("--only", default="", help="'meta' or comma-separated rule numbers, e.g. 08,09 (default: all)")
    i.add_argument("--full-standard", action="store_true", help="existing project: install every bundled rule")
    i.add_argument("--domain", help="also write the rule carrier of this domain, e.g. sales-order")
    i.add_argument("--prefix", help="rule ID prefix of the carrier, 2 to 6 capitals or digits (default: BC)")
    i.add_argument("--dry-run", action="store_true")
    i.add_argument("--local", action="store_true")
    i.add_argument("--no-ignore", action="store_true")
    i.add_argument("--code-analysis", choices=["auto", "force", "skip"], default="auto")
    args = parser.parse_args()
    out = detect(Path(args.root).resolve()) if args.cmd == "detect" else install(args)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
