# tests/test_approvals.py
import unittest
from tests.helpers import TempWorld
from visconti_engine.approvals import approval_state

PROD = "2026-12-17-spot"
BRIEF = f"produzioni/{PROD}/01-idea/brief.md"

def setup(w):
    w.cli("new-project", str(w.project), "--name", "Prova")
    w.cli("new-production", "Spot", "--date", "2026-12-17")
    (w.project / BRIEF).write_text("Una lattina.\nFine.\n", encoding="utf-8", newline="\n")

class Approvals(unittest.TestCase):
    def test_missing_then_approved(self):
        with TempWorld() as w:
            setup(w)
            self.assertEqual(approval_state(w.project, "brief", PROD), "missing")
            r = w.cli("approve", "brief", BRIEF, "--words", "sì va bene", "--production", PROD)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(approval_state(w.project, "brief", PROD), "approved")

    def test_edit_makes_it_modified(self):
        with TempWorld() as w:
            setup(w)
            w.cli("approve", "brief", BRIEF, "--words", "sì", "--production", PROD)
            (w.project / BRIEF).write_text("Due lattine.\n", encoding="utf-8")
            self.assertEqual(approval_state(w.project, "brief", PROD), "modified")

    def test_delete_makes_it_modified(self):
        with TempWorld() as w:
            setup(w)
            w.cli("approve", "brief", BRIEF, "--words", "sì", "--production", PROD)
            (w.project / BRIEF).unlink()
            self.assertEqual(approval_state(w.project, "brief", PROD), "modified")

    def test_windows_line_endings_keep_the_approval(self):
        with TempWorld() as w:
            setup(w)
            w.cli("approve", "brief", BRIEF, "--words", "sì", "--production", PROD)
            (w.project / BRIEF).write_bytes(b"Una lattina.\r\nFine.\r\n")
            self.assertEqual(approval_state(w.project, "brief", PROD), "approved")

    def test_approve_needs_words_and_an_existing_path(self):
        with TempWorld() as w:
            setup(w)
            blank = w.cli("approve", "brief", BRIEF, "--words", " ", "--production", PROD)
            self.assertEqual(blank.returncode, 2)
            absent = w.cli("approve", "brief", "non/esiste.md", "--words", "sì")
            self.assertEqual(absent.returncode, 2)
            # un comando sconosciuto esce anch'esso con 2: l'errore deve dire che cosa non va
            self.assertIn("--words", blank.stderr)
            self.assertIn("non/esiste.md", absent.stderr)
            self.assertEqual(approval_state(w.project, "brief", PROD), "missing")
            self.assertEqual(approval_state(w.project, "brief"), "missing")

    def test_path_outside_the_project_is_refused(self):
        with TempWorld() as w:
            setup(w)
            r = w.cli("approve", "brief", "../fuori.md", "--words", "sì")
            self.assertEqual(r.returncode, 2)
            self.assertIn("fuori.md", r.stderr)
            self.assertEqual(approval_state(w.project, "brief"), "missing")

    def test_same_gate_in_two_productions_is_separate(self):
        with TempWorld() as w:
            setup(w)
            w.cli("approve", "brief", BRIEF, "--words", "sì", "--production", PROD)
            self.assertEqual(approval_state(w.project, "brief", "2026-12-18-altro"), "missing")


# --- altri casi: le impronte, il record, i bordi del comando ---
import hashlib
import os
from datetime import datetime, timezone

from tests.helpers import run_cli
from visconti_engine import approvals, hashing, registers
from visconti_engine.errors import DataError, UsageError

