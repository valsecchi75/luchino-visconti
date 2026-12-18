"""Il budget del progetto: quanto si può spendere, quanto si è speso, quanto resta.

Senza un budget detto dall'utente non si spende niente. I conti sono in `Decimal`;
sui file un importo è sempre il testo del decimale, mai un numero in virgola mobile.
"""
import re
from datetime import datetime
from decimal import MAX_PREC, ROUND_HALF_UP, Context, Decimal
from pathlib import Path

from . import project, registers
from .errors import DataError, GateError, UsageError
from .paths import PROJECT_FILE

KIND = "budget"   # i record del budget stanno nel registro delle approvazioni
BASES = ("listino", "riportato", "stima")
NO_BUDGET = "non c'è un budget: definiscilo con /ciak"

_TYPED = re.compile(r"([0-9]+)(?:[.,]([0-9]+))?")   # come lo scrive una persona: `50`, `50.5`, `50,5`
_STORED = re.compile(r"[0-9]+(?:\.[0-9]+)?")    # come sta sui file
_CURRENCY = re.compile(r"[A-Z]{3}")
_FOUR_DECIMALS = Decimal("0.0001")
_EXACT = Context(prec=MAX_PREC)   # i conti non si arrotondano mai da soli, nemmeno su un importo lunghissimo


def parse_amount(text: str) -> Decimal:
    """L'importo scritto dall'utente: solo cifre, con al massimo un separatore decimale (punto o virgola).

    Al massimo quattro decimali, quelli che `fmt_money` mostra. Tre cifre dopo il separatore con una
    parte intera non nulla si rifiutano: in italiano `1.000` è mille, altrove è uno.
    """
    typed = _TYPED.fullmatch(text.strip())
    if typed is None:
        raise UsageError(f"importo non valido: «{text}» (solo cifre, con il punto o la virgola per i decimali)")
    whole, decimals = typed.group(1), typed.group(2) or ""
    if len(decimals) > 4:
        raise UsageError(f"importo con troppi decimali: «{text}» (al massimo quattro)")
    if len(decimals) == 3 and int(whole) != 0:
        as_decimals = decimals[:2] if decimals.endswith("0") else decimals + "0"
        raise UsageError(
            f"importo ambiguo «{text}»: scrivi {int(whole)}{decimals} per le migliaia, "
            f"oppure {int(whole)}.{as_decimals} per i decimali"
        )
    amount = Decimal(f"{whole}.{decimals}" if decimals else whole)
    if amount == 0:
        raise UsageError(f"l'importo deve essere maggiore di zero: «{text}»")
    return amount


def fmt_money(d: Decimal) -> str:
    """L'importo da mostrare: al massimo quattro decimali, almeno due."""
    text = format(d.quantize(_FOUR_DECIMALS, rounding=ROUND_HALF_UP, context=_EXACT), "f")
    for _ in range(2):
        text = text.removesuffix("0")
    return text


def amount_text(amount: Decimal) -> str:
    """L'importo come va sui file: `50`, `50.5`, `0.014`."""
    return format(amount.normalize(_EXACT), "f")


def _positive(amount: Decimal) -> Decimal:
    if not isinstance(amount, Decimal) or not amount.is_finite() or amount <= 0:
        raise UsageError(f"l'importo deve essere un decimale maggiore di zero: «{amount}»")
    return amount


def _stored(text) -> Decimal | None:
    """L'importo letto da un file; `None` se non è il testo di un decimale."""
    if not isinstance(text, str) or not _STORED.fullmatch(text):
        return None
    return Decimal(text)


def _stored_budget(data: dict, root: Path) -> tuple[Decimal, str] | None:
    """Importo e valuta del budget in `visconti.json`; `None` se non c'è un budget."""
    stored = data.get("budget")
    if stored is None:
        return None
    amount = _stored(stored.get("amount")) if isinstance(stored, dict) else None
    currency = stored.get("currency") if isinstance(stored, dict) else None
    if amount is None or amount <= 0 or not isinstance(currency, str) or not _CURRENCY.fullmatch(currency):
        raise DataError(f"{root / PROJECT_FILE}: il budget non è valido")
    return amount, currency


def current(root: Path) -> tuple[Decimal, str] | None:
    """Importo e valuta del budget del progetto; `None` se non c'è un budget."""
    return _stored_budget(project.load_project(root), root)


def _spends(root: Path) -> list[tuple[str | None, str, Decimal]]:
    """Produzione, valuta e importo di ogni spesa del registro, nell'ordine in cui sono state scritte."""
    spends = []
    for record in registers.read(root, "spend"):
        production, currency, amount = record.get("production"), record.get("currency"), _stored(record.get("amount"))
        if amount is None or not isinstance(currency, str) or not isinstance(production, (str, type(None))):
            raise DataError(f"registro spend: seq {record.get('seq')}: la spesa non è valida")
        spends.append((production, currency, amount))
    return spends


