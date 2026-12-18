# tests/test_status.py
import json, os, sys, unittest
from pathlib import Path
from unittest import mock
from tests.helpers import TempWorld, run_cli
from visconti_engine import doctor
from visconti_engine import status as status_module

PROD = "2026-12-17-spot"
BRIEF = f"produzioni/{PROD}/01-idea/brief.md"

def status(w):
    r = w.cli("status", "--json")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)

def tree(folder):
    """Tutto quello che c'è sotto una cartella: serve a dire che un comando non ha scritto niente."""
    return sorted(str(path.relative_to(folder)) for path in folder.rglob("*"))

class Status(unittest.TestCase):
    def test_outside_a_project(self):
        with TempWorld() as w:
            s = status(w)
            self.assertIsNone(s["project"])
            self.assertEqual(s["next"], "Crea un progetto, oppure indicami la sua cartella.")

    def test_next_walks_through_the_steps(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            self.assertEqual(status(w)["next"], "Definisci il budget del progetto.")
            w.cli("budget", "set", "50", "--words", "cinquanta")
            self.assertEqual(status(w)["next"], "Apri una produzione.")
            w.cli("new-production", "Spot", "--date", "2026-12-17")
            self.assertEqual(status(w)["next"], f"Fase 1, idea: il brief di {PROD} non è approvato.")
            (w.project / BRIEF).write_text("Una lattina.\n", encoding="utf-8")
            w.cli("approve", "brief", BRIEF, "--words", "sì", "--production", PROD)
            s = status(w)
            self.assertEqual(s["productions"][0]["brief"], "approved")
            self.assertEqual(s["next"], "Fase 2, stile.")
            (w.project / BRIEF).write_text("Due lattine.\n", encoding="utf-8")
            self.assertEqual(status(w)["productions"][0]["brief"], "modified")

    def test_budget_numbers(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            w.cli("budget", "set", "50", "--words", "cinquanta")
            self.assertEqual(status(w)["budget"],
                             {"amount": "50", "currency": "USD", "spent": "0", "remaining": "50"})

    def test_library_counts_folders(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            (w.project / "libreria" / "personaggi" / "capotreno").mkdir()
            self.assertEqual(status(w)["library"]["personaggi"], 1)

    def test_damaged_register_is_a_warning_not_a_crash(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            w.cli("budget", "set", "50", "--words", "cinquanta")
            (w.project / "registro" / "spend.jsonl").write_text('{"amount": "2', encoding="utf-8")
            s = status(w)
            self.assertTrue(any("registro danneggiato" in x for x in s["warnings"]))
            self.assertIsNone(s["budget"]["remaining"])

    def test_text_output_ends_with_next(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            r = w.cli("status")
            self.assertEqual(r.returncode, 0)
            self.assertTrue(r.stdout.strip().endswith("Definisci il budget del progetto."))
            self.assertNotIn("Traceback", r.stderr)

    # --- altri casi ---

    def test_whole_shape_of_a_new_project(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova", "--owner", "Ada")
            s = status(w)
            self.assertEqual(list(s), ["project", "budget", "library", "productions", "warnings", "next"])
            self.assertEqual(s["project"], {"name": "Prova", "root": str(w.project), "owner": "Ada"})
            self.assertIsNone(s["budget"])
            self.assertEqual(list(s["library"].items()),
                             [("stile", 0), ("personaggi", 0), ("oggetti", 0), ("luoghi", 0)])
            self.assertEqual(s["productions"], [])
            self.assertEqual(s["warnings"], [])

    def test_status_writes_nothing(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            w.cli("budget", "set", "50", "--words", "cinquanta")
            w.cli("new-production", "Spot", "--date", "2026-12-17")
            before = tree(w.project), tree(w.home)
            status(w)
            self.assertEqual(w.cli("status").returncode, 0)
            self.assertEqual((tree(w.project), tree(w.home)), before)

    def test_project_flag_on_a_folder_without_project(self):
        with TempWorld() as w:
            empty = w.project / "vuota"
            empty.mkdir()
            r = w.cli("--project", str(empty), "status", "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout),
                             {"project": None, "next": "Crea un progetto, oppure indicami la sua cartella."})

    def test_project_flag_on_a_missing_folder_is_usage_error(self):
        with TempWorld() as w:
            r = w.cli("--project", str(w.project / "non c'è"), "status", "--json")
            self.assertEqual(r.returncode, 2)
            self.assertTrue(r.stderr.startswith("ERRORE:"))
            self.assertEqual(r.stdout, "")

    def test_project_flag_from_another_folder(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            r = run_cli("--project", str(w.project), "status", "--json", cwd=w.home, env=w.env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["project"]["root"], str(w.project))

    def test_damaged_project_file_is_exit_3(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            (w.project / "visconti.json").write_text('{"name": "Pro', encoding="utf-8")
            r = w.cli("status", "--json")
            self.assertEqual(r.returncode, 3)
            self.assertTrue(r.stderr.startswith("ERRORE:"))
            self.assertIn("visconti.json", r.stderr)
            self.assertNotIn("Traceback", r.stderr)

    def test_project_file_without_name_is_exit_3(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            (w.project / "visconti.json").write_text('{"owner": "Ada", "budget": null}', encoding="utf-8")
            r = w.cli("status")
            self.assertEqual(r.returncode, 3)
            self.assertIn("visconti.json", r.stderr)
            self.assertIn("«name»", r.stderr)

    def test_damaged_production_file_is_exit_3_and_names_the_file(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            w.cli("new-production", "Spot", "--date", "2026-12-17")
            (w.project / "produzioni" / PROD / "production.json").write_text('{"id": "20', encoding="utf-8")
            r = w.cli("status", "--json")
            self.assertEqual(r.returncode, 3)
            self.assertIn(PROD, r.stderr)
            self.assertIn("production.json", r.stderr)
            self.assertEqual(len(r.stderr.strip().splitlines()), 1)

    def test_production_file_without_id_is_exit_3_and_names_the_file(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            w.cli("new-production", "Spot", "--date", "2026-12-17")
            (w.project / "produzioni" / PROD / "production.json").write_text('{"name": "Spot"}', encoding="utf-8")
            r = w.cli("status", "--json")
            self.assertEqual(r.returncode, 3)
            self.assertIn("production.json", r.stderr)
            self.assertNotIn("Traceback", r.stderr)

    def test_damaged_approvals_register_makes_every_brief_missing(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            w.cli("budget", "set", "50", "--words", "cinquanta")
            w.cli("new-production", "Spot", "--date", "2026-12-17")
            (w.project / BRIEF).write_text("Una lattina.\n", encoding="utf-8")
            w.cli("approve", "brief", BRIEF, "--words", "sì", "--production", PROD)
            register = w.project / "registro" / "approvals.jsonl"
            with open(register, "a", encoding="utf-8", newline="\n") as stream:
                stream.write('{"seq": 3, "kind": "appro')   # la scrittura si è fermata a metà riga
            r = w.cli("status", "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            s = json.loads(r.stdout)
            damaged = [x for x in s["warnings"] if x.startswith("registro danneggiato: ")]
            self.assertEqual(len(damaged), 1)
            self.assertIn("approvals.jsonl", damaged[0])
            self.assertIn("riga 3", damaged[0])
            self.assertEqual(s["productions"][0]["brief"], "missing")
            self.assertEqual(s["next"], f"Fase 1, idea: il brief di {PROD} non è approvato.")
            self.assertEqual(s["budget"],
                             {"amount": "50", "currency": "USD", "spent": "0", "remaining": "50"})

    def test_damaged_approvals_register_warns_even_without_productions(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            (w.project / "registro" / "approvals.jsonl").write_text('{"seq": 1, "ki', encoding="utf-8")
            s = status(w)
            self.assertEqual(len(s["warnings"]), 1)
            self.assertIn("registro danneggiato: ", s["warnings"][0])
            self.assertEqual(s["next"], "Definisci il budget del progetto.")

    def test_damaged_spend_register_keeps_amount_and_currency(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            w.cli("budget", "set", "50,5", "--currency", "EUR", "--words", "cinquanta e mezzo")
            (w.project / "registro" / "spend.jsonl").write_text('{"amount": "2', encoding="utf-8")
            s = status(w)
            self.assertEqual(s["budget"], {"amount": "50.5", "currency": "EUR", "spent": None, "remaining": None})
            self.assertEqual(len(s["warnings"]), 1)
            self.assertIn("spend.jsonl", s["warnings"][0])

    def test_invalid_spend_record_is_a_warning_too(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            w.cli("budget", "set", "50", "--words", "cinquanta")
            (w.project / "registro" / "spend.jsonl").write_text(
                '{"seq": 1, "amount": 2, "currency": "USD", "production": null}\n', encoding="utf-8")
            s = status(w)
            self.assertEqual(len(s["warnings"]), 1)
            self.assertTrue(s["warnings"][0].startswith("registro danneggiato: "))
            self.assertIsNone(s["budget"]["spent"])
            self.assertIsNone(s["budget"]["remaining"])

    def test_spent_and_remaining_follow_the_spend_register(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            w.cli("budget", "set", "50", "--words", "cinquanta")
            (w.project / "registro" / "spend.jsonl").write_text(
                '{"seq": 1, "amount": "2.50", "currency": "USD", "production": null}\n', encoding="utf-8")
            self.assertEqual(status(w)["budget"],
                             {"amount": "50", "currency": "USD", "spent": "2.5", "remaining": "47.5"})

    def test_damaged_jobs_register_is_a_warning_and_changes_nothing_else(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            w.cli("budget", "set", "50", "--words", "cinquanta")
            (w.project / "registro" / "jobs.jsonl").write_text('{"seq": 1, "jo', encoding="utf-8")
            s = status(w)
            self.assertEqual(len(s["warnings"]), 1)
            self.assertIn("jobs.jsonl", s["warnings"][0])
            self.assertEqual(s["budget"]["remaining"], "50")
            self.assertEqual(s["next"], "Apri una produzione.")

    def test_library_ignores_files_and_hidden_folders(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            places = w.project / "libreria" / "luoghi"
            (places / "stazione").mkdir()
            (places / "binario 3").mkdir()
            (places / ".scarti").mkdir()
            (places / "appunti.md").write_text("niente\n", encoding="utf-8")
            self.assertEqual(status(w)["library"], {"stile": 0, "personaggi": 0, "oggetti": 0, "luoghi": 2})

    def test_next_looks_at_the_most_recent_production_or_the_one_asked(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            w.cli("budget", "set", "50", "--words", "cinquanta")
            w.cli("new-production", "Spot", "--date", "2026-12-17")
            w.cli("new-production", "Corto", "--date", "2026-12-18")
            newer = "2026-12-18-corto"
            brief = f"produzioni/{newer}/01-idea/brief.md"
            (w.project / brief).write_text("Un treno.\n", encoding="utf-8")
            w.cli("approve", "brief", brief, "--words", "sì", "--production", newer)
            s = status(w)
            self.assertEqual(s["productions"], [
                {"id": PROD, "name": "Spot", "brief": "missing"},
                {"id": newer, "name": "Corto", "brief": "approved"},
            ])
            self.assertEqual(s["next"], "Fase 2, stile.")
            r = w.cli("status", "--production", PROD, "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            asked = json.loads(r.stdout)
            self.assertEqual(asked["next"], f"Fase 1, idea: il brief di {PROD} non è approvato.")
            self.assertEqual(asked["productions"], s["productions"])

    def test_next_looks_at_the_production_created_last_on_the_same_day(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            w.cli("budget", "set", "50", "--words", "cinquanta")
            first, second = "2026-12-18-zeta-primo", "2026-12-18-alfa-secondo"
            for name in ("Zeta primo", "Alfa secondo"):
                r = w.cli("new-production", name, "--date", "2026-12-18")
                self.assertEqual(r.returncode, 0, r.stderr)
            # due aperture possono cadere nello stesso secondo: le ore si fissano a mano
            for production_id, created in ((first, "2026-12-18T09:00:00+00:00"),
                                           (second, "2026-12-18T09:05:00+00:00")):
                path = w.project / "produzioni" / production_id / "production.json"
                data = json.loads(path.read_text(encoding="utf-8"))
                data["created"] = created
                path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            s = status(w)
            self.assertEqual([entry["id"] for entry in s["productions"]], [second, first])   # l'elenco resta per id
            self.assertEqual(s["next"], f"Fase 1, idea: il brief di {second} non è approvato.")

    def test_unknown_production_is_usage_error(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            w.cli("new-production", "Spot", "--date", "2026-12-17")
            r = w.cli("status", "--production", "2026-01-01-altro", "--json")
            self.assertEqual(r.returncode, 2)
            self.assertTrue(r.stderr.startswith("ERRORE:"))
            self.assertIn("2026-01-01-altro", r.stderr)
            self.assertEqual(r.stdout, "")

    def test_text_output_one_thing_per_line(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova", "--owner", "Ada")
            w.cli("budget", "set", "50", "--words", "cinquanta")
            w.cli("new-production", "Spot", "--date", "2026-12-17")
            (w.project / "registro" / "spend.jsonl").write_text('{"amount": "2', encoding="utf-8")
            r = w.cli("status")
            self.assertEqual(r.returncode, 0, r.stderr)
            lines = r.stdout.splitlines()
            self.assertIn("Progetto: Prova", lines)
            self.assertIn(f"Cartella: {w.project}", lines)
            self.assertIn("Budget: 50.00 USD", lines)
            self.assertIn(f"Produzione {PROD} («Spot»): brief non approvato", lines)
            self.assertEqual(len([line for line in lines if line.startswith("Avviso: registro danneggiato: ")]), 1)
            self.assertEqual(lines[-1], f"Prossimo passo: Fase 1, idea: il brief di {PROD} non è approvato.")
            self.assertEqual(r.stderr, "")

    def test_text_output_outside_a_project(self):
        with TempWorld() as w:
            r = w.cli("status")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.splitlines()[-1],
                             "Prossimo passo: Crea un progetto, oppure indicami la sua cartella.")

    def test_render_text_has_every_piece_of_the_status(self):
        text = status_module.render_text({
            "project": {"name": "Prova", "root": "C:/x", "owner": "Ada"},
            "budget": {"amount": "50", "currency": "USD", "spent": "2.5", "remaining": "47.5"},
            "library": {"stile": 1, "personaggi": 2, "oggetti": 0, "luoghi": 0},
            "productions": [{"id": PROD, "name": "Spot", "brief": "modified"}],
            "warnings": [],
            "next": "Fase 1, idea: il brief di 2026-12-17-spot non è approvato.",
        })
        self.assertEqual(text.splitlines(), [
            "Progetto: Prova",
            "Cartella: C:/x",
            "Di: Ada",
            "Budget: 50.00 USD",
            "Speso: 2.50 USD",
            "Restano: 47.50 USD",
            "Libreria, stile: 1",
            "Libreria, personaggi: 2",
            "Libreria, oggetti: 0",
            "Libreria, luoghi: 0",
            f"Produzione {PROD} («Spot»): brief modificato dopo l'approvazione",
            "Prossimo passo: Fase 1, idea: il brief di 2026-12-17-spot non è approvato.",
        ])

class Doctor(unittest.TestCase):
    def test_reports_four_checks(self):
        with TempWorld() as w:
            r = w.cli("doctor", "--json")
            self.assertEqual(r.returncode, 0)
            self.assertEqual([c["check"] for c in json.loads(r.stdout)],
                             ["python", "ffmpeg", "cartella utente", "file delle chiavi"])

    # --- altri casi ---

    def run_in(self, home, which=None):
        """`doctor.run()` con la cartella personale in `home` e `ffmpeg` dove dice `which`."""
        with mock.patch.dict(os.environ, {"VISCONTI_HOME": str(home)}), \
             mock.patch("shutil.which", return_value=which):
            return {check["check"]: check for check in doctor.run()}

    def test_each_check_has_check_ok_and_detail(self):
        with TempWorld() as w:
            for check in json.loads(w.cli("doctor", "--json").stdout):
                self.assertEqual(list(check), ["check", "ok", "detail"])
                self.assertIsInstance(check["ok"], bool)
                self.assertIsInstance(check["detail"], str)

    def test_python_is_ok_and_says_the_version(self):
        with TempWorld() as w:
            python = self.run_in(w.home)["python"]
            self.assertTrue(python["ok"])
            self.assertRegex(python["detail"], r"^3\.\d+\.\d+")

    def test_python_too_old_is_not_ok(self):
        with TempWorld() as w, mock.patch.object(sys, "version_info", (3, 9, 1, "final", 0)), \
             mock.patch("platform.python_version", return_value="3.9.1"):
            python = self.run_in(w.home)["python"]
            self.assertFalse(python["ok"])
            self.assertIn("3.9.1", python["detail"])
            self.assertIn("3.10", python["detail"])

    def test_ffmpeg_found_or_not(self):
        with TempWorld() as w:
            found = self.run_in(w.home, which="C:/attrezzi/ffmpeg.exe")["ffmpeg"]
            self.assertEqual(found, {"check": "ffmpeg", "ok": True, "detail": "C:/attrezzi/ffmpeg.exe"})
            missing = self.run_in(w.home)["ffmpeg"]
            self.assertFalse(missing["ok"])
            self.assertIn("PATH", missing["detail"])

    def test_user_folder_that_exists(self):
        with TempWorld() as w:
            folder = self.run_in(w.home)["cartella utente"]
            self.assertEqual(folder, {"check": "cartella utente", "ok": True, "detail": str(w.home)})

    def test_user_folder_that_can_be_created_is_ok_and_is_not_created(self):
        with TempWorld() as w:
            home = w.home / "non ancora" / "più giù"
            folder = self.run_in(home)["cartella utente"]
            self.assertTrue(folder["ok"])
            self.assertIn(str(w.home), folder["detail"])   # la cartella più vicina che c'è già
            self.assertFalse((w.home / "non ancora").exists())

    def test_user_folder_that_cannot_be_created_is_not_ok(self):
        with TempWorld() as w, mock.patch("os.access", return_value=False):
            folder = self.run_in(w.home / "non ancora")["cartella utente"]
            self.assertFalse(folder["ok"])
            self.assertIn(str(w.home), folder["detail"])

    def test_user_folder_under_a_file_is_not_ok(self):
        with TempWorld() as w:
            (w.home / "un file").write_text("x", encoding="utf-8")
            for home in (w.home / "un file", w.home / "un file" / "sotto"):
                with self.subTest(home=home):
                    folder = self.run_in(home)["cartella utente"]
                    self.assertFalse(folder["ok"])
                    self.assertIn("un file", folder["detail"])

    def test_missing_keys_file_says_how_to_create_it(self):
        with TempWorld() as w:
            keys_file = self.run_in(w.home)["file delle chiavi"]
            self.assertFalse(keys_file["ok"])
            self.assertIn("keys set NOME", keys_file["detail"])
            self.assertIn("terminale", keys_file["detail"])

    def test_keys_file_is_never_opened(self):
        with TempWorld() as w:
            path = w.home / "secrets" / "chiavi.env"
            path.parent.mkdir()
            path.write_text("MUSE_API_KEY=valore-segreto-di-prova\n", encoding="utf-8")
            with mock.patch("builtins.open", side_effect=AssertionError("il file delle chiavi non si apre")), \
                 mock.patch.object(Path, "open", side_effect=AssertionError("il file delle chiavi non si apre")), \
                 mock.patch.object(Path, "read_text", side_effect=AssertionError("non si legge")), \
                 mock.patch.object(Path, "read_bytes", side_effect=AssertionError("non si legge")):
                keys_file = self.run_in(w.home)["file delle chiavi"]
            self.assertEqual(keys_file, {"check": "file delle chiavi", "ok": True, "detail": str(path)})
            r = w.cli("doctor")
            self.assertNotIn("valore-segreto-di-prova", r.stdout + r.stderr)

    def test_doctor_writes_nothing(self):
        with TempWorld() as w:
            home = w.home / "non ancora"
            env = dict(w.env, VISCONTI_HOME=str(home))
            before = tree(w.project), tree(w.home)
            self.assertEqual(w.cli("doctor", env=env).returncode, 0)
            self.assertEqual(w.cli("doctor", "--json", env=env).returncode, 0)
            self.assertEqual((tree(w.project), tree(w.home)), before)

    def test_plain_output_one_line_per_check_and_exit_0_with_failed_checks(self):
        with TempWorld() as w:
            r = w.cli("doctor")   # il file delle chiavi non c'è: un controllo fallisce di sicuro
            self.assertEqual(r.returncode, 0)
            self.assertEqual(r.stderr, "")
            lines = r.stdout.splitlines()
            self.assertEqual([line.split(":")[0] for line in lines],
                             ["python", "ffmpeg", "cartella utente", "file delle chiavi"])
            self.assertTrue(lines[0].startswith("python: ok"))
            self.assertTrue(lines[3].startswith("file delle chiavi: non va"))
