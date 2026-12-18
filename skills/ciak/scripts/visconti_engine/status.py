"""Lo stato del progetto, ricavato solo dai file. `status` legge soltanto: non scrive niente.

Un registro danneggiato non lo ferma: diventa un avviso, e quello che non si può sapere resta vuoto.
"""
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from . import approvals, budget, paths, project, registers
from .errors import DataError, UsageError

NO_PROJECT = "Crea un progetto, oppure indicami la sua cartella."
DAMAGED = "registro danneggiato"

# che cosa non si può sapere quando quel registro non si legge
_CONSEQUENCES = {
    "approvals": "le approvazioni non si leggono: ogni brief risulta non approvato",
    "spend": "speso e rimanente non si possono calcolare",
}
_BRIEF_WORDS = {"approved": "approvato", "modified": "modificato dopo l'approvazione", "missing": "non approvato"}
_UNKNOWN = "non si può calcolare"


def _field(path: Path, data: dict, name: str) -> str:
    """Un campo di testo che in quel file deve esserci."""
    value = data.get(name)
    if not isinstance(value, str) or not value.strip():
        raise DataError(f"{path}: manca «{name}»")
    return value


def _unreadable_registers(root: Path) -> dict[str, str]:
    """I registri che non si leggono, ognuno con il motivo."""
    problems = {}
    for register in registers.REGISTERS:
        try:
            registers.read(root, register)
        except DataError as error:
            problems[register] = str(error)
    return problems


def _budget(root: Path, problems: dict[str, str]) -> dict | None:
    """Il budget con speso e rimanente, in testo; `None` se non c'è un budget."""
    current = budget.current(root)
    if current is None:
        return None
    amount, currency = current
    spent = remaining = None
    if "spend" not in problems:
        try:
            spent = budget.amount_text(budget.spent(root))
            remaining = budget.amount_text(budget.remaining(root))
        except DataError as error:   # il registro si legge, ma una spesa non è valida
            problems["spend"] = str(error)
            spent = remaining = None
    return {"amount": budget.amount_text(amount), "currency": currency, "spent": spent, "remaining": remaining}


def _library(root: Path) -> dict[str, int]:
    """Quante cartelle ci sono in ogni tipo della libreria. Quelle nascoste non contano."""
    counts = {}
    for kind in project.LIBRARY_KINDS:
        folder = root / "libreria" / kind
        entries = folder.iterdir() if folder.is_dir() else ()
        counts[kind] = sum(1 for entry in entries if entry.is_dir() and not entry.name.startswith("."))
    return counts


def _created(production: dict) -> datetime | None:
    """Quando è stata aperta la produzione; `None` se `created` manca o non è una data."""
    value = production.get("created")
    if not isinstance(value, str):
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=timezone.utc)


def _listed(root: Path) -> list[tuple[str, str, datetime | None]]:
    """Id, nome e apertura di ogni produzione, ordinate per id."""
    listed = []
    for production in project.list_productions(root):
        production_id, name = production.get("id"), production.get("name")
        if not all(isinstance(value, str) and value.strip() for value in (production_id, name)):
            raise DataError(f"{root / 'produzioni'}: un file {project.PRODUCTION_FILE} non ha «id» e «name» validi")
        listed.append((production_id, name, _created(production)))
    return listed


def _most_recent(listed: list[tuple[str, str, datetime | None]]) -> str | None:
    """L'id della produzione aperta per ultima: conta `created`, a parità l'id.

    Una produzione senza `created` valido conta come la più vecchia.
    """
    if not listed:
        return None
    oldest = datetime.min.replace(tzinfo=timezone.utc)
    newest = max(listed, key=lambda entry: (entry[2] is not None, entry[2] or oldest, entry[0]))
    return newest[0]