NOW = datetime(2026, 12, 17, 9, 30, tzinfo=timezone.utc)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Hashing(unittest.TestCase):
    def test_text_suffixes_are_exactly_three(self):
        self.assertEqual(hashing.TEXT_SUFFIXES, {".md", ".json", ".txt"})

    def test_text_file_is_hashed_with_unix_line_endings(self):
        with TempWorld() as w:
            for name in ("a.md", "a.json", "a.txt", "A.MD"):   # il suffisso vale anche in maiuscolo
                f = w.project / name
                for raw in (b"uno\ndue\n", b"uno\r\ndue\r\n", b"uno\rdue\r", b"uno\r\ndue\r"):
                    f.write_bytes(raw)
                    self.assertEqual(hashing.file_sha256(f), sha(b"uno\ndue\n"), (name, raw))

    def test_text_change_changes_the_fingerprint(self):
        with TempWorld() as w:
            f = w.project / "a.md"
            f.write_bytes(b"uno\n")
            before = hashing.file_sha256(f)
            f.write_bytes(b"uno\n\n")   # una riga vuota in più è una modifica
            self.assertNotEqual(hashing.file_sha256(f), before)

    def test_other_files_are_hashed_byte_for_byte(self):
        with TempWorld() as w:
            f = w.project / "foto.png"
            f.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\r" * 3)
            self.assertEqual(hashing.file_sha256(f), sha(b"\x89PNG\r\n\x1a\n\r\r\r"))
            g = w.project / "senza suffisso"
            g.write_bytes(b"uno\r\n")
            self.assertEqual(hashing.file_sha256(g), sha(b"uno\r\n"))

    def test_target_of_a_file_is_its_fingerprint(self):
        with TempWorld() as w:
            f = w.project / "a.md"
            f.write_bytes(b"uno\r\n")
            self.assertEqual(hashing.target_sha256(f), hashing.file_sha256(f))

    def test_folder_fingerprint_is_the_sorted_list_of_its_files(self):
        with TempWorld() as w:
            folder = w.project / "tavole è"
            (folder / "b" / "vuota").mkdir(parents=True)   # le cartelle non contano
            (folder / "z.txt").write_bytes(b"zeta\r\n")
            (folder / "b" / "uno.png").write_bytes(b"\x00\r\n")
            (folder / "a.md").write_bytes(b"alfa\n")
            alfa, uno, zeta = sha(b"alfa\n"), sha(b"\x00\r\n"), sha(b"zeta\n")
            listing = f"a.md\t{alfa}\nb/uno.png\t{uno}\nz.txt\t{zeta}\n"
            self.assertEqual(hashing.target_sha256(folder), sha(listing.encode("utf-8")))

    def test_folder_fingerprint_follows_its_files(self):
        with TempWorld() as w:
            folder = w.project / "tavole"
            folder.mkdir()
            (folder / "a.md").write_bytes(b"alfa\n")
            start = hashing.target_sha256(folder)
            (folder / "a.md").write_bytes(b"alfa\r\n")          # stesso testo, fine riga Windows
            self.assertEqual(hashing.target_sha256(folder), start)
            (folder / "vuota").mkdir()                            # una cartella vuota non cambia niente
            self.assertEqual(hashing.target_sha256(folder), start)
            (folder / "a.md").rename(folder / "b.md")            # stesso contenuto, altro nome
            renamed = hashing.target_sha256(folder)
            self.assertNotEqual(renamed, start)
            (folder / "c.md").write_bytes(b"")                   # un file in più
            self.assertNotEqual(hashing.target_sha256(folder), renamed)

    def test_empty_folder_has_the_fingerprint_of_an_empty_list(self):
        with TempWorld() as w:
            folder = w.project / "vuota"
            folder.mkdir()
            self.assertEqual(hashing.target_sha256(folder), sha(b""))


