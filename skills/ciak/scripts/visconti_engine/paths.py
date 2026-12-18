"""Dove stanno le cose: la cartella personale, la radice del progetto, i nomi di cartella."""
import os
import re
import unicodedata
from pathlib import Path

from .errors import UsageError

PROJECT_FILE = "visconti.json"


def user_home() -> Path:
    """La cartella personale dell'utente. Calcola il percorso, non crea niente."""
    override = os.environ.get("VISCONTI_HOME")
    if override:
        return Path(override)
    return Path.home() / ".luchino-visconti"


def find_project_root(start: Path) -> Path:
    """Risale da `start` fino alla cartella che contiene `visconti.json`."""
    start = Path(start).resolve()
    for folder in (start, *start.parents):
        if (folder / PROJECT_FILE).is_file():
            return folder
    raise UsageError("nessun progetto qui: manca visconti.json")


def slugify(text: str) -> str:
    """Un nome scritto da una persona diventa un nome di cartella: minuscole, cifre, trattini."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")
    if not slug:
        raise UsageError(f"il nome «{text}» non ha lettere né cifre: non può diventare una cartella")
    return slug
