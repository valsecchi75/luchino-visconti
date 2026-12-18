"""Le approvazioni: le parole dell'utente e l'impronta di ciò che ha approvato.

Un'approvazione vale finché i file sono quelli di allora: «modificato» non è «approvato».
"""
from datetime import datetime
from pathlib import Path

from . import project, registers
from .errors import DataError, UsageError
from .hashing import target_sha256
from .paths import PROJECT_FILE

REGISTER = "approvals"
KIND = "approval"   # nello stesso registro ci sono anche i record del budget


def _relative(root: Path, given: str) -> str:
    """Il percorso dato, relativo alla radice e in forma posix. Deve esistere, dentro il progetto."""
    target = (root / given).resolve()   # un percorso relativo parte dalla radice, non da dove si è
    try:
        relative = target.relative_to(root)
    except ValueError:
        raise UsageError(f"il percorso è fuori dal progetto: {given}") from None
    if not relative.parts:   # dentro c'è il registro, che cambia a ogni approvazione
        raise UsageError(f"non si approva l'intera cartella del progetto: {given}")
    if not target.exists():
        raise UsageError(f"il percorso non esiste: {given}")
    return relative.as_posix()


def _production_exists(root: Path, production: str) -> bool:
    """Vero se `produzioni/` ha una cartella con quel nome esatto (un percorso non è un nome)."""
    folder = root / "produzioni"
    return folder.is_dir() and any(entry.name == production and entry.is_dir() for entry in folder.iterdir())


def _owner(root: Path) -> str:
    owner = project.load_project(root).get("owner")
    if not isinstance(owner, str) or not owner.strip():
        raise DataError(f"{root / PROJECT_FILE}: manca «owner»")
    return owner


def approve(
    root: Path,
    what: str,
    paths: list[str],
    words: str,
    by: str | None = None,
    production: str | None = None,
    now: datetime | None = None,
) -> dict:
    """Scrive nel registro che `what` è approvato, con le parole dell'utente e le impronte di oggi.

    I percorsi si leggono dalla radice del progetto; nel registro restano relativi, in forma posix.
    """
    root = Path(root).resolve()
    what = what.strip()
    if not what:
        raise UsageError("manca che cosa si approva")
    if not words.strip():
        raise UsageError("--words: mancano le parole dell'utente")
    if production is not None and not _production_exists(root, production):
        raise UsageError(f"la produzione «{production}» non esiste")
    relatives = list(dict.fromkeys(_relative(root, given) for given in paths))   # i doppioni una volta sola
    if not relatives:
        raise UsageError("manca il percorso di ciò che si approva")
    record = {
        "kind": KIND,
        "what": what,
        "production": production,
        "paths": [{"path": relative, "sha256": target_sha256(root / relative)} for relative in relatives],
        "words": words,
        "by": _owner(root) if by is None else by,
    }
    return registers.append(root, REGISTER, record, now=now)


def _recorded(record: dict) -> list[tuple[str, str]]:
    """Le coppie percorso e impronta di un'approvazione. Senza, non si può dire «approvato»."""
    entries = record.get("paths")
    valid = isinstance(entries, list) and entries and all(
        isinstance(entry, dict) and isinstance(entry.get("path"), str) and isinstance(entry.get("sha256"), str)
        for entry in entries
    )
    if not valid:
        raise DataError(f"registro {REGISTER}: seq {record.get('seq')}: l'approvazione non ha percorsi e impronte validi")
    return [(entry["path"], entry["sha256"]) for entry in entries]


def approval_state(root: Path, what: str, production: str | None = None) -> str:
    """`missing`, `approved` o `modified`: guarda l'ultima approvazione di `what` in quella produzione."""
    root = Path(root)
    last = None
    for record in registers.read(root, REGISTER):
        if (record.get("kind"), record.get("what"), record.get("production")) == (KIND, what, production):
            last = record
    if last is None:
        return "missing"
    for path, sha256 in _recorded(last):
        target = root / path
        if not target.exists() or target_sha256(target) != sha256:
            return "modified"
    return "approved"
