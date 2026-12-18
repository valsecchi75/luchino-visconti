"""La riga di comando: argparse, smistamento, stampa degli errori."""
import argparse
import ctypes
import getpass
import json
import os
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

from . import __version__, approvals, budget, doctor, keys, paths, project, status
from .errors import DataError, UsageError, ViscontiError


# Dopo `keys` può essere stata scritta una chiave: questi errori non ripetono mai quello che è stato scritto.
_KEYS_USAGE = (
    "keys: il comando non è scritto bene. Si scrive «keys check [NOME ...] [--json]» oppure «keys set NOME». "
    "Non ripeto quello che hai scritto: potrebbe essere una chiave"
)
_KEY_VALUE_IN_COMMAND = (
    "il valore di una chiave non si scrive nel comando: scrivi solo «keys set NOME», il valore te lo chiede "
    "il comando. Se l'hai scritto, adesso è nella cronologia della shell"
)


class _Parser(argparse.ArgumentParser):
    """Un errore d'uso esce come gli altri errori del motore: una riga `ERRORE:`."""

    fixed_error = None   # se c'è, sostituisce il messaggio di argparse, che ripete quello che è stato scritto

    def error(self, message):
        raise UsageError(self.fixed_error or message)


def _use_utf8():
    """Stdout e stderr in UTF-8 anche quando la console è in un'altra codifica."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")


def _one_line(text):
    return " ".join(str(text).split())


def _disk_error(error):
    """Un errore del disco detto in una riga: prima il percorso, poi il motivo."""
    reason = error.strerror or str(error)
    return _one_line(f"{error.filename}: {reason}" if error.filename else reason)


def _start(args):
    """La cartella da cui si cerca il progetto: `--project` se c'è, altrimenti quella corrente."""
    if not args.project:
        return Path.cwd()
    start = Path(args.project)
    if not start.is_dir():
        raise UsageError(f"--project: la cartella non esiste: {start}")
    return start


def _project_root(args):
    """La radice del progetto: si risale da `--project` se c'è, altrimenti dalla cartella corrente."""
    return paths.find_project_root(_start(args))


def _day(text):
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"data non valida: «{text}» (serve AAAA-MM-GG)") from None


def _new_project(args):
    path = Path(args.path).resolve()
    project.new_project(path, args.name, owner=args.owner)
    print(f"Progetto «{args.name}» creato in: {path}")
    return 0


def _new_production(args):
    root = _project_root(args)
    production = project.new_production(root, args.name, day=args.date)
    print(f"Produzione {production['id']} creata in: {project.production_dir(root, production['id'])}")
    return 0


def _approve(args):
    root = _project_root(args)
    record = approvals.approve(root, args.what, args.paths, args.words, production=args.production)
    print(f"Approvato: {record['what']}")
    for entry in record["paths"]:
        print(entry["path"])
    return 0


def _budget_set(args):
    root = _project_root(args)
    record = budget.set_budget(root, budget.parse_amount(args.amount), args.currency, args.words)
    line = f"Budget del progetto: {budget.fmt_money(Decimal(record['amount']))} {record['currency']}"
    if record["previous"] is not None:
        line += f" (prima: {budget.fmt_money(Decimal(record['previous']))})"
    print(line)
    return 0


def _amounts(by_currency):
    """`2.00 USD, 3.00 EUR`: un importo per valuta."""
    return ", ".join(f"{budget.fmt_money(amount)} {currency}" for currency, amount in by_currency.items())


def _spend(args):
    root = _project_root(args)
    current = budget.current(root)
    by_production = budget.spend_by_production(root)
    if current is None:
        print("Non c'è un budget: definiscilo con /ciak")
    else:
        total, currency = current
        print(f"Speso: {budget.fmt_money(budget.spent(root))} {currency}")
        print(f"Restano: {budget.fmt_money(budget.remaining(root))} {currency} di {budget.fmt_money(total)} {currency}")
    for production, by_currency in by_production.items():
        label = "senza produzione" if production is None else production
        print(f"{label}: {_amounts(by_currency)}")
    return 0


