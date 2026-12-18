# tests/test_keys.py
import json, os, unittest
import contextlib
import io
import subprocess
import sys
from unittest import mock
from tests.helpers import VISCONTI, TempWorld
from visconti_engine import keys
from visconti_engine import cli
from visconti_engine.errors import UsageError

SECRET = "sk-NON-DEVE-COMPARIRE-123"
TYPED = "sk-FINTA-999"   # un valore scritto per sbaglio nel comando: non è un nome valido
BAD_NAME = "nome di chiave non valido"

def write_env(w, raw: bytes):
    f = w.home / "secrets" / "chiavi.env"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(raw)


def keys_path(w):
    return w.home / "secrets" / "chiavi.env"


@contextlib.contextmanager
def at_home(w, **extra):
    """Dentro il processo dei test la cartella personale è quella finta, mai quella vera."""
    with mock.patch.dict(os.environ, {"VISCONTI_HOME": str(w.home), **extra}):
        yield


def run_main(w, *argv, typed=None, terminal=True):
    """Lancia il motore dentro il processo, con un terminale finto e una digitazione finta."""
    out, err = io.StringIO(), io.StringIO()
    with at_home(w), \
            mock.patch.object(cli, "_stdin_is_terminal", return_value=terminal), \
            mock.patch.object(cli.getpass, "getpass", side_effect=[typed]) as asked, \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(list(argv))
    return code, out.getvalue(), err.getvalue(), asked


class Parse(unittest.TestCase):
    def test_forms(self):
        text = "\ufeff# Meta\r\nA='uno'\r\nB=\"due=2\"\r\nC=tre\r\nD=''\r\n\r\nE='it''s'\r\n"
        self.assertEqual(keys.parse_env(text), {"A": "uno", "B": "due=2", "C": "tre", "D": "", "E": "it''s"})
    def test_set_key_text_replaces_and_appends(self):
        out = keys.set_key_text("# x\nA='1'\nB='2'\n", "A", "9")
        self.assertEqual(out, "# x\nA='9'\nB='2'\n")
        self.assertEqual(keys.set_key_text("A='1'\n", "Z", "7"), "A='1'\nZ='7'\n")

    def test_lines_that_are_not_keys_are_ignored(self):
        text = "senza uguale\nmin=1\n1A=2\n =x\n#C=3\nexport D=4\n  B = ' due ' \t\n"
        self.assertEqual(keys.parse_env(text), {"B": " due "})

    def test_last_duplicate_wins(self):
        self.assertEqual(keys.parse_env("A=1\nB=2\nA=3\n"), {"A": "3", "B": "2"})

    def test_only_one_matching_pair_of_quotes_is_removed(self):
        text = "A='\nB='x\"\nC=\"'y'\"\nD=x # non è un commento\n"
        self.assertEqual(keys.parse_env(text), {"A": "'", "B": "'x\"", "C": "'y'", "D": "x # non è un commento"})


class SetKeyText(unittest.TestCase):
    def test_later_lines_with_the_same_name_are_removed(self):
        out = keys.set_key_text("A='1'\n# x\nA='2'\nB='3'\nA=4", "A", "9")
        self.assertEqual(out, "A='9'\n# x\nB='3'\n")
        self.assertEqual(keys.parse_env(out), {"A": "9", "B": "3"})

    def test_appends_after_a_text_without_final_newline(self):
        self.assertEqual(keys.set_key_text("A='1'", "Z", "7"), "A='1'\nZ='7'\n")
        self.assertEqual(keys.set_key_text("", "Z", "7"), "Z='7'\n")

    def test_notepad_file_keeps_bom_and_windows_newlines(self):
        text = "\ufeffA='1'\r\n# x\r\nB=2\r\n"
        self.assertEqual(keys.set_key_text(text, "A", "9"), "\ufeffA='9'\r\n# x\r\nB=2\r\n")
        self.assertEqual(keys.set_key_text(text, "B", "9"), "\ufeffA='1'\r\n# x\r\nB='9'\r\n")
        self.assertEqual(keys.set_key_text(text, "Z", "7"), text + "Z='7'\r\n")

    def test_what_is_written_is_read_back(self):
        for value in ("a=b==", "it's", '"tra virgolette"', "'tra apici'", " con spazi ", "con # cancelletto"):
            with self.subTest(value=value):
                self.assertEqual(keys.parse_env(keys.set_key_text("A='1'\n", "K", value))["K"], value)

    def test_empty_or_multiline_value_is_refused_without_showing_it(self):
        cases = {"vuoto": "", "a capo": f"{SECRET}\nALTRA='x'", "ritorno": f"{SECRET}\r"}
        for case, value in cases.items():
            with self.subTest(case=case):
                with self.assertRaises(UsageError) as caught:
                    keys.set_key_text("A='1'\n", "MUSE_API_KEY", value)
                self.assertIn("MUSE_API_KEY", str(caught.exception))
                self.assertNotIn(SECRET, str(caught.exception))

    def test_bad_name_is_refused_without_repeating_it(self):
        with self.assertRaises(UsageError) as caught:
            keys.set_key_text("", "muse key", "x")
        self.assertIn(BAD_NAME, str(caught.exception))
        self.assertIn("MUSE_API_KEY", str(caught.exception))   # l'esempio di un nome giusto
        self.assertNotIn("muse key", str(caught.exception))

    def test_value_that_cannot_be_written_is_refused_without_showing_it(self):
        with self.assertRaises(UsageError) as caught:
            keys.set_key_text("A='1'\n", "MUSE_API_KEY", SECRET + chr(0xD83D))
        said = str(caught.exception)
        self.assertIn("MUSE_API_KEY", said)
        self.assertNotIn(SECRET, said)
        self.assertNotIn("d83d", said.lower())
        said.encode("utf-8")   # il messaggio stesso si può stampare


