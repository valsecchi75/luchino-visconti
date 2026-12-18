# tests/test_project.py
import json, unittest
from tests.helpers import TempWorld

class Project(unittest.TestCase):
    def test_new_project_creates_structure(self):
        with TempWorld() as w:
            r = w.cli("new-project", str(w.project), "--name", "Prova")
            self.assertEqual(r.returncode, 0, r.stderr)
            data = json.loads((w.project / "visconti.json").read_text(encoding="utf-8"))
            self.assertEqual((data["schema"], data["name"], data["budget"]), (1, "Prova", None))
            for kind in ("stile", "personaggi", "oggetti", "luoghi"):
                self.assertTrue((w.project / "libreria" / kind).is_dir())
            self.assertTrue((w.project / "produzioni").is_dir())
            self.assertIn("secrets/", (w.project / ".gitignore").read_text(encoding="utf-8"))

    def test_project_path_with_spaces_and_accents(self):
        with TempWorld() as w:   # la cartella si chiama «progetto di prova è»
            w.cli("new-project", str(w.project), "--name", "Prova")
            r = w.cli("new-production", "Spot lattina", "--date", "2026-12-17")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((w.project / "produzioni" / "2026-12-17-spot-lattina" / "01-idea").is_dir())

    def test_new_project_twice_is_refused(self):
        with TempWorld() as w:
            first = w.cli("new-project", str(w.project), "--name", "Prova")
            self.assertEqual(first.returncode, 0, first.stderr)
            r = w.cli("new-project", str(w.project), "--name", "Prova")
            self.assertEqual(r.returncode, 2)
            self.assertIn("ERRORE:", r.stderr)

    def test_duplicate_production_is_refused(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            first = w.cli("new-production", "Spot", "--date", "2026-12-17")
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(w.cli("new-production", "Spot", "--date", "2026-12-17").returncode, 2)

    def test_command_outside_a_project(self):
        with TempWorld() as w:
            r = w.cli("new-production", "Spot")
            self.assertEqual(r.returncode, 2)
            self.assertIn("visconti.json", r.stderr)


# --- altri casi: le funzioni di project e i bordi dei due comandi ---
from datetime import date, datetime, timezone

from tests.helpers import run_cli
from visconti_engine import project
from visconti_engine.errors import DataError, UsageError

NOW = datetime(2026, 12, 17, 9, 30, tzinfo=timezone.utc)


class ProjectFunctions(unittest.TestCase):
    def test_new_project_returns_what_it_wrote(self):
        with TempWorld() as w:
            data = project.new_project(w.project, "Così è", owner="lei", now=NOW)
            self.assertEqual(data, {
                "schema": 1, "name": "Così è", "owner": "lei",
                "created": "2026-12-17T09:30:00+00:00",
                "defaults": {"image_model": None, "video_model": None},
                "budget": None,
            })
            self.assertEqual(project.load_project(w.project), data)
            self.assertTrue((w.project / "registro").is_dir())
            self.assertEqual(list((w.project / "registro").iterdir()), [])

    def test_owner_defaults_to_luchino_visconti_not_the_system_user(self):
        with TempWorld() as w:
            data = project.new_project(w.project, "Così è", now=NOW)
            self.assertEqual(data["owner"], "Luchino Visconti")

    def test_json_is_utf8_indented_with_final_newline(self):
        with TempWorld() as w:
            project.new_project(w.project, "Così è", owner="lei", now=NOW)
            raw = (w.project / "visconti.json").read_bytes()
            self.assertIn('\n  "name": "Così è",\n'.encode("utf-8"), raw)
            self.assertTrue(raw.endswith(b"}\n"))
            self.assertNotIn(b"\r", raw)
            self.assertEqual([p.name for p in w.project.glob("*.tmp")], [])

    def test_fresh_gitignore_has_exactly_four_lines(self):
        with TempWorld() as w:
            project.new_project(w.project, "Prova", now=NOW)
            self.assertEqual(
                (w.project / ".gitignore").read_text(encoding="utf-8").splitlines(),
                ["secrets/", "*.env", "**/prove/", "produzioni/*/05-riprese/"])

    def test_existing_gitignore_is_kept_and_completed(self):
        with TempWorld() as w:
            (w.project / ".gitignore").write_text("node_modules/\n*.env", encoding="utf-8")
            project.new_project(w.project, "Prova", now=NOW)
            self.assertEqual(
                (w.project / ".gitignore").read_text(encoding="utf-8").splitlines(),
                ["node_modules/", "*.env", "secrets/", "**/prove/", "produzioni/*/05-riprese/"])

    def test_save_then_load(self):
        with TempWorld() as w:
            data = project.new_project(w.project, "Prova", now=NOW)
            data["defaults"]["video_model"] = "un-modello"
            project.save_project(w.project, data)
            self.assertEqual(project.load_project(w.project)["defaults"]["video_model"], "un-modello")

    def test_damaged_project_file_is_data_error(self):
        with TempWorld() as w:
            (w.project / "visconti.json").write_text('{"schema": 1,', encoding="utf-8")
            with self.assertRaises(DataError) as caught:
                project.load_project(w.project)
            self.assertIn("visconti.json", str(caught.exception))

    def test_load_without_project_is_usage_error(self):
        with TempWorld() as w:
            with self.assertRaises(UsageError):
                project.load_project(w.project)

    def test_new_production_returns_what_it_wrote(self):
        with TempWorld() as w:
            project.new_project(w.project, "Prova", now=NOW)
            data = project.new_production(w.project, "Spot Lattina È", day=date(2026, 12, 17), now=NOW)
            self.assertEqual(data, {
                "schema": 1, "id": "2026-12-17-spot-lattina-e", "name": "Spot Lattina È",
                "created": "2026-12-17T09:30:00+00:00",
                "form": None, "duration_s": None, "aspect": None, "video_model": None, "uses": [],
            })
            folder = w.project / "produzioni" / "2026-12-17-spot-lattina-e"
            self.assertEqual(json.loads((folder / "production.json").read_text(encoding="utf-8")), data)
            self.assertEqual(
                sorted(p.name for p in folder.iterdir() if p.is_dir()),
                ["01-idea", "02-storia", "03-storyboard", "04-pacchetti", "05-riprese", "clip-approvate"])

    def test_productions_are_listed_by_id(self):
        with TempWorld() as w:
            project.new_project(w.project, "Prova", now=NOW)
            self.assertEqual(project.list_productions(w.project), [])
            project.new_production(w.project, "Zeta", day=date(2026, 12, 18), now=NOW)
            project.new_production(w.project, "Zeta", day=date(2026, 12, 17), now=NOW)
            project.new_production(w.project, "Alfa", day=date(2026, 12, 18), now=NOW)
            (w.project / "produzioni" / "appunti").mkdir()   # una cartella qualunque non è una produzione
            self.assertEqual(
                [p["id"] for p in project.list_productions(w.project)],
                ["2026-12-17-zeta", "2026-12-18-alfa", "2026-12-18-zeta"])


class CommandEdges(unittest.TestCase):
    def test_new_project_creates_a_missing_folder_and_says_where(self):
        with TempWorld() as w:
            target = w.project / "clienti" / "caffè nuovo"
            r = w.cli("new-project", str(target), "--name", "Caffè", "--owner", "lei")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(str(target), r.stdout)
            self.assertEqual(len(r.stdout.splitlines()), 1)
            self.assertEqual(project.load_project(target)["owner"], "lei")

    def test_new_project_on_a_file_is_usage_error(self):
        with TempWorld() as w:
            target = w.project / "appunti.txt"
            target.write_text("x", encoding="utf-8")
            r = w.cli("new-project", str(target), "--name", "Prova")
            self.assertEqual(r.returncode, 2)
            self.assertNotIn("Traceback", r.stderr)
            self.assertIn("ERRORE:", r.stderr)

    def test_new_project_under_a_file_is_one_error_line(self):
        with TempWorld() as w:   # un genitore di PATH è un file: errore del disco, non un cancello
            (w.project / "appunti.txt").write_text("x", encoding="utf-8")
            r = w.cli("new-project", str(w.project / "appunti.txt" / "sotto"), "--name", "Prova")
            self.assertEqual(r.returncode, 2)
            self.assertNotIn("Traceback", r.stderr)
            self.assertTrue(r.stderr.startswith("ERRORE:"), r.stderr)
            self.assertIn("appunti.txt", r.stderr)
            self.assertEqual(len(r.stderr.splitlines()), 1)

    def test_gitignore_not_utf8_is_data_error(self):
        with TempWorld() as w:
            (w.project / ".gitignore").write_bytes(b"caff\xe8/\n")   # Latin-1, non UTF-8
            r = w.cli("new-project", str(w.project), "--name", "Prova")
            self.assertEqual(r.returncode, 3)
            self.assertNotIn("Traceback", r.stderr)
            self.assertTrue(r.stderr.startswith("ERRORE:"), r.stderr)
            self.assertIn(str(w.project / ".gitignore"), r.stderr)
            self.assertEqual(len(r.stderr.splitlines()), 1)
            self.assertEqual((w.project / ".gitignore").read_bytes(), b"caff\xe8/\n")
            self.assertFalse((w.project / "visconti.json").exists())

    def test_new_production_says_where(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            r = w.cli("new-production", "Spot", "--date", "2026-12-17")
            self.assertIn(str(w.project / "produzioni" / "2026-12-17-spot"), r.stdout)
            self.assertEqual(len(r.stdout.splitlines()), 1)

    def test_invalid_date_is_usage_error(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            r = w.cli("new-production", "Spot", "--date", "17/12/2026")
            self.assertEqual(r.returncode, 2)
            self.assertNotIn("Traceback", r.stderr)
            self.assertIn("ERRORE:", r.stderr)
            self.assertIn("AAAA-MM-GG", r.stderr)

    def test_project_option_works_from_another_folder(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            r = run_cli("--project", str(w.project), "new-production", "Spot", "--date", "2026-12-17",
                        cwd=w.home, env=w.env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((w.project / "produzioni" / "2026-12-17-spot" / "production.json").is_file())

    def test_project_option_on_a_missing_folder_is_usage_error(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            missing = w.project / "non esiste è"
            r = run_cli("--project", str(missing), "new-production", "Spot", "--date", "2026-12-17",
                        cwd=w.home, env=w.env)
            self.assertEqual(r.returncode, 2)
            self.assertNotIn("Traceback", r.stderr)
            self.assertIn("ERRORE:", r.stderr)
            self.assertIn(str(missing), r.stderr)
            self.assertEqual(list((w.project / "produzioni").iterdir()), [])   # niente nel progetto di sopra

    def test_project_option_on_a_file_is_usage_error(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            r = run_cli("--project", str(w.project / "visconti.json"), "new-production", "Spot",
                        "--date", "2026-12-17", cwd=w.home, env=w.env)
            self.assertEqual(r.returncode, 2)
            self.assertIn("ERRORE:", r.stderr)
            self.assertEqual(list((w.project / "produzioni").iterdir()), [])

    def test_command_from_a_subfolder_of_the_project(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            r = run_cli("new-production", "Spot", "--date", "2026-12-17",
                        cwd=w.project / "libreria" / "stile", env=w.env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((w.project / "produzioni" / "2026-12-17-spot").is_dir())