def _keys_check(args):
    found = keys.key_status(args.names)
    if args.json:
        print(json.dumps(found, ensure_ascii=False, indent=2))
        return 0
    if not found:
        print("Non c'è ancora nessuna chiave.")
    for key in found:
        source = f" ({key['source']})" if key["source"] else ""
        print(f"{key['name']}: {key['state']}{source}")
    return 0


def _stdin_is_terminal():
    """Vero solo se dall'altra parte c'è una persona alla tastiera.

    Su Windows `isatty()` dice di sì anche al dispositivo nullo (`NUL`), che è quello che riceve
    un comando lanciato da un programma: lì vale solo una console vera.
    """
    stream = sys.stdin
    try:
        if stream is None or not stream.isatty():
            return False
        if os.name != "nt":
            return True
        import msvcrt
        handle = msvcrt.get_osfhandle(stream.fileno())
        mode = ctypes.c_uint32()
        return bool(ctypes.WinDLL("kernel32").GetConsoleMode(ctypes.c_void_p(handle), ctypes.byref(mode)))
    except (OSError, ValueError):
        return False


def _keys_set(args):
    """La chiave la scrive la persona nel suo terminale: non passa dalla chat e non si stampa."""
    name = keys.check_name(args.name)
    if not _stdin_is_terminal():
        raise UsageError(
            "questo comando va lanciato da te, nel tuo terminale: la chiave non deve passare dalla chat"
        )
    try:
        value = getpass.getpass(f"Valore di {name} (non si vede mentre lo scrivi o lo incolli): ")
    except (KeyboardInterrupt, EOFError):
        raise UsageError(f"interrotto: {name} non è stata scritta") from None
    keys.store_key(name, value.strip())
    print(f"Chiave {name} salvata.")
    return 0


def _status(args):
    """Lo stato si ricava dai file. Fuori da un progetto non è un errore: lo dice, ed esce con 0."""
    current = status.compute_status(_start(args), production=args.production)
    print(json.dumps(current, ensure_ascii=False, indent=2) if args.json else status.render_text(current))
    return 0


def _doctor(args):
    """Un rapporto: esce con 0 anche quando un controllo non passa."""
    checks = doctor.run()
    if args.json:
        print(json.dumps(checks, ensure_ascii=False, indent=2))
        return 0
    for check in checks:
        print(f"{check['check']}: {'ok' if check['ok'] else 'non va'} ({check['detail']})")
    return 0