class Check(unittest.TestCase):
    def test_states_and_no_value_in_output(self):
        with TempWorld() as w:
            write_env(w, f"\ufeffMUSE_API_KEY='{SECRET}'\r\nVUOTA=''\r\n".encode("utf-8"))
            r = w.cli("keys", "check", "MANCA", "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            got = {k["name"]: (k["state"], k["source"]) for k in json.loads(r.stdout)}
            self.assertEqual(got, {"MUSE_API_KEY": ("presente", "file"),
                                   "VUOTA": ("vuota", "file"),
                                   "MANCA": ("mancante", None)})
            self.assertNotIn(SECRET, r.stdout + r.stderr)
            plain = w.cli("keys", "check")
            self.assertNotIn(SECRET, plain.stdout + plain.stderr)

    def test_environment_wins(self):
        with TempWorld() as w:
            write_env(w, b"MUSE_API_KEY=''\n")
            env = dict(w.env, MUSE_API_KEY=SECRET)
            r = w.cli("keys", "check", "MUSE_API_KEY", "--json", env=env)
            self.assertEqual(json.loads(r.stdout)[0]["source"], "ambiente")
            self.assertNotIn(SECRET, r.stdout + r.stderr)

    def test_no_file_is_not_an_error(self):
        with TempWorld() as w:
            r = w.cli("keys", "check", "X_KEY", "--json")
            self.assertEqual(r.returncode, 0)
            self.assertEqual(json.loads(r.stdout)[0]["state"], "mancante")

    def test_empty_environment_variable_still_wins(self):
        with TempWorld() as w:
            write_env(w, f"PROVA_KEY='{SECRET}'\n".encode("utf-8"))
            r = w.cli("keys", "check", "PROVA_KEY", "--json", env=dict(w.env, PROVA_KEY=""))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout), [{"name": "PROVA_KEY", "state": "vuota", "source": "ambiente"}])

    def test_asked_names_first_then_the_file_in_its_order(self):
        with TempWorld() as w:
            write_env(w, b"B_KEY='1'\nA_KEY='2'\nC_KEY='3'\n")
            r = w.cli("keys", "check", "Z_KEY", "A_KEY", "Z_KEY", "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual([k["name"] for k in json.loads(r.stdout)], ["Z_KEY", "A_KEY", "B_KEY", "C_KEY"])

    def test_plain_output_one_line_per_key(self):
        with TempWorld() as w:
            write_env(w, f"PROVA_KEY='{SECRET}'\nVUOTA_KEY=''\n".encode("utf-8"))
            r = w.cli("keys", "check", "MANCA_KEY", "AMBIENTE_KEY", env=dict(w.env, AMBIENTE_KEY=SECRET))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.splitlines(), ["MANCA_KEY: mancante",
                                                     "AMBIENTE_KEY: presente (ambiente)",
                                                     "PROVA_KEY: presente (file)",
                                                     "VUOTA_KEY: vuota (file)"])
            self.assertNotIn(SECRET, r.stdout + r.stderr)

    def test_bad_name(self):
        with TempWorld() as w:
            r = w.cli("keys", "check", "X_KEY", "muse key", "--json")
            self.assertEqual(r.returncode, 2)
            self.assertIn(BAD_NAME, r.stderr)
            self.assertNotIn("muse key", r.stderr)
            self.assertTrue(r.stderr.startswith("ERRORE:"), r.stderr)
            self.assertEqual(r.stdout, "")

    def test_file_that_is_not_utf8(self):
        with TempWorld() as w:
            write_env(w, b"PROVA_KEY='\xff" + SECRET.encode("ascii") + b"'\n")
            r = w.cli("keys", "check", "--json")
            self.assertEqual(r.returncode, 3)
            self.assertIn("chiavi.env", r.stderr)
            self.assertEqual(len(r.stderr.splitlines()), 1, r.stderr)
            self.assertNotIn(SECRET, r.stdout + r.stderr)


