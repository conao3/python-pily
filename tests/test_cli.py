import subprocess
import sys
import unittest


class CliTests(unittest.TestCase):
    def run_cli(self, *args: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", "-m", "pily", *args],
            check=False,
            capture_output=True,
            text=True,
            input=stdin,
            timeout=10,
        )

    def test_help_mentions_expression_option(self) -> None:
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--expression", result.stdout)

    def test_batch_prints_every_form_without_a_prompt(self) -> None:
        result = self.run_cli("-e", '42 ; comment\n nil "ready"')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "value=42\nname='nil'\nvalue='ready'\n")
        self.assertEqual(result.stderr, "")

    def test_batch_comment_only(self) -> None:
        result = self.run_cli("--expression", "; no forms")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")

    def test_batch_reports_bad_input_without_partial_output(self) -> None:
        result = self.run_cli("-e", '42 "unfinished')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "pily: unexpected EOF in string\n")

    def test_repl_keeps_prompt_and_recovers_after_reader_errors(self) -> None:
        result = self.run_cli(stdin='; comment\n)\n"unfinished\n*a*\n42\n')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(
            result.stdout, "pily> pily> pily> pily> name='*a*'\npily> value=42\npily> "
        )
        self.assertEqual(
            result.stderr, "pily: unexpected )\npily: unexpected EOF in string\n"
        )

    def test_repl_exits_cleanly_on_eof(self) -> None:
        result = self.run_cli()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "pily> ")
        self.assertEqual(result.stderr, "")
