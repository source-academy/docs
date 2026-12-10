import subprocess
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
                                     comments_with_issue_refs=1, todos=1, parse_errors=0))
        self.assertEqual(files[0]["path"], "bundle.ts")
