"""Gli errori del motore. Ognuno porta il codice con cui il comando esce."""


class ViscontiError(Exception):
    """Un errore da dire alla persona in una riga, senza traccia Python."""

    exit_code = 1


class GateError(ViscontiError):
    """Un cancello rifiuta: manca un'approvazione, il budget non basta."""

    exit_code = 1


class UsageError(ViscontiError):
    """Il comando è stato chiamato male."""

    exit_code = 2


class DataError(ViscontiError):
    """Un file dello stato è danneggiato."""

    exit_code = 3