def build_parser():
    parser = _Parser(
        prog="visconti",
        description="Luchino Visconti: il motore. Lo stato è nei file.",
    )
    parser.add_argument("--version", action="version", version=f"visconti {__version__}")
    parser.add_argument("--project", metavar="PATH", help="la cartella del progetto")
    commands = parser.add_subparsers(dest="command", metavar="COMANDO")

    new_project = commands.add_parser("new-project", help="crea un progetto in una cartella")
    new_project.add_argument("path", metavar="PATH", help="la cartella del progetto")
    new_project.add_argument("--name", metavar="NOME", required=True, help="il nome del progetto")
    new_project.add_argument("--owner", metavar="CHI", help="di chi è (predefinito: Luchino Visconti)")
    new_project.set_defaults(handler=_new_project)

    new_production = commands.add_parser("new-production", help="apre una produzione nel progetto")
    new_production.add_argument("name", metavar="NOME", help="il nome della produzione")
    new_production.add_argument("--date", metavar="AAAA-MM-GG", type=_day, help="il giorno (predefinito: oggi)")
    new_production.set_defaults(handler=_new_production)

    approve = commands.add_parser("approve", help="registra un'approvazione: le parole dell'utente e le impronte")
    approve.add_argument("what", metavar="WHAT", help="che cosa si approva (per esempio: brief)")
    approve.add_argument("paths", metavar="PATH", nargs="+", help="file o cartelle approvati, dalla radice del progetto")
    approve.add_argument("--words", metavar="PAROLE", required=True, help="le parole dell'utente")
    approve.add_argument("--production", metavar="ID", help="la produzione a cui vale l'approvazione")
    approve.set_defaults(handler=_approve)

    budget_command = commands.add_parser("budget", help="il budget del progetto")
    budget_actions = budget_command.add_subparsers(dest="action", metavar="AZIONE", required=True)
    budget_set = budget_actions.add_parser("set", help="fissa il budget con le parole dell'utente")
    budget_set.add_argument("amount", metavar="IMPORTO", help="quanto si può spendere (per esempio: 50 oppure 50,5)")
    budget_set.add_argument("--currency", metavar="VALUTA", default="USD", help="tre lettere maiuscole (predefinita: USD)")
    budget_set.add_argument("--words", metavar="PAROLE", required=True, help="le parole dell'utente")
    budget_set.set_defaults(handler=_budget_set)

    spend = commands.add_parser("spend", help="quanto si è speso, quanto resta, e per quale produzione")
    spend.set_defaults(handler=_spend)

    keys_command = commands.add_parser("keys", help="le chiavi, per nome: il valore non si mostra mai")
    keys_actions = keys_command.add_subparsers(dest="action", metavar="AZIONE", required=True)
    keys_check = keys_actions.add_parser("check", help="quali chiavi ci sono, quali mancano, e da dove vengono")
    keys_check.add_argument("names", metavar="NOME", nargs="*", help="le chiavi da controllare (oltre a quelle del file)")
    keys_check.add_argument("--json", action="store_true", help="l'elenco in JSON")
    keys_check.set_defaults(handler=_keys_check)
    keys_set = keys_actions.add_parser("set", help="scrive una chiave: solo da te, nel tuo terminale")
    keys_set.add_argument("name", metavar="NOME", help="il nome della chiave (per esempio: MUSE_API_KEY)")
    keys_set.set_defaults(handler=_keys_set)
    for keys_parser in (keys_command, keys_check, keys_set):
        keys_parser.fixed_error = _KEYS_USAGE

    status_command = commands.add_parser("status", help="lo stato del progetto e il prossimo passo, dai file")
    status_command.add_argument("--production", metavar="ID", help="la produzione a cui guarda il prossimo passo")
    status_command.add_argument("--json", action="store_true", help="lo stato in JSON")
    status_command.set_defaults(handler=_status)

    doctor_command = commands.add_parser("doctor", help="controlla l'ambiente: python, ffmpeg, cartella utente, chiavi")
    doctor_command.add_argument("--json", action="store_true", help="l'elenco dei controlli in JSON")
    doctor_command.set_defaults(handler=_doctor)

    return parser


def _parse(parser, argv):
    """Come `parse_args`, ma gli argomenti di troppo dopo `keys` non tornano nell'errore."""
    args, surplus = parser.parse_known_args(argv)
    if surplus and args.command == "keys":
        raise UsageError(_KEY_VALUE_IN_COMMAND if args.action == "set" else _KEYS_USAGE)
    if surplus:
        parser.error("unrecognized arguments: " + " ".join(surplus))   # le parole di argparse
    return args


def main(argv=None):
    _use_utf8()
    parser = build_parser()
    try:
        args = _parse(parser, argv)
        if args.command is None:
            parser.print_help(sys.stderr)
            return UsageError.exit_code
        return args.handler(args)
    except ViscontiError as error:
        print(f"ERRORE: {error}", file=sys.stderr)
        return error.exit_code
    except OSError as error:  # il disco dice di no: non è un cancello, è un errore d'uso
        print(f"ERRORE: {_disk_error(error)}", file=sys.stderr)
        return UsageError.exit_code
    except SystemExit as stop:  # --help e --version: argparse stampa ed esce da sé
        return stop.code or 0
    except Exception as error:  # ultima rete: mai una traccia Python
        print(f"ERRORE: errore inatteso ({type(error).__name__}): {_one_line(error)}", file=sys.stderr)
        return DataError.exit_code
