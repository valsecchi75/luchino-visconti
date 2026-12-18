"""Il progetto e le sue produzioni: cartelle, `visconti.json`, `production.json`."""
import json
import os
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

from .errors import DataError, UsageError
from .paths import PROJECT_FILE, slugify

DEFAULT_OWNER = "Luchino Visconti"

SCHEMA = 1
LIBRARY_KINDS = ("stile", "personaggi", "oggetti", "luoghi")
PRODUCTION_DIRS = ("01-idea", "02-storia", "03-storyboard", "04-pacchetti", "05-riprese", "clip-approvate")
PRODUCTION_FILE = "production.json"
GITIGNORE_LINES = ("secrets/", "*.env", "**/prove/", "produzioni/*/05-riprese/")


def _utc(now):
    """L'istante dato, o adesso, portato in UTC."""
    return (now or datetime.now(timezone.utc)).astimezone(timezone.utc)


def _iso(moment):
    """ISO-8601 al secondo: `2026-12-17T09:30:00+00:00`."""
    return moment.isoformat(timespec="seconds")


def _write_json(path: Path, data: dict) -> None:
    """Scrive tutto o niente: file temporaneo nella stessa cartella, poi `os.replace`."""
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise DataError(f"{path}: non è JSON valido (riga {error.lineno})") from None
    except UnicodeDecodeError:
        raise DataError(f"{path}: non è un testo UTF-8") from None
    if not isinstance(data, dict):
        raise DataError(f"{path}: il contenuto non è un oggetto JSON")
    return data


def _write_gitignore(path: Path) -> None:
    """Un `.gitignore` che c'è già resta: gli si aggiungono solo le righe che mancano."""
    try:
        present = path.read_text(encoding="utf-8") if path.is_file() else ""
    except UnicodeDecodeError:
        raise DataError(f"{path}: non è un testo UTF-8") from None
    missing = [line for line in GITIGNORE_LINES if line not in present.splitlines()]
    if missing:
        glue = "" if not present or present.endswith("\n") else "\n"
        with open(path, "a", encoding="utf-8", newline="\n") as stream:
            stream.write(glue + "\n".join(missing) + "\n")


def new_project(path: Path, name: str, owner: str | None = None, now: datetime | None = None) -> dict:
    """Crea il progetto in `path` (che può esistere già, purché non sia già un progetto)."""
    path = Path(path)
    if not name.strip():
        raise UsageError("il nome del progetto è vuoto")
    if (path / PROJECT_FILE).exists():
        raise UsageError(f"qui c'è già un progetto: {path / PROJECT_FILE}")
    if path.exists() and not path.is_dir():
        raise UsageError(f"non è una cartella: {path}")
    data = {
        "schema": SCHEMA,
        "name": name,
        "owner": owner or DEFAULT_OWNER,
        "created": _iso(_utc(now)),
        "defaults": {"image_model": None, "video_model": None},
        "budget": None,
    }
    for kind in LIBRARY_KINDS:
        (path / "libreria" / kind).mkdir(parents=True, exist_ok=True)
    (path / "produzioni").mkdir(exist_ok=True)
    (path / "registro").mkdir(exist_ok=True)
    _write_gitignore(path / ".gitignore")
    save_project(path, data)   # per ultimo: `visconti.json` c'è solo se c'è tutto il resto
    return data


def load_project(root: Path) -> dict:
    path = Path(root) / PROJECT_FILE
    if not path.is_file():
        raise UsageError("nessun progetto qui: manca visconti.json")
    return _read_json(path)


def save_project(root: Path, data: dict) -> None:
    _write_json(Path(root) / PROJECT_FILE, data)


def production_dir(root: Path, production_id: str) -> Path:
    return Path(root) / "produzioni" / production_id


def new_production(root: Path, name: str, day: date | None = None, now: datetime | None = None) -> dict:
    """Apre una produzione: `produzioni/<AAAA-MM-GG>-<slug>/` con le sue sei cartelle."""
    moment = _utc(now)
    if day is None:   # il giorno è quello di chi lavora, non quello di Greenwich
        day = moment.astimezone().date()
    production_id = f"{day.isoformat()}-{slugify(name)}"
    folder = production_dir(root, production_id)
    if folder.exists():
        raise UsageError(f"la produzione {production_id} esiste già: {folder}")
    data = {
        "schema": SCHEMA,
        "id": production_id,
        "name": name,
        "created": _iso(moment),
        "form": None,
        "duration_s": None,
        "aspect": None,
        "video_model": None,
        "uses": [],
    }
    for part in PRODUCTION_DIRS:
        (folder / part).mkdir(parents=True)
    _write_json(folder / PRODUCTION_FILE, data)
    return data


def list_productions(root: Path) -> list[dict]:
    """Le produzioni del progetto, ordinate per id. Una cartella senza `production.json` non lo è."""
    folder = Path(root) / "produzioni"
    if not folder.is_dir():
        return []
    files = (entry / PRODUCTION_FILE for entry in folder.iterdir())
    productions = [_read_json(path) for path in files if path.is_file()]
    return sorted(productions, key=lambda production: str(production.get("id", "")))