class ApproveRecord(unittest.TestCase):
    def test_record_has_the_words_the_fingerprints_and_the_owner(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova", "--owner", "lei")
            w.cli("new-production", "Spot", "--date", "2026-12-17")
            (w.project / BRIEF).write_bytes(b"Una lattina.\r\nFine.\r\n")
            written = approvals.approve(w.project, "brief", [BRIEF], "  sì, così è  ", production=PROD, now=NOW)
            self.assertEqual(written, {
                "seq": 1,
                "ts": "2026-12-17T09:30:00+00:00",
                "kind": "approval",
                "what": "brief",
                "production": PROD,
                "paths": [{"path": BRIEF, "sha256": sha(b"Una lattina.\nFine.\n")}],
                "words": "  sì, così è  ",   # le parole dell'utente, com'erano
                "by": "lei",
            })
            self.assertEqual(registers.read(w.project, "approvals"), [written])

    def test_by_and_no_production(self):
        with TempWorld() as w:
            setup(w)
            written = approvals.approve(w.project, "stile", [BRIEF], "ok", by="un'altra")
            self.assertEqual((written["by"], written["production"]), ("un'altra", None))
            self.assertEqual(approval_state(w.project, "stile"), "approved")
            self.assertEqual(approval_state(w.project, "stile", PROD), "missing")

    def test_project_wide_and_production_approvals_are_separate(self):
        with TempWorld() as w:
            setup(w)
            approvals.approve(w.project, "brief", [BRIEF], "sì", production=PROD)
            self.assertEqual(approval_state(w.project, "brief"), "missing")

    def test_paths_are_root_relative_posix_whatever_was_given(self):
        with TempWorld() as w:
            setup(w)
            given = [
                str(w.project / BRIEF),                          # assoluto, sotto la radice
                BRIEF.replace("/", os.sep),                      # con le barre del sistema
                f"produzioni/{PROD}/02-storia/../01-idea/brief.md",   # lo stesso file, detto in un altro modo
                f"produzioni/{PROD}/02-storia",                  # una cartella
            ]
            written = approvals.approve(w.project, "brief", given, "sì", production=PROD)
            self.assertEqual([entry["path"] for entry in written["paths"]],
                             [BRIEF, f"produzioni/{PROD}/02-storia"])   # i doppioni una volta sola

    def test_duplicates_keep_the_first_seen_order(self):
        with TempWorld() as w:
            setup(w)
            other = f"produzioni/{PROD}/01-idea/note.txt"
            (w.project / other).write_text("nota\n", encoding="utf-8")
            written = approvals.approve(w.project, "brief", [other, BRIEF, other, BRIEF], "sì")
            self.assertEqual([entry["path"] for entry in written["paths"]], [other, BRIEF])

    def test_refusals_write_nothing(self):
        with TempWorld() as w:
            setup(w)
            (w.project.parent / "fuori.md").write_text("fuori\n", encoding="utf-8")
            refused = {
                "parole vuote": lambda: approvals.approve(w.project, "brief", [BRIEF], " \t\n"),
                "che cosa vuoto": lambda: approvals.approve(w.project, "  ", [BRIEF], "sì"),
                "nessun percorso": lambda: approvals.approve(w.project, "brief", [], "sì"),
                "percorso che non c'è": lambda: approvals.approve(w.project, "brief", [BRIEF, "non/esiste.md"], "sì"),
                "fuori, ma esiste": lambda: approvals.approve(w.project, "brief", ["../fuori.md"], "sì"),
                "fuori, assoluto": lambda: approvals.approve(
                    w.project, "brief", [str(w.project.parent / "fuori.md")], "sì"),
                "la radice intera": lambda: approvals.approve(w.project, "brief", ["."], "sì"),
                "produzione che non c'è": lambda: approvals.approve(
                    w.project, "brief", [BRIEF], "sì", production="2026-12-18-altro"),
                "produzione che è un percorso": lambda: approvals.approve(
                    w.project, "brief", [BRIEF], "sì", production=".."),
            }
            for case, call in refused.items():
                with self.subTest(case):
                    self.assertRaises(UsageError, call)
            self.assertEqual(registers.read(w.project, "approvals"), [])

    def test_what_is_stored_without_spaces_around(self):
        with TempWorld() as w:
            setup(w)
            written = approvals.approve(w.project, " brief ", [BRIEF], "sì", production=PROD)
            self.assertEqual(written["what"], "brief")
            self.assertEqual(approval_state(w.project, "brief", PROD), "approved")


class ApprovalState(unittest.TestCase):
    def test_the_last_approval_is_the_one_that_counts(self):
        with TempWorld() as w:
            setup(w)
            approvals.approve(w.project, "brief", [BRIEF], "sì", production=PROD)
            (w.project / BRIEF).write_text("Due lattine.\n", encoding="utf-8")
            self.assertEqual(approval_state(w.project, "brief", PROD), "modified")
            approvals.approve(w.project, "brief", [BRIEF], "sì, anche così", production=PROD)
            self.assertEqual(approval_state(w.project, "brief", PROD), "approved")

    def test_text_put_back_as_it_was_is_approved_again(self):
        with TempWorld() as w:
            setup(w)
            approvals.approve(w.project, "brief", [BRIEF], "sì", production=PROD)
            (w.project / BRIEF).write_text("Due lattine.\n", encoding="utf-8")
            (w.project / BRIEF).write_bytes(b"Una lattina.\nFine.\n")
            self.assertEqual(approval_state(w.project, "brief", PROD), "approved")

    def test_one_modified_file_among_many_is_enough(self):
        with TempWorld() as w:
            setup(w)
            other = f"produzioni/{PROD}/01-idea/note.txt"
            (w.project / other).write_text("nota\n", encoding="utf-8")
            approvals.approve(w.project, "brief", [BRIEF, other], "sì", production=PROD)
            self.assertEqual(approval_state(w.project, "brief", PROD), "approved")
            (w.project / other).write_text("un'altra nota\n", encoding="utf-8")
            self.assertEqual(approval_state(w.project, "brief", PROD), "modified")

    def test_an_approved_folder_follows_its_files(self):
        with TempWorld() as w:
            setup(w)
            folder = f"produzioni/{PROD}/01-idea"
            approvals.approve(w.project, "idea", [folder], "sì", production=PROD)
            self.assertEqual(approval_state(w.project, "idea", PROD), "approved")
            (w.project / folder / "aggiunta.md").write_text("in più\n", encoding="utf-8")
            self.assertEqual(approval_state(w.project, "idea", PROD), "modified")

    def test_other_gates_do_not_count(self):
        with TempWorld() as w:
            setup(w)
            approvals.approve(w.project, "storia", [BRIEF], "sì", production=PROD)
            self.assertEqual(approval_state(w.project, "brief", PROD), "missing")

    def test_budget_records_in_the_same_register_do_not_count(self):
        with TempWorld() as w:
            setup(w)
            budget = {"kind": "budget", "what": "brief", "production": PROD, "amount": "50", "words": "sì"}
            registers.append(w.project, "approvals", budget)
            self.assertEqual(approval_state(w.project, "brief", PROD), "missing")
            approvals.approve(w.project, "brief", [BRIEF], "sì", production=PROD)
            registers.append(w.project, "approvals", budget)   # dopo l'approvazione: l'ultima resta lei
            self.assertEqual(approval_state(w.project, "brief", PROD), "approved")

    def test_damaged_register_is_a_data_error(self):
        with TempWorld() as w:
            setup(w)
            approvals.approve(w.project, "brief", [BRIEF], "sì", production=PROD)
            f = w.project / "registro" / "approvals.jsonl"
            f.write_text(f.read_text(encoding="utf-8") + '{"kind": "appr', encoding="utf-8")
            with self.assertRaises(DataError) as ctx:
                approval_state(w.project, "brief", PROD)
            self.assertIn("approvals.jsonl", str(ctx.exception))
            self.assertIn("riga 2", str(ctx.exception))

    def test_approval_without_usable_paths_is_a_data_error(self):
        for paths in (None, [], "brief.md", [{"path": BRIEF}], [{"path": 3, "sha256": "x"}]):
            with self.subTest(paths=paths), TempWorld() as w:
                setup(w)
                record = {"kind": "approval", "what": "brief", "production": PROD, "words": "sì", "by": "lei"}
                if paths is not None:
                    record["paths"] = paths
                registers.append(w.project, "approvals", record)
                with self.assertRaises(DataError) as ctx:
                    approval_state(w.project, "brief", PROD)
                self.assertIn("approvals", str(ctx.exception))
                self.assertIn("seq 1", str(ctx.exception))


class ApproveCommand(unittest.TestCase):
    def test_prints_what_and_the_recorded_paths(self):
        with TempWorld() as w:
            setup(w)
            other = f"produzioni/{PROD}/01-idea/note.txt"
            (w.project / other).write_text("nota\n", encoding="utf-8")
            r = w.cli("approve", "brief", str(w.project / BRIEF), other, BRIEF,
                      "--words", "sì, così è", "--production", PROD)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.splitlines(), ["Approvato: brief", BRIEF, other])
            self.assertEqual(r.stderr, "")
            (record,) = registers.read(w.project, "approvals")
            self.assertEqual(record["words"], "sì, così è")
            self.assertEqual([entry["path"] for entry in record["paths"]], [BRIEF, other])

    def test_relative_path_is_read_from_the_project_root_not_from_where_you_are(self):
        with TempWorld() as w:
            setup(w)
            inside = w.project / "produzioni" / PROD / "01-idea"
            r = run_cli("approve", "brief", BRIEF, "--words", "sì", "--production", PROD, cwd=inside, env=w.env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(approval_state(w.project, "brief", PROD), "approved")
            # «brief.md» c'è nella cartella in cui si è, non nella radice: non vale
            r = run_cli("approve", "altro", "brief.md", "--words", "sì", cwd=inside, env=w.env)
            self.assertEqual(r.returncode, 2)
            self.assertIn("brief.md", r.stderr)
            self.assertEqual(approval_state(w.project, "altro"), "missing")

    def test_project_option_from_elsewhere(self):
        with TempWorld() as w:
            setup(w)
            r = run_cli("--project", w.project, "approve", "brief", BRIEF, "--words", "sì", cwd=w.home, env=w.env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(approval_state(w.project, "brief"), "approved")

    def test_existing_file_outside_the_project_is_refused(self):
        with TempWorld() as w:
            setup(w)
            outside = w.project.parent / "fuori.md"
            outside.write_text("fuori\n", encoding="utf-8")
            for given in ("../fuori.md", str(outside)):
                r = w.cli("approve", "brief", given, "--words", "sì")
                self.assertEqual(r.returncode, 2, given)
                self.assertIn("fuori.md", r.stderr)
                self.assertIn("fuori dal progetto", r.stderr)
            self.assertEqual(approval_state(w.project, "brief"), "missing")

    def test_refusals_are_one_line_and_name_what_is_wrong(self):
        with TempWorld() as w:
            setup(w)
            cases = {
                "2026-12-18-altro": ("approve", "brief", BRIEF, "--words", "sì", "--production", "2026-12-18-altro"),
                "--words": ("approve", "brief", BRIEF),
                "PATH": ("approve", "brief", "--words", "sì"),
            }
            for named, call in cases.items():
                with self.subTest(named):
                    r = w.cli(*call)
                    self.assertEqual(r.returncode, 2)
                    self.assertTrue(r.stderr.startswith("ERRORE:"), r.stderr)
                    self.assertEqual(len(r.stderr.splitlines()), 1, r.stderr)
                    self.assertIn(named, r.stderr)
                    self.assertEqual(r.stdout, "")
            blank = w.cli("approve", " ", BRIEF, "--words", "sì")
            self.assertEqual(blank.returncode, 2)
            self.assertTrue(blank.stderr.startswith("ERRORE:"), blank.stderr)
            self.assertEqual(registers.read(w.project, "approvals"), [])

    def test_damaged_register_exits_3_without_a_traceback(self):
        with TempWorld() as w:
            setup(w)
            (w.project / "registro" / "approvals.jsonl").write_text('{"kind": "appr', encoding="utf-8")
            r = w.cli("approve", "brief", BRIEF, "--words", "sì", "--production", PROD)
            self.assertEqual(r.returncode, 3)
            self.assertTrue(r.stderr.startswith("ERRORE:"), r.stderr)
            self.assertIn("approvals.jsonl", r.stderr)
            self.assertNotIn("Traceback", r.stderr)
