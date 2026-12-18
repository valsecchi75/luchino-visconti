# tests/test_paths.py
import unittest
import tests.helpers  # noqa: F401  (mette il motore in sys.path)
from visconti_engine.paths import slugify
from visconti_engine.errors import UsageError

class Slugify(unittest.TestCase):
    def test_accents_spaces_case(self):
        self.assertEqual(slugify("Spot Lattina È Così"), "spot-lattina-e-cosi")
    def test_collapses_and_strips(self):
        self.assertEqual(slugify("  il   capotreno!! "), "il-capotreno")
    def test_empty_is_usage_error(self):
        with self.assertRaises(UsageError):
            slugify("!!!")


# --- altri casi: le altre due funzioni di paths ---
import os
from pathlib import Path
from unittest import mock

from tests.helpers import TempWorld
from visconti_engine.paths import find_project_root, user_home


class ProjectRoot(unittest.TestCase):
    def test_climbs_up_to_visconti_json(self):
        with TempWorld() as w:
            (w.project / "visconti.json").write_text("{}\n", encoding="utf-8")
            deep = w.project / "produzioni" / "2026-12-17-spot" / "01-idea"
            deep.mkdir(parents=True)
            self.assertEqual(find_project_root(deep), w.project)

    def test_no_project_is_usage_error(self):
        with TempWorld() as w:
            with self.assertRaises(UsageError) as caught:
                find_project_root(w.project)
            self.assertEqual(str(caught.exception), "nessun progetto qui: manca visconti.json")


class UserHome(unittest.TestCase):
    def test_environment_variable_wins(self):
        with mock.patch.dict(os.environ, {"VISCONTI_HOME": "una cartella è"}):
            self.assertEqual(user_home(), Path("una cartella è"))

    def test_default_is_in_the_home_folder(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("VISCONTI_HOME", None)
            self.assertEqual(user_home(), Path.home() / ".luchino-visconti")