class NothingTypedComesBack(unittest.TestCase):
    """Quello che si scrive dopo `keys` non torna nell'uscita: potrebbe essere una chiave."""

    WRONG = {
        "valore dopo il nome": ("keys", "set", "PROVA_KEY", TYPED),
        "opzione prima del nome": ("keys", "set", f"--value={TYPED}", "PROVA_KEY"),
        "opzione dopo il nome": ("keys", "set", "PROVA_KEY", f"--value={TYPED}"),
        "opzione e valore separati": ("keys", "set", "PROVA_KEY", "--value", TYPED),
        "opzione senza nome": ("keys", "set", f"--value={TYPED}"),
        "valore al posto del nome": ("keys", "set", TYPED),
        "valore dopo due trattini": ("keys", "set", "--", TYPED),
        "check di un valore": ("keys", "check", TYPED),
        "check con un'opzione": ("keys", "check", "PROVA_KEY", f"--value={TYPED}"),
        "check con --json che porta un valore": ("keys", "check", f"--json={TYPED}"),
        "valore al posto dell'azione": ("keys", TYPED),
        "opzione prima dell'azione": ("keys", f"--value={TYPED}", "set", "PROVA_KEY"),
        "opzione prima di keys": (f"--value={TYPED}", "keys", "set", "PROVA_KEY"),
    }

    def test_no_typed_text_in_the_output_and_nothing_written(self):
        for case, argv in self.WRONG.items():
            with self.subTest(case=case), TempWorld() as w:
                r = w.cli(*argv)
                self.assertEqual(r.returncode, 2)
                self.assertNotIn(TYPED, r.stdout + r.stderr)
                self.assertEqual(r.stdout, "")
                self.assertTrue(r.stderr.startswith("ERRORE:"), r.stderr)
                self.assertEqual(len(r.stderr.splitlines()), 1, r.stderr)
                self.assertFalse(keys_path(w).exists())

    def test_a_value_in_the_command_is_refused_before_the_terminal(self):
        for argv in (("keys", "set", "PROVA_KEY", TYPED), ("keys", "set", "PROVA_KEY", f"--value={TYPED}"),
                     ("keys", "set", "muse key", TYPED)):
            with self.subTest(parts=len(argv)), TempWorld() as w:
                code, out, err, asked = run_main(w, *argv, typed=SECRET)   # anche con un terminale vero
                self.assertEqual((code, out), (2, ""))
                asked.assert_not_called()
                self.assertIn("non si scrive nel comando", err)
                self.assertIn("cronologia", err)
                self.assertNotIn("nel tuo terminale", err)
                self.assertNotIn(TYPED, err)
                self.assertNotIn(SECRET, err)
                self.assertFalse(keys_path(w).exists())

    def test_a_valid_name_may_be_named(self):
        with TempWorld() as w:
            r = w.cli("keys", "check", "PROVA_KEY")
            self.assertEqual((r.returncode, r.stdout), (0, "PROVA_KEY: mancante\n"))

    def test_other_commands_keep_their_messages(self):
        with TempWorld() as w:
            r = w.cli("spend", "di troppo")
            self.assertEqual(r.returncode, 2)
            self.assertEqual(r.stderr, "ERRORE: unrecognized arguments: di troppo\n")

    def test_sources_spell_the_bom_as_an_escape(self):
        # un U+FEFF scritto così com'è non si vede: chi riscrive la riga lo perde senza accorgersene
        for source in (keys.__file__, __file__):
            with self.subTest(source=os.path.basename(source)), open(source, encoding="utf-8") as stream:
                self.assertNotIn(chr(0xFEFF), stream.read())


