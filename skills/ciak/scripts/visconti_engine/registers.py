"""I registri del progetto: `registro/<nome>.jsonl`, una riga JSON per record, in sola aggiunta."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from .errors import DataError, UsageError

REGISTERS = ("approvals", "spend", "jobs")
REGISTER_DIR = "registro"


def _register_file(root: Path, register: str) -> Path:
    """Il file del registro. Il nome si controlla qui, prima di toccare il disco."""
    if register not in REGISTERS:
        raise UsageError(f"registro sconosciuto: «{register}» (quelli che ci sono: {', '.join(REGISTERS)})")
    return Path(root) / REGISTER_DIR / f"{register}.jsonl"


def _timestamp(now: datetime | None) -> str:
    """ISO-8601 UTC al secondo: `2026-12-17T09:30:00+00:00`. Un istante senza fuso è già UTC."""
    if now is None:
        now = datetime.now(timezone.utc)
    elif now.utcoffset() is None:
        now = now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc).isoformat(timespec="seconds")


def _numbered_records(path: Path) -> list[tuple[int, dict]]:
    """I record del file, ognuno con il numero della sua riga. Le righe vuote si saltano."""
    numbered = []
    # si divide solo sull'a capo: dentro un testo JSON possono esserci altri separatori di riga
    for number, raw in enumerate(path.read_bytes().split(b"\n"), start=1):
        try:
            line = raw.decode("utf-8").strip()
        except UnicodeDecodeError:
            raise DataError(f"{path}: riga {number}: non è un testo UTF-8") from None
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            raise DataError(f"{path}: riga {number}: non è JSON valido") from None
        if not isinstance(record, dict):
            raise DataError(f"{path}: riga {number}: non è un oggetto JSON")
        numbered.append((number, record))
    return numbered


def _next_seq(path: Path, numbered: list[tuple[int, dict]]) -> int:
    """L'ultimo `seq` più uno; 1 se il registro è vuoto."""
    if not numbered:
        return 1
    number, last = numbered[-1]
    seq = last.get("seq")
    if isinstance(seq, bool) or not isinstance(seq, int):
        raise DataError(f"{path}: riga {number}: manca il numero d'ordine «seq»")
    return seq + 1


def _ends_mid_line(path: Path) -> bool:
    """Vero se l'ultima scrittura si è fermata prima dell'a capo."""
    with open(path, "rb") as stream:
        if stream.seek(0, os.SEEK_END) == 0:
            return False
        stream.seek(-1, os.SEEK_END)
        return stream.read(1) != b"\n"


def read(root: Path, register: str) -> list[dict]:
    """I record del registro, nell'ordine in cui sono stati scritti. Vuoto se il file non c'è."""
    path = _register_file(root, register)
    if not path.exists():
        return []
    return [record for _, record in _numbered_records(path)]


def append(root: Path, register: str, record: dict, now: datetime | None = None) -> dict:
    """Aggiunge un record in fondo al registro e lo restituisce com'è stato scritto.

    `seq` e `ts` li mette il motore. Il registro si legge prima: se è danneggiato non si scrive.
    """
    path = _register_file(root, register)
    exists = path.exists()
    numbered = _numbered_records(path) if exists else []
    body = {key: value for key, value in record.items() if key not in ("seq", "ts")}
    written = {"seq": _next_seq(path, numbered), "ts": _timestamp(now), **body}
    line = json.dumps(written, ensure_ascii=False) + "\n"
    if exists and _ends_mid_line(path):
        line = "\n" + line
    path.parent.mkdir(exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as stream:
        stream.write(line)
        stream.flush()
        os.fsync(stream.fileno())
    return written