def _spent_in(root: Path, currency: str) -> Decimal:
    total = Decimal("0")
    for _, spent_currency, amount in _spends(root):
        if spent_currency == currency:
            total = _EXACT.add(total, amount)
    return total


def _left(root: Path, budget: tuple[Decimal, str]) -> Decimal:
    """Quanto resta di quel budget."""
    return _EXACT.subtract(budget[0], _spent_in(root, budget[1]))


def set_budget(
    root: Path,
    amount: Decimal,
    currency: str,
    words: str,
    by: str | None = None,
    now: datetime | None = None,
) -> dict:
    """Fissa il budget con le parole dell'utente e restituisce il record scritto nel registro.

    Prima il registro, poi `visconti.json`: se il registro è danneggiato il progetto non cambia.
    """
    root = Path(root)
    _positive(amount)
    if not isinstance(currency, str) or not _CURRENCY.fullmatch(currency):
        raise UsageError(f"valuta non valida: «{currency}» (servono tre lettere maiuscole, per esempio USD)")
    if not words.strip():
        raise UsageError("--words: mancano le parole dell'utente")
    data = project.load_project(root)
    previous = _stored_budget(data, root)
    if by is None:
        by = data.get("owner")
        if not isinstance(by, str) or not by.strip():
            raise DataError(f"{root / PROJECT_FILE}: manca «owner»")
    record = registers.append(root, "approvals", {
        "kind": KIND,
        "amount": amount_text(amount),
        "currency": currency,
        "previous": None if previous is None else amount_text(previous[0]),
        "words": words,
        "by": by,
    }, now=now)
    data["budget"] = {"amount": record["amount"], "currency": currency, "set_at": record["ts"]}
    project.save_project(root, data)
    return record


def spent(root: Path) -> Decimal:
    """Quanto si è speso nella valuta del budget. Zero se non c'è un budget."""
    budget = current(root)
    return Decimal("0") if budget is None else _spent_in(root, budget[1])


def remaining(root: Path) -> Decimal | None:
    """Quanto resta del budget; `None` se non c'è un budget."""
    budget = current(root)
    return None if budget is None else _left(root, budget)


def can_spend(root: Path, amount: Decimal, currency: str) -> tuple[bool, str]:
    """Si può spendere `amount`? La risposta e, se è no, il motivo da dire all'utente."""
    _positive(amount)
    budget = current(root)
    if budget is None:
        return False, NO_BUDGET
    total, budget_currency = budget
    if currency != budget_currency:
        return False, f"valuta diversa da quella del budget ({currency} invece di {budget_currency})"
    left = _left(root, budget)
    if amount > left:
        return False, f"il budget non basta: restano {fmt_money(left)} {budget_currency}"
    return True, ""


def record_spend(
    root: Path,
    amount: Decimal,
    currency: str,
    model: str,
    door: str,
    basis: str,
    production: str | None = None,
    job: str | None = None,
    note: str | None = None,
    now: datetime | None = None,
) -> dict:
    """Scrive una spesa nel registro, se il budget lo permette; altrimenti `GateError` con il motivo."""
    root = Path(root)
    _positive(amount)
    if basis not in BASES:
        raise UsageError(f"base del costo sconosciuta: «{basis}» (quelle che ci sono: {', '.join(BASES)})")
    if not model.strip():
        raise UsageError("manca il modello della spesa")
    if not door.strip():
        raise UsageError("manca la porta della spesa")
    ok, why = can_spend(root, amount, currency)
    if not ok:
        raise GateError(why)
    return registers.append(root, "spend", {
        "amount": amount_text(amount),
        "currency": currency,
        "model": model,
        "door": door,
        "basis": basis,
        "production": production,
        "job": job,
        "note": note,
    }, now=now)


def spend_by_production(root: Path) -> dict[str | None, dict[str, Decimal]]:
    """Il totale speso per produzione e per valuta. Le spese senza produzione stanno sotto `None`."""
    totals: dict[str | None, dict[str, Decimal]] = {}
    for production, currency, amount in _spends(root):
        by_currency = totals.setdefault(production, {})
        by_currency[currency] = _EXACT.add(by_currency.get(currency, Decimal("0")), amount)
    return totals


def cost_line(root: Path, amount: Decimal) -> str:
    """La riga da stampare dopo una generazione: il costo, quanto resta, di quanto."""
    budget = current(root)
    if budget is None:
        raise GateError(NO_BUDGET)
    total, currency = budget
    left = _left(root, budget)
    return f"Costo: {fmt_money(amount)} {currency} · Restano: {fmt_money(left)} {currency} di {fmt_money(total)} {currency}"