class GetKey(unittest.TestCase):
    def test_environment_first_then_file_and_empty_is_none(self):
        with TempWorld() as w:
            write_env(w, b"\xef\xbb\xbfIN_FILE_KEY='dal file'\r\nEMPTY_KEY=''\r\nBOTH_KEY='dal file'\r\n")
            with at_home(w, BOTH_KEY="dall'ambiente", ENV_KEY="solo ambiente"):
                self.assertEqual(keys.get_key("IN_FILE_KEY"), "dal file")
                self.assertEqual(keys.get_key("BOTH_KEY"), "dall'ambiente")
                self.assertEqual(keys.get_key("ENV_KEY"), "solo ambiente")
                self.assertIsNone(keys.get_key("EMPTY_KEY"))
                self.assertIsNone(keys.get_key("ABSENT_KEY"))
            with at_home(w, BOTH_KEY=""):
                self.assertIsNone(keys.get_key("BOTH_KEY"))

    def test_no_file(self):
        with TempWorld() as w, at_home(w):
            self.assertEqual(keys.keys_file(), keys_path(w))
            self.assertIsNone(keys.get_key("ABSENT_KEY"))


class Terminal(unittest.TestCase):
    """`keys set` deve distinguere una persona alla tastiera da un programma che lancia il comando."""

    def is_terminal(self, stream):
        with stream, mock.patch.object(sys, "stdin", stream):
            return cli._stdin_is_terminal()

    def test_null_device_is_not_a_terminal(self):   # su Windows qui `isatty()` dice di sì
        self.assertFalse(self.is_terminal(open(os.devnull, "r")))

    def test_pipe_is_not_a_terminal(self):
        read_end, write_end = os.pipe()
        os.close(write_end)
        self.assertFalse(self.is_terminal(os.fdopen(read_end, "r")))

    def test_missing_stdin_is_not_a_terminal(self):
        with mock.patch.object(sys, "stdin", None):
            self.assertFalse(cli._stdin_is_terminal())

    def test_a_real_console_is_a_terminal(self):
        try:
            if os.name == "nt":
                stream = open("CONIN$", "r")
            else:
                import pty
                master, slave = pty.openpty()
                self.addCleanup(os.close, master)
                stream = os.fdopen(slave, "r")
        except OSError:
            self.skipTest("qui non c'è una console da aprire")
        self.assertTrue(self.is_terminal(stream))