def _productions(root: Path, listed: list[tuple[str, str, datetime | None]], problems: dict[str, str]) -> list[dict]:
    """Le produzioni, ognuna con lo stato del suo brief; `missing` per tutte se le approvazioni non si leggono."""
    briefs = {}
    if "approvals" not in problems:
        try:
            for production_id, _, _ in listed:
                briefs[production_id] = approvals.approval_state(root, "brief", production=production_id)
        except DataError as error:   # il registro si legge, ma un'approvazione non è valida
            problems["approvals"] = str(error)
            briefs = {}
    return [{"id": production_id, "name": name, "brief": briefs.get(production_id, "missing")}
            for production_id, name, _ in listed]


def _warnings(problems: dict[str, str]) -> list[str]:
    warnings = []
    for register, message in problems.items():
        consequence = _CONSEQUENCES.get(register)
        warnings.append(f"{DAMAGED}: {message}" + (f" ({consequence})" if consequence else ""))
    return warnings


def _next(has_budget: bool, productions: list[dict], production: str | None) -> str:
    """Il prossimo passo: il primo caso che si applica. `production` è la produzione a cui si guarda."""
    if not has_budget:
        return "Definisci il budget del progetto."
    if not productions:
        return "Apri una produzione."
    chosen = next(entry for entry in productions if entry["id"] == production)
    if chosen["brief"] != "approved":
        return f"Fase 1, idea: il brief di {chosen['id']} non è approvato."
    return "Fase 2, stile."


def compute_status(start: Path, production: str | None = None) -> dict:
    """Lo stato del progetto che contiene `start`, e il prossimo passo.

    `production` sceglie la produzione a cui guarda `next`; l'elenco le riporta sempre tutte.
    """
    try:
        root = paths.find_project_root(start)
    except UsageError:
        return {"project": None, "next": NO_PROJECT}
    project_file = root / paths.PROJECT_FILE
    data = project.load_project(root)
    problems = _unreadable_registers(root)
    status = {
        "project": {
            "name": _field(project_file, data, "name"),
            "root": str(root),
            "owner": _field(project_file, data, "owner"),
        },
        "budget": _budget(root, problems),
        "library": _library(root),
    }
    listed = _listed(root)
    status["productions"] = _productions(root, listed, problems)
    if production is not None and all(entry["id"] != production for entry in status["productions"]):
        raise UsageError(f"la produzione «{production}» non esiste")
    status["warnings"] = _warnings(problems)
    looked_at = production if production is not None else _most_recent(listed)
    status["next"] = _next(status["budget"] is not None, status["productions"], looked_at)
    return status


def _money(text: str | None, currency: str) -> str:
    return _UNKNOWN if text is None else f"{budget.fmt_money(Decimal(text))} {currency}"


def render_text(status: dict) -> str:
    """Lo stesso stato da leggere: una cosa per riga, il prossimo passo per ultimo."""
    lines = []
    if status["project"] is None:
        lines.append("Progetto: nessuno")
    else:
        lines.append(f"Progetto: {status['project']['name']}")
        lines.append(f"Cartella: {status['project']['root']}")
        lines.append(f"Di: {status['project']['owner']}")
        current = status["budget"]
        if current is None:
            lines.append("Budget: non definito")
        else:
            lines.append(f"Budget: {_money(current['amount'], current['currency'])}")
            lines.append(f"Speso: {_money(current['spent'], current['currency'])}")
            lines.append(f"Restano: {_money(current['remaining'], current['currency'])}")
        for kind, count in status["library"].items():
            lines.append(f"Libreria, {kind}: {count}")
        if not status["productions"]:
            lines.append("Produzioni: nessuna")
        for production in status["productions"]:
            brief = _BRIEF_WORDS[production["brief"]]
            lines.append(f"Produzione {production['id']} («{production['name']}»): brief {brief}")
        for warning in status["warnings"]:
            lines.append(f"Avviso: {warning}")
    lines.append(f"Prossimo passo: {status['next']}")
    return "\n".join(lines)
