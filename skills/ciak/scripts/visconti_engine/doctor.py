"""Il controllo dell'ambiente: un rapporto, non un cancello.

`doctor` guarda soltanto: non crea e non scrive niente, e il file delle chiavi non lo apre mai.
"""
import os
import platform
import shutil
import sys

from . import keys, paths

MIN_PYTHON = (3, 10)


def _check(name: str, ok: bool, detail: str) -> dict:
    return {"check": name, "ok": ok, "detail": detail}


def _python() -> dict:
    version = platform.python_version()
    ok = sys.version_info >= MIN_PYTHON
    needed = ".".join(map(str, MIN_PYTHON))
    return _check("python", ok, version if ok else f"{version}: serve la {needed} o superiore")


def _ffmpeg() -> dict:
    found = shutil.which("ffmpeg")
    return _check("ffmpeg", found is not None, found or "non è nel PATH")


def _user_folder() -> dict:
    """La cartella personale va bene se c'è, o se la cartella più vicina che c'è già permette di crearla."""
    name = "cartella utente"
    home = paths.user_home()
    if home.is_dir():
        return _check(name, True, str(home))
    if home.exists():
        return _check(name, False, f"non è una cartella: {home}")
    nearest = next((folder for folder in home.parents if folder.exists()), None)
    if nearest is None:
        return _check(name, False, f"non si può creare: {home} (sopra non c'è nessuna cartella)")
    if nearest.is_dir() and os.access(nearest, os.W_OK):   # si chiede al sistema, senza provare a scrivere
        return _check(name, True, f"non c'è ancora: {home} (si può creare dentro {nearest})")
    return _check(name, False, f"non si può creare: {home} ({nearest} non è una cartella in cui si può scrivere)")


def _keys_file() -> dict:
    """Si guarda solo se il file c'è: quello che contiene non si legge."""
    name = "file delle chiavi"
    path = keys.keys_file()
    if path.is_file():
        return _check(name, True, str(path))
    return _check(
        name,
        False,
        f"manca {path}: si crea lanciando «visconti keys set NOME» nel tuo terminale (PowerShell o Windows Terminal)",
    )


def run() -> list[dict]:
    """I quattro controlli, sempre in quest'ordine."""
    return [_python(), _ffmpeg(), _user_folder(), _keys_file()]
