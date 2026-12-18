"""Attrezzi comuni dei test: dove sta il motore e come lanciarlo."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent.parent / "skills" / "ciak" / "scripts"
VISCONTI = ENGINE_DIR / "visconti.py"

if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))


def run_cli(*args, cwd=None, env=None):
    """Lancia il motore come farebbe una persona dal terminale."""
    return subprocess.run(
        [sys.executable, str(VISCONTI), *map(str, args)],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        stdin=subprocess.DEVNULL,
    )


class TempWorld:
    """Una cartella personale e una cartella di progetto usa e getta.

    I due nomi hanno spazi e una lettera accentata apposta: è il caso reale.
    """

    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory()
        # resolve(): su Windows la cartella temporanea può arrivare in forma corta (8.3)
        root = Path(self._tmp.name).resolve()
        self.home = root / "casa utente"
        self.project = root / "progetto di prova è"
        self.home.mkdir()
        self.project.mkdir()
        self.env = dict(os.environ, VISCONTI_HOME=str(self.home))
        return self

    def __exit__(self, exc_type, exc, tb):
        self._tmp.cleanup()
        return False

    def cli(self, *args, env=None):
        return run_cli(*args, cwd=self.project, env=self.env if env is None else env)
