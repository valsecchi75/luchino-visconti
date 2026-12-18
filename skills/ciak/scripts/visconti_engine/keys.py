"""Le chiavi: si controllano per nome. Il valore non si stampa mai, nemmeno in un errore."""
import os
import re
import tempfile
from pathlib import Path

from .errors import DataError, UsageError
from .paths import user_home

_NAME = re.compile(r"[A-Z][A-Z0-9_]*")
_LINE = re.compile(r"[^\n]*\n|[^\n]+")   # una riga con la sua fine riga, così si riscrive identica
_BOM = "\ufeff"


def keys_file() -> Path:
    """Il file delle chiavi nella cartella personale. Calcola il percorso, non crea niente."""
    return user_home() / "secrets" / "chiavi.env"


def check_name(name: str) -> str:
    """Il nome di una chiave: maiuscole, cifre e trattino basso, e comincia con una lettera.

    L'errore non ripete il nome sbagliato: al suo posto può essere stata scritta una chiave.
    """
    if not _NAME.fullmatch(name):
        raise UsageError(
            "nome di chiave non valido: un nome è fatto di lettere maiuscole, cifre e _, e comincia "
            "con una lettera (per esempio MUSE_API_KEY). Non ripeto quello che hai scritto: potrebbe essere una chiave"
        )
    return name


def _parse_line(line: str):
    """`(nome, valore)` se la riga porta una chiave, altrimenti `None`."""
    if line.startswith("#"):
        return None
    name, equals, value = line.partition("=")
    name = name.strip()
    if not equals or not _NAME.fullmatch(name):
        return None
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        value = value[1:-1]
    return name, value


def parse_env(text: str) -> dict[str, str]:
    """Legge `NOME='valore'`, `NOME="valore"` e `NOME=valore`, anche da un file del Blocco note.

    Le righe che non portano una chiave si saltano in silenzio; di un nome ripetuto vale l'ultimo.
    """
    found = {}
    for line in text.removeprefix(_BOM).split("\n"):
        pair = _parse_line(line)
        if pair is not None:
            found[pair[0]] = pair[1]
    return found


def set_key_text(text: str, name: str, value: str) -> str:
    """Il testo del file con `name` che vale `value`; ogni altra riga resta com'è.

    La prima riga di `name` viene sostituita e le successive tolte: un valore vecchio non torna.
    """
    check_name(name)
    if not value:
        raise UsageError(f"il valore di {name} è vuoto: non scrivo niente")
    if "\n" in value or "\r" in value:
        raise UsageError(f"il valore di {name} va a capo: una chiave sta su una riga sola, non scrivo niente")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:   # senza `from None` l'errore di Python porterebbe con sé un pezzo del valore
        raise UsageError(
            f"il valore di {name} ha un carattere che non si può scrivere in un file: non scrivo niente"
        ) from None
    entry = f"{name}='{value}'"
    bom = _BOM if text.startswith(_BOM) else ""
    lines, written = [], False
    for line in _LINE.findall(text[len(bom):]):
        pair = _parse_line(line)
        if pair is None or pair[0] != name:
            lines.append(line)
        elif not written:
            lines.append(entry + line[len(line.rstrip("\r\n")):])
            written = True
    body = "".join(lines)
    if not written:
        newline = "\r\n" if "\r\n" in body else "\n"
        if body and not body.endswith("\n"):
            body += newline
        body += entry + newline
    return bom + body


def _read_text() -> str:
    """Il testo del file delle chiavi così com'è sul disco; vuoto se il file non c'è."""
    path = keys_file()
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return ""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise DataError(f"{path}: non è un testo UTF-8") from None


def _write_text(path: Path, text: str) -> None:
    """Scrive tutto o niente: file temporaneo nella stessa cartella, poi `os.replace`."""
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        if os.name != "nt":   # su Windows questi permessi non esistono
            os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def key_status(names: list[str] | None = None) -> list[dict]:
    """Lo stato di ogni chiave, per nome: prima quelle chieste, poi le altre del file.

    L'ambiente vince sul file, anche quando la variabile c'è ma è vuota.
    """
    asked = [check_name(name) for name in names or []]
    in_file = parse_env(_read_text())
    status = []
    for name in dict.fromkeys([*asked, *in_file]):
        if name in os.environ:
            value, source = os.environ[name], "ambiente"
        elif name in in_file:
            value, source = in_file[name], "file"
        else:
            value, source = None, None
        state = "mancante" if value is None else "presente" if value else "vuota"
        status.append({"name": name, "state": state, "source": source})
    return status


def get_key(name: str) -> str | None:
    """Il valore di una chiave per chi deve usarla: prima l'ambiente, poi il file. Vuota vale `None`."""
    check_name(name)
    if name in os.environ:
        return os.environ[name] or None
    return parse_env(_read_text()).get(name) or None


def store_key(name: str, value: str) -> Path:
    """Scrive la chiave nel file dell'utente, creando la cartella se manca."""
    path = keys_file()
    text = set_key_text(_read_text(), name, value)
    path.parent.mkdir(parents=True, exist_ok=True)
    _write_text(path, text)
    return path