class Set(unittest.TestCase):
    def test_refuses_without_a_terminal(self):
        with TempWorld() as w:
            r = w.cli("keys", "set", "MUSE_API_KEY")   # stdin non è un terminale
            self.assertEqual(r.returncode, 2)
            self.assertIn("nel tuo terminale", r.stderr)
            self.assertEqual(r.stderr.strip(), "ERRORE: questo comando va lanciato da te, nel tuo terminale: "
                                               "la chiave non deve passare dalla chat")
            self.assertFalse(keys_path(w).exists())
    def test_bad_name(self):
        with TempWorld() as w:
            r = w.cli("keys", "set", "muse key")
            self.assertEqual(r.returncode, 2)
            self.assertIn(BAD_NAME, r.stderr)
            self.assertNotIn("nel tuo terminale", r.stderr)
            self.assertNotIn("muse key", r.stderr)

    def test_a_value_piped_in_is_refused(self):
        with TempWorld() as w:
            r = subprocess.run([sys.executable, str(VISCONTI), "keys", "set", "MUSE_API_KEY"],
                               cwd=w.project, env=w.env, input=SECRET + "\n",
                               capture_output=True, text=True, encoding="utf-8", timeout=60)
            self.assertEqual(r.returncode, 2)
            self.assertIn("nel tuo terminale", r.stderr)
            self.assertNotIn(SECRET, r.stdout + r.stderr)
            self.assertFalse(keys_path(w).exists())

    def test_refusal_leaves_an_existing_file_alone(self):
        with TempWorld() as w:
            write_env(w, b"MUSE_API_KEY='vecchia'\n")
            code, out, err, asked = run_main(w, "keys", "set", "MUSE_API_KEY", typed=SECRET, terminal=False)
            self.assertEqual(code, 2)
            asked.assert_not_called()
            self.assertEqual(keys_path(w).read_bytes(), b"MUSE_API_KEY='vecchia'\n")

    def test_writes_from_the_terminal_and_never_shows_the_value(self):
        with TempWorld() as w:
            code, out, err, asked = run_main(w, "keys", "set", "MUSE_API_KEY", typed=SECRET)
            self.assertEqual((code, err), (0, ""))
            asked.assert_called_once()
            self.assertIn("MUSE_API_KEY", out)
            self.assertNotIn(SECRET, out + err + str(asked.call_args))
            self.assertEqual(keys_path(w).read_bytes(), f"MUSE_API_KEY='{SECRET}'\n".encode("utf-8"))
            self.assertEqual([p.name for p in keys_path(w).parent.iterdir()], ["chiavi.env"])
            r = w.cli("keys", "check", "--json")
            self.assertEqual(json.loads(r.stdout), [{"name": "MUSE_API_KEY", "state": "presente", "source": "file"}])
            self.assertNotIn(SECRET, r.stdout + r.stderr)

    def test_spaces_around_a_pasted_value_are_dropped(self):
        with TempWorld() as w:
            code, out, err, _ = run_main(w, "keys", "set", "MUSE_API_KEY", typed=f"  {SECRET}\t ")
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(keys_path(w).read_bytes(), f"MUSE_API_KEY='{SECRET}'\n".encode("utf-8"))
            code, out, err, _ = run_main(w, "keys", "set", "ALTRA_KEY", typed="   ")
            self.assertEqual(code, 2)
            self.assertEqual(keys_path(w).read_bytes(), f"MUSE_API_KEY='{SECRET}'\n".encode("utf-8"))

    def test_replaces_a_key_and_keeps_the_rest_of_a_notepad_file(self):
        with TempWorld() as w:
            write_env(w, "\ufeff# le mie chiavi è\r\nALTRA_KEY='resta'\r\nMUSE_API_KEY='vecchia'\r\n".encode("utf-8"))
            code, out, err, _ = run_main(w, "keys", "set", "MUSE_API_KEY", typed=SECRET)
            self.assertEqual((code, err), (0, ""))
            expected = f"\ufeff# le mie chiavi è\r\nALTRA_KEY='resta'\r\nMUSE_API_KEY='{SECRET}'\r\n"
            self.assertEqual(keys_path(w).read_bytes(), expected.encode("utf-8"))

    @unittest.skipIf(os.name == "nt", "su Windows i permessi 0o600 non esistono")
    def test_file_is_for_the_owner_only(self):
        with TempWorld() as w:
            run_main(w, "keys", "set", "MUSE_API_KEY", typed=SECRET)
            self.assertEqual(keys_path(w).stat().st_mode & 0o777, 0o600)

    def test_empty_value_writes_nothing(self):
        with TempWorld() as w:
            code, out, err, _ = run_main(w, "keys", "set", "MUSE_API_KEY", typed="")
            self.assertEqual(code, 2)
            self.assertIn("MUSE_API_KEY", err)
            self.assertFalse(keys_path(w).exists())

    def test_value_that_cannot_be_written_is_a_usage_error(self):
        with TempWorld() as w:
            code, out, err, _ = run_main(w, "keys", "set", "MUSE_API_KEY", typed=SECRET + chr(0xD83D))
            self.assertEqual((code, out), (2, ""))
            self.assertIn("MUSE_API_KEY", err)
            self.assertNotIn(SECRET, err)
            self.assertNotIn("d83d", err.lower())
            self.assertNotIn("UnicodeEncodeError", err)
            self.assertEqual(len(err.splitlines()), 1, err)
            self.assertFalse(keys_path(w).exists())

    def test_interrupted_typing_writes_nothing_and_shows_no_traceback(self):
        for stop in (KeyboardInterrupt(), EOFError()):
            with self.subTest(stop=type(stop).__name__), TempWorld() as w:
                code, out, err, _ = run_main(w, "keys", "set", "MUSE_API_KEY", typed=stop)
                self.assertEqual(code, 2)
                self.assertTrue(err.startswith("ERRORE:"), err)
                self.assertEqual(len(err.splitlines()), 1, err)
                self.assertFalse(keys_path(w).exists())

    def test_file_that_is_not_utf8_is_not_overwritten(self):
        with TempWorld() as w:
            raw = b"PROVA_KEY='\xff'\n"
            write_env(w, raw)
            code, out, err, _ = run_main(w, "keys", "set", "MUSE_API_KEY", typed=SECRET)
            self.assertEqual(code, 3)
            self.assertIn("chiavi.env", err)
            self.assertNotIn(SECRET, out + err)
            self.assertEqual(keys_path(w).read_bytes(), raw)
