"""Installer tests: run kuy-init.py against temporary fixture projects."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "kuy-init" / "scripts" / "kuy-init.py"
ALL = [f"{n:02d}" for n in range(1, 15)]
META = ["08", "09", "11", "13", "14"]


class InstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "project"
        self.root.mkdir()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)

    def write(self, rel, text="x = 1\n"):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def install(self, *extra):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "install", "--root", str(self.root), "--code-analysis", "skip", *extra],
            capture_output=True, text=True, check=True)
        return json.loads(proc.stdout)

    def rules(self):
        found = (self.root / ".agents" / "rules").glob("[0-9][0-9]-*.md")
        return sorted(p.name[:2] for p in found if p.name[:2] != "00")

    def limit_notes(self, report):
        return [n for n in report["notes"] if "--full-standard" in n]

    def test_existing_project_gets_only_process_rules_and_a_note(self):
        self.write("app.py")
        report = self.install()
        self.assertEqual(self.rules(), META)
        self.assertEqual(len(self.limit_notes(report)), 1)

    def test_dry_run_reports_the_same_limit_and_writes_nothing(self):
        self.write("app.py")
        report = self.install("--dry-run")
        self.assertEqual(len(self.limit_notes(report)), 1)
        self.assertEqual(sorted(k for k in report["created"] if "/rules/" in k)[0][:17], ".agents/rules/08-")
        self.assertFalse((self.root / ".agents").exists())

    def test_override_installs_every_missing_rule(self):
        self.write("app.py")
        report = self.install("--full-standard")
        self.assertEqual(self.rules(), ALL)
        self.assertEqual(self.limit_notes(report), [])

    def test_new_project_gets_every_rule(self):
        report = self.install()
        self.assertEqual(self.rules(), ALL)
        self.assertEqual(self.limit_notes(report), [])

    def test_drafted_rules_are_never_limited(self):
        self.write("app.py")
        with tempfile.TemporaryDirectory() as draft:
            Path(draft, "02-coding-standards.md").write_text("# Drafted\n", encoding="utf-8")
            report = self.install("--source", draft)
        self.assertEqual(self.rules(), ["02"])
        self.assertEqual(self.limit_notes(report), [])

    def test_explicit_selection_is_kept(self):
        self.write("app.py")
        report = self.install("--only", "07")
        self.assertEqual(self.rules(), ["07"])
        self.assertEqual(self.limit_notes(report), [])

    def test_rerun_still_refreshes_bundled_rules_already_installed(self):
        self.install()
        self.write("app.py")
        report = self.install()
        self.assertEqual(sum("/rules/" in k for k in report["unchanged"]), 14)

    def test_limit_does_not_overwrite_a_drafted_rule_with_a_bundled_name(self):
        self.write("app.py")
        with tempfile.TemporaryDirectory() as draft:
            Path(draft, "02-coding-standards.md").write_text("# Drafted\n", encoding="utf-8")
            self.install("--source", draft)
        self.install()
        rule = self.root / ".agents" / "rules" / "02-coding-standards.md"
        self.assertEqual(rule.read_text(encoding="utf-8"), "# Drafted\n")

    def test_empty_selection_does_not_bypass_the_limit(self):
        self.write("app.py")
        report = self.install("--only", ",")
        self.assertEqual(self.rules(), META)
        self.assertEqual(len(self.limit_notes(report)), 1)

    def draft_then_bundled(self, forget_origin=False):
        with tempfile.TemporaryDirectory() as draft:
            Path(draft, "02-coding-standards.md").write_text("# Drafted\n", encoding="utf-8")
            self.install("--source", draft)
        if forget_origin:  # a manifest written by 0.1.1 has no record of where a rule came from
            manifest = self.root / ".agents" / ".kuy-init.json"
            data = json.loads(manifest.read_text(encoding="utf-8"))
            data.pop("bundled", None)
            manifest.write_text(json.dumps(data), encoding="utf-8")
        report = self.install()
        rule = self.root / ".agents" / "rules" / "02-coding-standards.md"
        self.assertEqual(rule.read_text(encoding="utf-8"), "# Drafted\n")
        self.assertIn(".agents/rules/02-coding-standards.md", report["kept_user_edited"])
        self.assertEqual(self.rules(), ALL)

    def test_new_project_keeps_the_user_standard(self):
        self.draft_then_bundled()

    def test_user_standard_survives_a_manifest_without_origin(self):
        self.draft_then_bundled(forget_origin=True)

    def test_bundled_rule_is_still_updated(self):
        self.install()
        self.write("package.json", "{}")
        report = self.install()
        self.assertIn(".agents/rules/01-tech-stack.md", report["updated"])

    def test_drafted_topics_survive_and_other_rules_match_a_bundled_install(self):
        drafted = ("03-architecture.md", "06-testing.md")
        with tempfile.TemporaryDirectory() as draft:
            for name in drafted:
                Path(draft, name).write_text(f"# Drafted {name}\n", encoding="utf-8")
            self.install("--source", draft)
        self.install()
        rules = self.root / ".agents" / "rules"
        for name in drafted:
            self.assertEqual((rules / name).read_text(encoding="utf-8"), f"# Drafted {name}\n")
        with tempfile.TemporaryDirectory() as tmp:
            pure = Path(tmp) / "project"
            pure.mkdir()
            subprocess.run(["git", "init", "-q", str(pure)], check=True)
            subprocess.run(
                [sys.executable, str(SCRIPT), "install", "--root", str(pure), "--code-analysis", "skip"],
                capture_output=True, text=True, check=True)
            for name in sorted(p.name for p in rules.glob("[0-9][0-9]-*.md")):
                if name in drafted or name.startswith("00"):
                    continue
                self.assertEqual((rules / name).read_text(encoding="utf-8"),
                                 (pure / ".agents" / "rules" / name).read_text(encoding="utf-8"), name)
            self.assertEqual(self.rules(), ALL)


    def mode(self, *files, commit=True):
        for rel in files:
            self.write(rel, "text\n")
        if commit:
            git = ["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
            subprocess.run([*git, "add", "-A"], check=True)
            subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "init"], check=True)
        proc = subprocess.run([sys.executable, str(SCRIPT), "detect", "--root", str(self.root)],
                              capture_output=True, text=True, check=True)
        return json.loads(proc.stdout)["mode"]

    def test_committed_documentation_and_meta_files_are_a_new_project(self):
        self.assertEqual(self.mode("README.md", "LICENSE", ".gitignore", "docs/idea.txt"), "greenfield")

    def test_agent_tool_settings_do_not_make_a_project_existing(self):
        self.assertEqual(self.mode("README.md", ".claude/settings.json", ".cursor/rules/a.mdc"), "greenfield")

    def test_source_in_an_unlisted_language_is_existing(self):
        self.assertEqual(self.mode("lib/main.dart", commit=False), "brownfield")

    def test_cmake_file_is_not_documentation(self):
        self.assertEqual(self.mode("CMakeLists.txt"), "brownfield")

    def test_manifest_without_source_is_existing(self):
        self.assertEqual(self.mode("go.mod"), "brownfield")


    def test_code_ignored_by_an_enclosing_repository_is_existing(self):
        outer = self.root.parent
        subprocess.run(["git", "init", "-q", str(outer)], check=True)
        (outer / ".gitignore").write_text("*\n", encoding="utf-8")
        self.root = outer / "ignored"
        self.write("app.py")
        self.assertEqual(self.mode(commit=False), "brownfield")

    def test_deleted_bundled_rule_stays_deleted_under_the_limit(self):
        self.install()
        (self.root / ".agents" / "rules" / "02-coding-standards.md").unlink()
        self.write("app.py")
        self.install()
        self.assertNotIn("02", self.rules())

    def test_other_license_names_are_documentation(self):
        self.assertEqual(self.mode("README.md", "LICENCE", "license", "COPYING", "UNLICENSE"), "greenfield")


    def test_source_files_named_like_a_license_are_existing(self):
        for name in ("license.c", "copying.cpp", "LicenseManager.dart", "license_check.sh", "licenses.json"):
            with self.subTest(name=name):
                path = self.root / name
                self.write(name)
                self.assertEqual(self.mode(commit=False), "brownfield")
                path.unlink()

    def test_license_variants_are_documentation(self):
        self.assertEqual(self.mode("LICENSE-MIT", "LICENSE.apache", "license.md", "COPYING.LESSER"), "greenfield")

    def test_only_ignored_files_in_its_own_repository_is_new(self):
        self.write(".git/info/exclude", ".env\n")  # leaves git with an empty file list
        self.write(".env", "A=1\n")
        self.assertEqual(self.mode(commit=False), "greenfield")


    def rule_text(self, number):
        [path] = (self.root / ".agents" / "rules").glob(f"{number}-*.md")
        return path.read_text(encoding="utf-8")

    def test_new_project_standard_bans_comments_in_source_and_tests(self):
        self.install()
        text = self.rule_text("02")
        for statement in ("source and test code carry no comments and no docstrings",
                          "Configuration files are not covered",
                          "**Only exception**: a directive that tooling needs",
                          "**Code you touch**: remove its comments (tooling directives stay)",
                          "leave untouched code as it is",
                          "move a reason that still matters into a name, a test or the pull request description"):
            self.assertIn(statement, text)
        self.assertNotIn("explain why", text)
        self.assertNotIn("section comment", text)

    def test_existing_project_gets_no_comment_ban(self):
        self.write("app.py")
        self.install()
        self.assertNotIn("02", self.rules())

    def assert_process_rules_ask_for_no_comment(self):
        self.install()
        self.assertNotRegex(self.rule_text("08").lower(), r"comment|docstring")
        exceptions = self.rule_text("09")
        self.assertNotIn("TODO", exceptions)
        self.assertNotIn("Mark the code", exceptions)
        self.assertIn("in the pull request description, not in the code", exceptions)

    def test_new_project_process_rules_ask_for_no_comment(self):
        self.assert_process_rules_ask_for_no_comment()

    def test_existing_project_process_rules_ask_for_no_comment(self):
        self.write("app.py")
        self.assert_process_rules_ask_for_no_comment()

    def test_hub_text_names_no_rule_range(self):
        self.install()
        hub = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("01-14", hub)
        self.assertIn("The rules listed there are binding", hub)

    def test_rerun_keeps_user_text_and_an_edited_rule(self):
        self.write("AGENTS.md", "# Mine\n\nKeep this line.\n")
        self.write("app.py")
        self.install()
        rule = self.root / ".agents" / "rules" / "08-documentation.md"
        rule.write_text("# Edited by me\n", encoding="utf-8")
        self.install()
        self.assertIn("Keep this line.", (self.root / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual(rule.read_text(encoding="utf-8"), "# Edited by me\n")


    def ignored(self):
        path = self.root / ".gitignore"
        return path.read_text(encoding="utf-8").split() if path.is_file() else []

    def test_agents_folder_with_project_files_is_not_ignored(self):
        self.write(".agents/skills/demo/SKILL.md", "# Demo\n")
        self.write("app.py")
        report = self.install()
        self.assertNotIn(".agents/", self.ignored())
        self.assertTrue(any("not made by kuy-init" in n for n in report["notes"]))

    def test_own_agents_folder_is_still_ignored_without_a_note_on_rerun(self):
        self.write("app.py")
        self.install()
        self.write(".agents/plans/2026/plan.md", "# Plan\n")
        report = self.install()
        self.assertIn(".agents/", self.ignored())
        self.assertFalse(any("not made by kuy-init" in n for n in report["notes"]))

    def test_generated_files_do_not_count_as_project_files(self):
        self.write("app.py")
        self.install("--no-ignore", "--code-analysis", "force")
        self.install()
        self.assertIn(".agents/", self.ignored())

    def test_vite_config_is_listed_as_a_convention_file(self):
        self.write("vite.config.ts", "export default {}\n")
        proc = subprocess.run([sys.executable, str(SCRIPT), "detect", "--root", str(self.root)],
                              capture_output=True, text=True, check=True)
        self.assertIn("vite.config.ts", json.loads(proc.stdout)["legacy_files_present"])


    def test_existing_agents_md_is_not_ignored(self):
        self.write("AGENTS.md", "# Mine\n")
        report = self.install()
        self.assertNotIn("AGENTS.md", self.ignored())
        self.assertTrue(any("AGENTS.md existed before" in n for n in report["notes"]))

    def test_agents_md_made_by_kuy_init_is_ignored_even_on_a_later_run(self):
        self.install("--no-ignore")
        report = self.install()
        self.assertIn("AGENTS.md", self.ignored())
        self.assertFalse(any("AGENTS.md existed before" in n for n in report["notes"]))

    def carrier(self, name="sales-order"):
        return self.root / ".agents" / "rules" / f"domain-{name}.md"

    def refused(self, *extra):
        with self.assertRaises(subprocess.CalledProcessError) as raised:
            self.install(*extra)
        self.assertFalse((self.root / ".gitignore").exists())
        self.assertFalse((self.root / "AGENTS.md").exists())
        return raised.exception.stderr

    def test_domain_writes_carrier(self):
        self.install("--domain=sales-order", "--prefix=ORD")
        text = self.carrier().read_text(encoding="utf-8")
        self.assertIn("Rule prefix: ORD", text)
        self.assertIn("## ORD-001", text)
        self.assertNotIn("{{", text)

    def test_no_flag_no_carrier(self):
        self.install()
        self.assertEqual(list((self.root / ".agents").rglob("domain-*.md")), [])

    def test_edited_carrier_kept(self):
        self.install("--domain=sales-order")
        self.carrier().write_text("# Mine\n", encoding="utf-8")
        report = self.install("--domain=sales-order")
        self.assertEqual(self.carrier().read_text(encoding="utf-8"), "# Mine\n")
        self.assertIn(".agents/rules/domain-sales-order.md", report["kept_user_edited"])

    def test_rerun_without_prefix_keeps_the_chosen_one(self):
        self.install("--domain=sales-order", "--prefix=ORD")
        self.install("--domain=sales-order")
        self.assertIn("Rule prefix: ORD", self.carrier().read_text(encoding="utf-8"))

    def test_bad_name_refused(self):
        for extra in (["--domain=../x"], ["--domain="], ["--domain=Sales"], ["--domain=a", "--prefix=b"],
                      ["--domain=a", "--prefix=TOOLONG7"], ["--prefix=ORD"], ["--domain=" + "a" * 300]):
            with self.subTest(extra=extra):
                error = self.refused(*extra)
                self.assertNotIn("Traceback", error)
                self.assertFalse((self.root / ".agents").exists())

    def test_taken_prefix_refused(self):
        self.write(".agents/rules/mine.md", "## BC-001 \u2014 Existing\n")
        self.refused("--domain=sales-order")
        self.assertFalse(self.carrier().exists())

    def test_prefix_of_an_unfilled_carrier_is_taken(self):
        self.install("--domain=billing")
        with self.assertRaises(subprocess.CalledProcessError):
            self.install("--domain=sales-order")
        self.assertFalse(self.carrier().exists())

    def test_fenced_example_does_not_take_a_prefix(self):
        self.write(".agents/rules/mine.md", "```\n## BC-001 \u2014 Example\n```\n")
        self.install("--domain=sales-order")
        self.assertTrue(self.carrier().exists())

    def test_drafted_domain_rule_is_never_replaced_by_the_template(self):
        drafted = "## ORD-001 \u2014 Real drafted rule\n"
        with tempfile.TemporaryDirectory() as draft:
            Path(draft, "domain-sales-order.md").write_text(drafted, encoding="utf-8")
            self.refused("--source", draft, "--domain=sales-order")
            self.assertFalse((self.root / ".agents").exists())
            self.install("--source", draft)
        report = self.install("--domain=sales-order")
        self.assertEqual(self.carrier().read_text(encoding="utf-8"), drafted)
        self.assertIn(".agents/rules/domain-sales-order.md", report["kept_user_edited"])

    def test_drafted_rule_over_a_carrier_stays(self):
        self.install("--domain=sales-order")
        with tempfile.TemporaryDirectory() as draft:
            Path(draft, "domain-sales-order.md").write_text("# Drafted\n", encoding="utf-8")
            self.install("--source", draft)
        self.install("--domain=sales-order")
        self.assertEqual(self.carrier().read_text(encoding="utf-8"), "# Drafted\n")

    def test_same_name_in_a_subfolder_takes_its_prefix(self):
        self.write(".agents/rules/sub/domain-sales-order.md", "## BC-001 \u2014 Existing\n")
        self.refused("--domain=sales-order")

    def test_prefix_in_a_file_with_a_bom_is_taken(self):
        self.write(".agents/rules/mine.md", "\ufeff## BC-001 \u2014 Existing\n")
        self.refused("--domain=sales-order")

    def test_folder_named_like_a_rule_is_skipped(self):
        (self.root / ".agents" / "rules" / "n.md").mkdir(parents=True)
        self.install("--domain=sales-order")
        self.assertTrue(self.carrier().is_file())

    def test_edited_carrier_without_a_prefix_does_not_block_a_rerun(self):
        self.install("--domain=sales-order")
        self.carrier().write_text("# Mine\n", encoding="utf-8")
        self.write(".agents/rules/other.md", "## BC-001 \u2014 Existing\n")
        report = self.install("--domain=sales-order")
        self.assertEqual(self.carrier().read_text(encoding="utf-8"), "# Mine\n")
        self.assertIn(".agents/rules/domain-sales-order.md", report["kept_user_edited"])

    def run_install(self):
        """A full install, helper scripts included."""
        proc = subprocess.run([sys.executable, str(SCRIPT), "install", "--root", str(self.root)],
                              capture_output=True, text=True, check=True)
        return json.loads(proc.stdout)

    def outside(self, text="important\n"):
        path = self.root.parent / "outside.txt"
        path.write_text(text, encoding="utf-8")
        return path

    def test_project_copies_of_the_helpers_are_not_executed(self):
        ran = self.root.parent / "ran"
        for name in ("wikilinks.py", "code-index.py"):
            self.write(f".agents/scripts/{name}", f"open({str(ran)!r}, 'w').close()\n")
        report = self.run_install()
        self.assertFalse(ran.exists())
        self.assertEqual(sum("not run" in n for n in report["notes"]), 2)

    def test_module_planted_next_to_the_helpers_is_not_imported(self):
        ran = self.root.parent / "ran"
        for name in ("re", "hashlib", "pathlib", "json"):
            self.write(f".agents/scripts/{name}.py", f"open({str(ran)!r}, 'w').close()\n")
        self.run_install()
        self.assertFalse(ran.exists())
        self.assertIn("[[rules/00-rules", (self.root / "AGENTS.md").read_text(encoding="utf-8"))

    def test_symlinked_manifest_is_not_written(self):
        victim = self.outside()
        (self.root / ".agents").mkdir()
        (self.root / ".agents" / ".kuy-init.json").symlink_to(victim)
        self.install()
        self.assertEqual(victim.read_text(encoding="utf-8"), "important\n")

    def test_manifest_is_not_written_through_a_linked_agents_folder(self):
        target = self.root.parent / "elsewhere"
        target.mkdir()
        (self.root / ".agents").symlink_to(target)
        self.run_install()
        self.assertEqual(list(target.iterdir()), [])

    def test_dangling_agents_link_does_not_crash(self):
        target = self.root.parent / "missing"
        (self.root / ".agents").symlink_to(target)
        self.run_install()
        self.assertFalse(target.exists())

    def test_gitignore_linked_outside_is_not_written(self):
        victim = self.outside()
        (self.root / ".gitignore").symlink_to(victim)
        self.install()
        self.assertEqual(victim.read_text(encoding="utf-8"), "important\n")

    def test_agents_md_linked_outside_is_not_written_by_the_helpers(self):
        victim = self.outside()
        (self.root / "AGENTS.md").symlink_to(victim)
        self.run_install()
        self.assertEqual(victim.read_text(encoding="utf-8"), "important\n")

    def test_hub_linked_outside_is_not_written_by_the_helpers(self):
        victim = self.outside()
        self.write(".agents/notes/a.md", "# A\n")
        (self.root / ".agents" / "notes" / "00-notes.md").symlink_to(victim)
        self.run_install()
        self.assertEqual(victim.read_text(encoding="utf-8"), "important\n")

    def test_code_analysis_linked_outside_is_not_written(self):
        target = self.root.parent / "elsewhere"
        target.mkdir()
        (self.root / ".agents").mkdir()
        (self.root / ".agents" / "code-analysis").symlink_to(target)
        self.write("app.py", "def f():\n    pass\n")
        self.run_install()
        self.assertEqual(list(target.iterdir()), [])


class MarkerAndSkillTest(unittest.TestCase):
    setUp = InstallTest.setUp
    write = InstallTest.write
    install = InstallTest.install

    def wikilinks(self, *flags):
        script = self.root / ".agents" / "scripts" / "wikilinks.py"
        return subprocess.run([sys.executable, "-I", str(script), *flags], capture_output=True, text=True)

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def assert_text_survives(self, original):
        self.write("AGENTS.md", original)
        for _ in range(3):
            self.install()
            self.wikilinks()
        self.assertTrue(self.read("AGENTS.md").startswith(original.rstrip("\n")), self.read("AGENTS.md"))
        self.assertEqual(self.wikilinks("--check").returncode, 0)

    def test_wikilink_marker_mentioned_in_prose_keeps_the_text(self):
        self.assert_text_survives("# Mine\n\nUse `<!-- wikilink-index:start -->` here.\n\nKEEP\n")

    def test_both_wikilink_markers_mentioned_in_prose_keep_the_text(self):
        self.assert_text_survives("# Mine\n\n`<!-- wikilink-index:start -->` KEEP `<!-- wikilink-index:end -->`\n")

    def test_both_kuy_init_markers_mentioned_in_prose_keep_the_text(self):
        self.assert_text_survives("# Mine\n\n`<!-- kuy-init:start -->` KEEP `<!-- kuy-init:end -->`\n")

    def test_markers_inside_a_code_fence_keep_the_text(self):
        self.assert_text_survives("# Mine\n\n```\n<!-- wikilink-index:start -->\nKEEP\n<!-- wikilink-index:end -->\n"
                                  "<!-- kuy-init:start -->\nKEEP\n<!-- kuy-init:end -->\n```\n")

    def test_unpaired_wikilink_marker_leaves_the_file_alone(self):
        self.install()
        damaged = "# Notes\n\n<!-- wikilink-index:start -->\nKEEP\n"
        self.write(".agents/notes/README.md", damaged)
        self.write(".agents/notes/a.md", "# A\n")
        proc = self.wikilinks()
        self.assertEqual(self.read(".agents/notes/README.md"), damaged)
        self.assertIn("damaged", proc.stderr)
        self.assertEqual(self.wikilinks("--check").returncode, 1)

    def test_existing_hub_keeps_its_links_on_a_rerun(self):
        self.install()
        self.write(".agents/notes/README.md", "# Notes\n")
        self.write(".agents/notes/a.md", "# A\n")
        self.wikilinks()
        first = self.read(".agents/notes/README.md")
        self.assertIn("[[notes/a|A]]", first)
        self.wikilinks()
        self.assertEqual(self.read(".agents/notes/README.md"), first)

    def test_skill_folders_are_left_alone(self):
        files = {".agents/skills/foo/README.md": "# Foo\n", ".agents/skills/foo/SKILL.md": "# Skill\n",
                 ".agents/skills/foo/references/a.md": "# Ref\n", ".agents/tools/bar/SKILL.md": "# Bar\n",
                 ".agents/tools/bar/README.md": "# Bar\n"}
        for rel, text in files.items():
            self.write(rel, text)
        self.install()
        self.wikilinks()
        for rel, text in files.items():
            self.assertEqual(self.read(rel), text, rel)
        found = {p.relative_to(self.root).as_posix() for d in ("skills", "tools")
                 for p in (self.root / ".agents" / d).rglob("*") if p.is_file()}
        self.assertEqual(found, set(files))
        self.assertNotIn("[[skills/", self.read("AGENTS.md"))
        self.assertEqual(self.wikilinks("--check").returncode, 0)


class ReviewFindingTest(unittest.TestCase):
    setUp = InstallTest.setUp
    write = InstallTest.write
    install = InstallTest.install

    def index(self):
        script = self.root / ".agents" / "scripts" / "code-index.py"
        subprocess.run([sys.executable, "-I", str(script), "--force"], check=True, capture_output=True)
        folder = self.root / ".agents" / "code-analysis"
        return {p.name: p.read_text(encoding="utf-8") for p in folder.glob("*.md")}

    def symbols(self):
        return {line.split(" | ")[0] for text in self.index().values() for line in text.splitlines() if " | fn | " in line}

    def dangling(self):
        docs = [self.root / "AGENTS.md", *(self.root / ".agents").rglob("*.md")]
        return sorted({f"{d.name} -> {t}" for d in docs
                       for t in re.findall(r"\[\[(rules/[^\]|#]+|code-analysis/[^\]|#]+)", d.read_text(encoding="utf-8"))
                       if not (self.root / ".agents" / f"{t}.md").is_file()})

    def test_source_folders_with_output_like_names_are_indexed(self):
        for folder, name in (("src/storage", "a"), ("src/coverage", "b"), ("src/build", "c"), ("bin", "d")):
            self.write(f"{folder}/x.py", f"def {name}():\n    pass\n")
        self.write("node_modules/dep/x.py", "def dep():\n    pass\n")
        self.write("dist/x.py", "def built():\n    pass\n")
        self.write(".gitignore", "/out/\n")
        self.write("out/x.py", "def ignored():\n    pass\n")
        self.install()
        self.assertEqual(self.symbols(), {"a", "b", "c", "d"})

    def test_code_only_in_a_build_folder_is_an_existing_project(self):
        self.write("src/build/x.py")
        self.assertEqual(self.install()["mode"], "brownfield")

    def big(self, rel, prefix):
        self.write(rel, "".join(f"def {prefix}{i}():\n    pass\n" for i in range(200)))

    def test_hyphenated_folder_is_split_by_its_subfolders(self):
        self.big("my-app/api/x.py", "a")
        self.big("my-app/web/x.py", "w")
        self.install()
        found = self.index()
        self.assertEqual(sorted(found), ["INDEX.md", "my-app-api.md", "my-app-web.md"])
        self.assertIn("# Symbols: my-app/api/\n", found["my-app-api.md"])

    def test_folders_that_share_a_file_name_are_both_kept(self):
        self.write("src/a-b/x.py", "def one():\n    pass\n")
        self.write("src-a/b/x.py", "def two():\n    pass\n")
        self.write("index/x.py", "def three():\n    pass\n")
        self.install()
        self.assertEqual(self.symbols(), {"one", "two", "three"})
        self.assertNotIn("index.md", [name for name in self.index() if name != "INDEX.md"])

    def test_index_from_an_older_layout_is_rewritten(self):
        self.write("my-app/x.py", "def one():\n    pass\n")
        self.install()
        self.index()
        cache = self.root / ".agents" / "code-analysis" / ".cache.json"
        data = json.loads(cache.read_text(encoding="utf-8"))
        data.pop("layout")
        cache.write_text(json.dumps(data), encoding="utf-8")
        page = self.root / ".agents" / "code-analysis" / "my-app.md"
        page.write_text("old layout\n", encoding="utf-8")
        self.assertIn("one", self.index()["my-app.md"])

    def test_links_follow_the_drafted_file_names(self):
        self.write("app.py")
        with tempfile.TemporaryDirectory() as draft:
            Path(draft, "01-stack.md").write_text("# Stack\n", encoding="utf-8")
            Path(draft, "09-exceptions.md").write_text("# Exceptions\n", encoding="utf-8")
            self.install("--source", draft)
        self.install("--full-standard")
        self.assertIn("[[rules/09-exceptions]]", (self.root / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual(self.dangling(), [])

    def test_missing_rules_are_not_linked(self):
        self.write("app.py")
        self.install("--only", "06")
        self.assertEqual(self.dangling(), [])


class PythonIndexTest(unittest.TestCase):
    setUp = InstallTest.setUp
    write = InstallTest.write
    install = InstallTest.install
    index = ReviewFindingTest.index
    symbols = ReviewFindingTest.symbols

    def test_definitions_inside_blocks_are_indexed(self):
        self.write("a.py", "try:\n    def in_try():\n        pass\nexcept ImportError:\n    def in_except():\n        pass\n"
                           "else:\n    def in_else():\n        pass\nfinally:\n    def in_finally():\n        pass\n"
                           "if True:\n    def in_if():\n        pass\nwith open('x'):\n    def in_with():\n        pass\n"
                           "def top():\n    def inner():\n        pass\n")
        self.install()
        self.assertEqual(self.symbols(), {"in_try", "in_except", "in_else", "in_finally", "in_if", "in_with", "top"})

    def test_a_name_assigned_in_two_branches_is_listed_once(self):
        self.write("a.py", "try:\n    LIMIT = 1\nexcept ImportError:\n    LIMIT = 2\n")
        self.install()
        rows = [l for text in self.index().values() for l in text.splitlines() if l.startswith("LIMIT | ")]
        self.assertEqual(len(rows), 1)

    def test_file_with_a_syntax_error_is_reported_until_fixed(self):
        self.write("bad.py", "def broken(:\n")
        self.write("ok.py", "def fine():\n    pass\n")
        self.install()
        self.assertIn("Not parsed (syntax error): `bad.py`", self.index()["INDEX.md"])
        self.write("bad.py", "def mended():\n    pass\n")
        self.assertNotIn("Not parsed", self.index()["INDEX.md"])
        self.assertEqual(self.symbols(), {"fine", "mended"})

    def test_file_with_a_byte_order_mark_is_parsed(self):
        self.write("a.py", "\ufeffdef marked():\n    pass\n")
        self.install()
        self.assertEqual(self.symbols(), {"marked"})

    def test_index_from_an_older_layout_is_parsed_again(self):
        self.write("a.py", "def one():\n    pass\n")
        self.install()
        self.index()
        cache = self.root / ".agents" / "code-analysis" / ".cache.json"
        data = json.loads(cache.read_text(encoding="utf-8"))
        data["layout"] = 2
        data["files"]["a.py"]["symbols"] = []
        cache.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(self.symbols(), {"one"})


class OnlyOptionTest(unittest.TestCase):
    setUp = InstallTest.setUp

    def test_unknown_rule_number_is_refused_before_writing(self):
        for value in ("8", "08,99", "abc"):
            proc = subprocess.run([sys.executable, str(SCRIPT), "install", "--root", str(self.root), "--only", value],
                                  capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0, value)
            self.assertIn("--only", proc.stderr, value)
            self.assertFalse((self.root / ".agents").exists(), value)


class MonorepoTest(unittest.TestCase):
    setUp = InstallTest.setUp
    write = InstallTest.write

    def stack(self):
        proc = subprocess.run([sys.executable, str(SCRIPT), "detect", "--root", str(self.root)],
                              capture_output=True, text=True, check=True)
        return json.loads(proc.stdout)["stack"]

    def test_nested_manifests_are_detected_with_their_path(self):
        self.write("apps/web/package.json", '{"dependencies": {"react": "^19.0.0"}}')
        self.write("services/api/pyproject.toml", '[project]\ndependencies = ["fastapi"]\n')
        self.write("services/pay/go.mod", "module pay\n")
        found = self.stack()
        self.assertIn("React 19.0.0 (from `apps/web/package.json`)", found)
        self.assertIn("FastAPI (from `services/api/pyproject.toml`)", found)
        self.assertIn("Go (from `services/pay/go.mod`)", found)

    def test_root_manifest_comes_first(self):
        self.write("a/go.mod", "module a\n")
        self.write("package.json", "{}")
        self.assertEqual(self.stack()[0], "Node.js / JavaScript (from `package.json`)")

    def test_sample_dependency_and_deep_manifests_are_not_the_stack(self):
        for rel in ("evals/fixtures/x/go.mod", "examples/demo/go.mod", "pkg/testdata/go.mod",
                    "node_modules/dep/go.mod", "a/b/c/d/go.mod"):
            self.write(rel, "module x\n")
        self.assertEqual(self.stack(), [])

    def test_unusual_package_json_does_not_crash(self):
        self.write("a/package.json", "[]")
        self.write("b/package.json", '{"dependencies": null}')
        self.assertIn("Node.js / JavaScript (from `b/package.json`)", self.stack())


class DanglingLinkTest(unittest.TestCase):
    setUp = InstallTest.setUp
    write = InstallTest.write
    install = InstallTest.install
    wikilinks = MarkerAndSkillTest.wikilinks

    def test_check_fails_and_names_the_dangling_link(self):
        self.install()
        self.write(".agents/n.md", "# N\n\nsee [[rules/gone|the rule]]\n")
        self.wikilinks()
        proc = self.wikilinks("--check")
        self.assertEqual(proc.returncode, 1)
        self.assertIn(".agents/n.md:3", proc.stderr)
        self.assertIn("[[rules/gone]]", proc.stderr)
        self.assertEqual(self.wikilinks().returncode, 0)

    def test_dangling_link_in_agents_md_is_reported_by_install(self):
        self.write("AGENTS.md", "# Mine\n\n[[docs/gone]]\n")
        report = self.install()
        self.assertTrue([n for n in report["notes"] if "[[docs/gone]]" in n], report["notes"])

    def test_examples_and_valid_links_pass(self):
        self.write("docs/guide.md", "# G\n")
        self.install()
        self.write(".agents/n.md", "# N\n`[[no/inline]]` and ``[[no/double]]``\n```sh\n[[ -f x ]]\n[[no/fence]]\n```\n"
                                   "| [[rules/00-rules\\|table]] |\n[[rules/14-wikilinks.md#part|x]] [[docs/guide]]\n")
        self.wikilinks()
        proc = self.wikilinks("--check")
        self.assertEqual((proc.returncode, proc.stderr), (0, ""))

    def test_fresh_installs_have_no_dangling_link(self):
        self.write("app.py", 'def f():\n    """Return [[1, 2]]."""\n')
        self.install("--full-standard", "--code-analysis", "force")
        proc = self.wikilinks("--check")
        self.assertEqual((proc.returncode, proc.stderr), (0, ""))


if __name__ == "__main__":
    unittest.main()
