"""Le impronte: SHA-256 di un file o di una cartella, per sapere se è cambiato dopo un'approvazione."""
import hashlib
from pathlib import Path

TEXT_SUFFIXES = {".md", ".json", ".txt"}
_CHUNK = 1024 * 1024


def file_sha256(path: Path) -> str:
    """L'impronta di un file.

    Un testo si legge con il fine riga Unix (`\\r\\n` e `\\r` diventano `\\n`): salvarlo da Windows
    non lo cambia. Ogni altro file conta byte per byte.
    """
    path = Path(path)
    digest = hashlib.sha256()
    if path.suffix.lower() in TEXT_SUFFIXES:
        digest.update(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n"))
    else:
        with open(path, "rb") as stream:   # a pezzi: può essere un video
            for chunk in iter(lambda: stream.read(_CHUNK), b""):
                digest.update(chunk)
    return digest.hexdigest()


def target_sha256(path: Path) -> str:
    """L'impronta di ciò che si approva: un file, o una cartella con tutto quello che contiene.

    Per una cartella è l'impronta dell'elenco dei suoi file, una riga `percorso<TAB>impronta` per
    file, con il percorso relativo in forma posix e in ordine. Le cartelle da sole non contano.
    """
    path = Path(path)
    if not path.is_dir():
        return file_sha256(path)
    files = {entry.relative_to(path).as_posix(): entry for entry in path.rglob("*") if entry.is_file()}
    listing = "".join(f"{relative}\t{file_sha256(files[relative])}\n" for relative in sorted(files))
    return hashlib.sha256(listing.encode("utf-8")).hexdigest()
