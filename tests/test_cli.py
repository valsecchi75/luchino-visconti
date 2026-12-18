import os, unittest
from tests.helpers import run_cli

class CliSkeleton(unittest.TestCase):
    def test_version(self):
        r = run_cli("--version")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "visconti 0.1.0")

    def test_unknown_command_is_usage_error(self):
        r = run_cli("non-esiste")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("ERRORE:", r.stderr)

    def test_no_command_prints_help_and_exits_2(self):
        r = run_cli()
        self.assertEqual(r.returncode, 2)
        self.assertIn("usage", (r.stdout + r.stderr).lower())

    def test_output_is_utf8_even_with_ascii_console(self):
        env = dict(os.environ, PYTHONIOENCODING="ascii")
        r = run_cli("--help", env=env)
        self.assertEqual(r.returncode, 0)
        self.assertIn("è", r.stdout)   # la descrizione del comando contiene «è»
