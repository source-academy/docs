import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import measure


class SourceScanner(unittest.TestCase):
    def test_javascript_templates_regex_and_two_comments_on_one_line(self):
        source = 'const x = `https://host/${/* inner */ /[/]/.test("/")}`; // TODO(#42)\n'
        comments, code, lines, has_error = measure.scan_source(source, "typescript")
        self.assertEqual(comments, ["/* inner */", "// TODO(#42)"])
        self.assertEqual(lines, 1)
        self.assertIn('/[/]/.test("/")', code)
        self.assertFalse(has_error)

    def test_elixir_sigils_and_ocaml_nested_comments(self):
        for language, source, expected in (
            ("elixir", 'x = ~s(# string) # TODO(#17)\n', "# TODO(#17)"),
            ("ocaml", "let x = 1 (* outer (* nested *) note *)\n", "(* outer (* nested *) note *)"),
        ):
            with self.subTest(language=language):
                comments, _, lines, has_error = measure.scan_source(source, language)
                self.assertEqual(comments, [expected])
                self.assertEqual(lines, 1)
                self.assertFalse(has_error)

    def test_todo_in_each_supported_grammar(self):
        samples = {
            "bash": "# TODO(#42)\necho ok\n",
            "c": "int x; /* TODO(#42) */\n",
            "cpp": "int x; // TODO(#42)\n",
            "css": "/* TODO(#42) */\na { color: red; }\n",
            "elixir": "x = 1 # TODO(#42)\n",
            "erlang": "% TODO(#42)\n-module(foo).\n",
            "go": "package p\n// TODO(#42)\n",
            "haskell": "module Foo where\n-- | TODO(#42)\nx = 1\n",
            "html": "<!-- TODO(#42) -->\n<div></div>\n",
            "java": "/** TODO(#42) */\nclass A {}\n",
            "javascript": "// TODO(#42)\nlet x = 1\n",
            "lua": "--[[ TODO(#42) ]]\nlocal x = 1\n",
            "ocaml": "(** TODO(#42) *)\nlet x = 1\n",
            "ocaml_interface": "(** TODO(#42) *)\nval x : int\n",
            "python": "# TODO(#42)\nx = 1\n",
            "ruby": "=begin\nTODO(#42)\n=end\nx = 1\n",
            "rust": "/// TODO(#42)\nfn main() {}\n",
            "scheme": "; TODO(#42)\n(define x 1)\n",
            "toml": "# TODO(#42)\nx = 1\n",
            "tsx": "const x = <div>{/* TODO(#42) */}</div>;\n",
            "typescript": "// TODO(#42)\nconst x: number = 1;\n",
            "yaml": "# TODO(#42)\nx: |\n  # not a comment\n",
        }
        self.assertEqual(samples.keys(), set(measure.LANGUAGES.values()))
        for language, source in samples.items():
            with self.subTest(language=language):
                comments, code, lines, has_error = measure.scan_source(source, language)
                self.assertEqual(tuple(measure.reference_stats(comments).values()), (1, 0, 0))
                self.assertNotIn("TODO", code)
                self.assertEqual(lines, 3 if language == "ruby" else 1)
                self.assertFalse(has_error)

    def test_import_types_with_arrays_and_type_arguments(self):
        for source in (
            'f(x as unknown as import("w").T[]); // TODO(#42)\n',
            "type A = import('w').a.T<string>[]; // TODO(#42)\n",
            'let x: Map<string, import("w").T<X>>; // TODO(#42)\n',
            'type A = import(\n  "wörker"\n).T[]; // TODO(#42)\n',
        ):
            for language in ("typescript", "tsx"):
                with self.subTest(source=source, language=language):
                    comments, code, lines, has_error = measure.scan_source(source, language)
                    self.assertEqual(comments, ["// TODO(#42)"])
                    self.assertEqual(code.rstrip(), source.partition("//")[0].rstrip())
                    self.assertEqual(lines, 1)
                    self.assertFalse(has_error)

    def test_import_types_do_not_hide_other_parse_errors(self):
        for source in (
            'type A = import("w").T[];\nconst x = (\n',
            'type A = import("w" /* note */).T[];\n',
            "type A = import().T[];\n",
        ):
            with self.subTest(source=source):
                self.assertTrue(measure.scan_source(source, "typescript")[3])

    def test_shebang_is_neither_code_nor_comment(self):
        for language, interpreter, body in (
            ("bash", "bash", "echo ok # TODO(#42)\n"),
            ("javascript", "node", "let x = 1 // TODO(#42)\n"),
            ("python", "python3", "x = 1 # TODO(#42)\n"),
        ):
            with self.subTest(language=language):
                source = f"#!/usr/bin/env {interpreter}\n{body}"
                comments, code, lines, has_error = measure.scan_source(source, language)
                self.assertEqual(tuple(measure.reference_stats(comments).values()), (1, 0, 0))
                self.assertFalse(code.split("\n")[0].strip())
                self.assertEqual(lines, 1)
                self.assertFalse(has_error)

    def test_generated_attribute_and_bom_header(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / ".gitattributes").write_text(
                "bundled.ts linguist-generated\n"
                "explicit.ts linguist-generated=true\n"
                "source.ts linguist-generated=false\n",
                encoding="utf-8",
            )
            for name in ("bundled.ts", "explicit.ts", "source.ts"):
                (root / name).write_text("// TODO(#42)\n", encoding="utf-8")
            (root / "generated.go").write_text(
                "// Code generated by example. DO NOT EDIT.\npackage p\n", encoding="utf-8-sig",
            )
            subprocess.run(["git", "-C", str(root), "add", "."], check=True)
            totals, files = measure.measure(root)
        self.assertEqual([item["path"] for item in files], ["source.ts"])
        self.assertEqual(totals["todos_with_issue_link"], 1)

    def test_parse_errors_are_reported_at_the_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / "broken.ts").write_text("// TODO(#42)\nconst x = (\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "broken.ts"], check=True)
            output = subprocess.run(
                [sys.executable, measure.__file__, str(root), "--top", "0"],
                check=True, capture_output=True, text=True,
            ).stdout
        self.assertIn("1 | 1 | 1 | 100.0 | 1 | 0 | 0", output.splitlines())
        self.assertIn("Files with parser errors (counts may be incomplete): 1", output.splitlines())

    def test_measures_only_tracked_source_and_skips_generated_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / "bundle.ts").write_text(
                "const π = 1; // TODO(https://github.com/source-academy/docs/issues/37)\n",
                encoding="utf-8",
            )
            (root / "parser.ts").write_text("// Generated automatically by nearley\n", encoding="utf-8")
            (root / "untracked.ts").write_text("// TODO\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "bundle.ts", "parser.ts"], check=True)
            totals, files = measure.measure(root)
        self.assertEqual(totals, dict(files=1, code_lines=1, comment_lines=1,
                                     todos_with_issue_link=1, todos_without_issue_link=0,
                                     other_comments_with_issue_refs=0, parse_errors=0))
        self.assertEqual(files[0]["path"], "bundle.ts")

    def test_reports_three_reference_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            source = root / "sample.ts"
            source.write_text(
                "// TODO(#42): link this work\n"
                "// TODO: no linked issue\n"
                "// Originally handled in documentation#66 and #67.\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "-C", str(root), "add", source.name], check=True)
            totals, files = measure.measure(root)
            for key in measure.REFERENCE_METRICS:
                self.assertEqual(totals[key], 1, key)
                self.assertEqual(files[0][key], 1, key)
            output = subprocess.run(
                [sys.executable, measure.__file__, str(root), "--top", "0"],
                check=True, capture_output=True, text=True,
            ).stdout.splitlines()
            self.assertEqual(
                output[1].split(" | ")[-3:],
                ["TODOs with an issue link", "TODOs without a link", "Other comments citing issues/PRs"],
            )
            self.assertEqual(output[2].split(" | ")[-3:], ["1", "1", "1"])

    def test_links_are_attributed_to_their_todo_only(self):
        cases = (
            ("// TODO: replace this https://github.com/owner/repo/issues/42", (1, 0, 0)),
            ("// todo(owner/repo#123): fix it", (1, 0, 0)),
            ("// TODO(#42): fix it (historical PR #66)", (1, 0, 1)),
            ("// TODO: fix it. Prior work is in #66.", (0, 1, 1)),
            ("// TODO(#42): fix it. TODO: test it.", (1, 1, 0)),
            ("/* TODO(#42): fix it.\n * Prior work: https://github.com/owner/repo/pull/66 */", (1, 0, 1)),
            ("// See https://github.com/owner/todo/issues/42", (0, 0, 1)),
            ("// TODOLIST: fix it", (0, 0, 0)),
            ("// TODO: https://example.com/?q=https://github.com/a/b/issues/9", (0, 1, 0)),
            ("// TODO: HTTPS://GitHub.Com/a/b/issues/9. Earlier work: a/b#8", (1, 0, 1)),
            ("// #2, TODO(#3) then TODO https://github.com/a/b/pull/4", (2, 0, 1)),
            ("// See #2. TODO: follow up. TODO(#3): fix it", (1, 1, 1)),
        )
        for comment, expected in cases:
            with self.subTest(comment=comment):
                self.assertEqual(tuple(measure.reference_stats([comment]).values()), expected)

    def test_generated_markers_must_be_in_header_comments(self):
        cases = (
            ('const warning = "Do not edit this setting"; // TODO(#42)\n', False),
            ('const warning = "normal"; // Do not edit\n', False),
            ('const warning = "normal";\n// Do not edit\n', False),
            ("// This is not a generated file\nconst x = 1;\n", False),
            ("// Do not edit the input directly\nconst x = 1;\n", False),
            ("/* Do not edit. */\nconst x = 1;\n", True),
            ("// Do not edit this file.\nconst x = 1;\n", True),
            ("#!/usr/bin/env node\n// @generated\nconst x = 1;\n", True),
            ("// Generated automatically by nearley\nconst x = 1;\n", True),
            ("/*\n * @generated\n */\nconst x = 1;\n", True),
            ("/*\nThis file was automatically generated.\n*/\nconst x = 1;\n", True),
            ("// This file is autogenerated by build.ts. DO NOT EDIT THIS FILE DIRECTLY.\n", True),
            ("// AUTO-GENERATED FILE, DO NOT EDIT\nconst x = 1;\n", True),
            ("// Parser tables. Do not edit manually.\nconst x = 1;\n", True),
            ("// Code generated by example. DO NOT EDIT.\nconst x = 1;\n", True),
            ("// DO NOT EDIT - this file is generated by example\nconst x = 1;\n", True),
            ("// This file is automatically @generated by example.\nconst x = 1;\n", True),
            ("// @param names are actually generated by a macro\nconst x = 1;\n", False),
            ("// Automatically generated names are checked here\nconst x = 1;\n", False),
            ("// Reads tokens, generated by the lexer\nconst x = 1;\n", False),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                _, code, _, _ = measure.scan_source(source, "typescript")
                self.assertEqual(measure.has_generated_header(source, code), expected)
