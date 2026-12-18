# tests/test_budget.py
import json, unittest
from datetime import datetime, timezone
from decimal import Decimal
from tests.helpers import TempWorld
from visconti_engine import budget
from visconti_engine.errors import DataError, GateError, UsageError

NOW = datetime(2026, 12, 17, 9, 30, tzinfo=timezone.utc)

def setup(w):
    w.cli("new-project", str(w.project), "--name", "Prova")

def project_file(w):
    return json.loads((w.project / "visconti.json").read_text(encoding="utf-8"))

class Amounts(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(budget.parse_amount("50,5"), Decimal("50.5"))
        self.assertEqual(budget.parse_amount(" 50 "), Decimal("50"))
        for bad in ("0", "-3", "tanto", ""):
            with self.assertRaises(UsageError):
                budget.parse_amount(bad)
    def test_fmt(self):
        self.assertEqual(budget.fmt_money(Decimal("0.8")), "0.80")
        self.assertEqual(budget.fmt_money(Decimal("0.0140")), "0.014")
        self.assertEqual(budget.fmt_money(Decimal("50")), "50.00")

    def test_parse_takes_only_digits_and_one_separator(self):
        self.assertEqual(budget.parse_amount("0.014"), Decimal("0.014"))
        for bad in ("+5", "1e3", "NaN", "Infinity", "1.000,50", "1 000", "5.", ",5", "0,00", "٥"):
            with self.subTest(bad=bad):
                with self.assertRaises(UsageError) as caught:
                    budget.parse_amount(bad)
                self.assertIn(bad, str(caught.exception))

    def test_parse_refuses_ambiguous_thousands(self):
        for bad in ("1.000", "12,500", "1,000"):
            with self.subTest(bad=bad):
                with self.assertRaises(UsageError) as caught:
                    budget.parse_amount(bad)
                self.assertIn(f"«{bad}»", str(caught.exception))
                self.assertIn("ambiguo", str(caught.exception))
        self.assertIn("scrivi 1000 ", self._refusal("1.000"))
        self.assertIn(" 1.00 ", self._refusal("1.000"))
        self.assertIn("scrivi 12500 ", self._refusal("12,500"))
        self.assertIn(" 12.50 ", self._refusal("12,500"))
        self.assertEqual(budget.parse_amount("0.014"), Decimal("0.014"))
        self.assertEqual(budget.parse_amount("0,250"), Decimal("0.25"))
        self.assertEqual(budget.parse_amount("1.0000"), Decimal("1"))
        self.assertEqual(budget.parse_amount("1000"), Decimal("1000"))

    def test_parse_refuses_more_than_four_decimals(self):
        for bad in ("0,00005", "50.12345"):
            with self.subTest(bad=bad):
                self.assertIn(f"«{bad}»", self._refusal(bad))
        self.assertEqual(budget.parse_amount("50,1234"), Decimal("50.1234"))

    def _refusal(self, text):
        with self.assertRaises(UsageError) as caught:
            budget.parse_amount(text)
        return str(caught.exception)

    def test_fmt_rounds_half_up_to_four_decimals(self):
        for given, expected in (("1.23456", "1.2346"), ("0.00005", "0.0001"), ("0.00004", "0.00"),
                                ("49.2", "49.20"), ("0.125", "0.125"), ("1200", "1200.00")):
            with self.subTest(given=given):
                self.assertEqual(budget.fmt_money(Decimal(given)), expected)

class Budget(unittest.TestCase):
    def test_no_budget_no_spend(self):
        with TempWorld() as w:
            setup(w)
            self.assertIsNone(budget.remaining(w.project))
            ok, why = budget.can_spend(w.project, Decimal("1"), "USD")
            self.assertEqual((ok, why), (False, "non c'è un budget: definiscilo con /ciak"))
            with self.assertRaises(GateError):
                budget.record_spend(w.project, Decimal("1"), "USD", "m", "manuale", "stima")

    def test_set_spend_remaining(self):
        with TempWorld() as w:
            setup(w)
            r = w.cli("budget", "set", "50", "--words", "cinquanta dollari")
            self.assertEqual(r.returncode, 0, r.stderr)
            data = json.loads((w.project / "visconti.json").read_text(encoding="utf-8"))
            self.assertEqual((data["budget"]["amount"], data["budget"]["currency"]), ("50", "USD"))
            budget.record_spend(w.project, Decimal("0.8"), "USD", "m", "manuale", "listino")
            self.assertEqual(budget.remaining(w.project), Decimal("49.2"))
            self.assertEqual(budget.cost_line(w.project, Decimal("0.8")),
                             "Costo: 0.80 USD · Restano: 49.20 USD di 50.00 USD")

    def test_budget_exhausted(self):
        with TempWorld() as w:
            setup(w)
            w.cli("budget", "set", "1", "--words", "uno")
            ok, why = budget.can_spend(w.project, Decimal("1.5"), "USD")
            self.assertFalse(ok)
            self.assertEqual(why, "il budget non basta: restano 1.00 USD")
            self.assertEqual(budget.can_spend(w.project, Decimal("1"), "USD"), (True, ""))

    def test_other_currency_is_refused(self):
        with TempWorld() as w:
            setup(w)
            w.cli("budget", "set", "50", "--words", "cinquanta")
            ok, why = budget.can_spend(w.project, Decimal("1"), "EUR")
            self.assertEqual((ok, why), (False, "valuta diversa da quella del budget (EUR invece di USD)"))

    def test_raising_the_budget_keeps_history(self):
        with TempWorld() as w:
            setup(w)
            w.cli("budget", "set", "10", "--words", "dieci")
            w.cli("budget", "set", "30", "--words", "alza a trenta")
            from visconti_engine import registers
            recs = [r for r in registers.read(w.project, "approvals") if r["kind"] == "budget"]
            self.assertEqual([(r["previous"], r["amount"]) for r in recs], [(None, "10"), ("10", "30")])

    def test_cli_rejects_bad_input(self):
        with TempWorld() as w:
            setup(w)
            self.assertEqual(w.cli("budget", "set", "0", "--words", "zero").returncode, 2)
            self.assertEqual(w.cli("budget", "set", "50", "--words", "").returncode, 2)
            self.assertEqual(w.cli("budget", "set", "50", "--currency", "euro", "--words", "x").returncode, 2)
            # un comando sconosciuto esce anch'esso con 2: i rifiuti non scrivono, il comando giusto passa
            self.assertIsNone(project_file(w)["budget"])
            self.assertEqual(w.cli("budget", "set", "50", "--words", "x").returncode, 0)

    def test_spend_report(self):
        with TempWorld() as w:
            setup(w)
            w.cli("budget", "set", "50", "--words", "cinquanta")
            budget.record_spend(w.project, Decimal("2"), "USD", "m", "manuale", "stima", production="2026-12-17-spot")
            r = w.cli("spend")
            self.assertEqual(r.returncode, 0)
            for piece in ("2.00 USD", "48.00 USD", "2026-12-17-spot"):
                self.assertIn(piece, r.stdout)

class Library(unittest.TestCase):
    def test_set_budget_writes_text_and_the_words(self):
        with TempWorld() as w:
            setup(w)
            record = budget.set_budget(w.project, Decimal("50.50"), "EUR", "cinquanta e mezzo", now=NOW)
            data = project_file(w)
            self.assertEqual(data["budget"],
                             {"amount": "50.5", "currency": "EUR", "set_at": "2026-12-17T09:30:00+00:00"})
            self.assertEqual(
                {key: record[key] for key in ("kind", "amount", "currency", "previous", "words", "by")},
                {"kind": "budget", "amount": "50.5", "currency": "EUR", "previous": None,
                 "words": "cinquanta e mezzo", "by": data["owner"]})
            self.assertEqual(budget.set_budget(w.project, Decimal("60"), "EUR", "sessanta", by="altra")["by"], "altra")

    def test_refused_budget_writes_nothing(self):
        from visconti_engine import registers
        with TempWorld() as w:
            setup(w)
            refused = ((Decimal("0"), "USD", "x"), (Decimal("-1"), "USD", "x"), (Decimal("NaN"), "USD", "x"),
                       (Decimal("50"), "usd", "x"), (Decimal("50"), "EURO", "x"), (Decimal("50"), "USD", " \n"))
            for amount, currency, words in refused:
                with self.subTest(amount=amount, currency=currency, words=words):
                    with self.assertRaises(UsageError):
                        budget.set_budget(w.project, amount, currency, words)
            self.assertEqual(registers.read(w.project, "approvals"), [])
            self.assertIsNone(project_file(w)["budget"])

    def test_damaged_register_refuses_before_the_project_file_changes(self):
        with TempWorld() as w:
            setup(w)
            (w.project / "registro" / "approvals.jsonl").write_bytes(b'{"seq": 1, "ts"')
            before = (w.project / "visconti.json").read_bytes()
            with self.assertRaises(DataError):
                budget.set_budget(w.project, Decimal("50"), "USD", "cinquanta")
            self.assertEqual((w.project / "visconti.json").read_bytes(), before)

    def test_spend_record_and_its_refusals(self):
        from visconti_engine import registers
        with TempWorld() as w:
            setup(w)
            budget.set_budget(w.project, Decimal("50"), "USD", "cinquanta")
            record = budget.record_spend(w.project, Decimal("0.80"), "USD", "modello", "manuale", "listino",
                                         production="2026-12-17-spot", job="j1", note="una prova", now=NOW)
            self.assertEqual(
                {key: value for key, value in record.items() if key != "seq"},
                {"ts": "2026-12-17T09:30:00+00:00", "amount": "0.8", "currency": "USD", "model": "modello",
                 "door": "manuale", "basis": "listino", "production": "2026-12-17-spot", "job": "j1",
                 "note": "una prova"})
            refused = ((Decimal("0"), "m", "manuale", "stima"), (Decimal("-1"), "m", "manuale", "stima"),
                       (Decimal("1"), "m", "manuale", "a occhio"), (Decimal("1"), " ", "manuale", "stima"),
                       (Decimal("1"), "m", "", "stima"))
            for amount, model, door, basis in refused:
                with self.subTest(amount=amount, model=model, door=door, basis=basis):
                    with self.assertRaises(UsageError):
                        budget.record_spend(w.project, amount, "USD", model, door, basis)
            with self.assertRaises(GateError) as caught:
                budget.record_spend(w.project, Decimal("100"), "USD", "m", "manuale", "stima")
            self.assertEqual(str(caught.exception), "il budget non basta: restano 49.20 USD")
            self.assertEqual(len(registers.read(w.project, "spend")), 1)

    def test_spent_counts_only_the_budget_currency(self):
        with TempWorld() as w:
            setup(w)
            self.assertEqual(budget.spent(w.project), Decimal("0"))
            budget.set_budget(w.project, Decimal("50"), "USD", "cinquanta dollari")
            budget.record_spend(w.project, Decimal("2"), "USD", "m", "manuale", "stima")
            budget.set_budget(w.project, Decimal("40"), "EUR", "quaranta euro")
            self.assertEqual(budget.spent(w.project), Decimal("0"))
            self.assertEqual(budget.remaining(w.project), Decimal("40"))
            budget.record_spend(w.project, Decimal("1.5"), "EUR", "m", "manuale", "stima")
            self.assertEqual(budget.spent(w.project), Decimal("1.5"))

    def test_a_very_long_amount_is_not_rounded(self):
        with TempWorld() as w:
            setup(w)
            long = "9" * 35
            budget.set_budget(w.project, Decimal(long), "USD", "tantissimo")
            self.assertEqual(project_file(w)["budget"]["amount"], long)
            budget.record_spend(w.project, Decimal("0.8"), "USD", "m", "manuale", "stima")
            self.assertEqual(budget.remaining(w.project), Decimal("9" * 34 + "8.2"))
            self.assertEqual(budget.fmt_money(budget.remaining(w.project)), "9" * 34 + "8.20")

    def test_cost_line_needs_a_budget(self):
        with TempWorld() as w:
            setup(w)
            with self.assertRaises(GateError) as caught:
                budget.cost_line(w.project, Decimal("0.8"))
            self.assertEqual(str(caught.exception), "non c'è un budget: definiscilo con /ciak")

class Commands(unittest.TestCase):
    def test_budget_set_confirms_in_one_line(self):
        with TempWorld() as w:
            setup(w)
            first = w.cli("budget", "set", "50,5", "--words", "cinquanta e mezzo")
            self.assertEqual((first.returncode, first.stderr), (0, ""))
            self.assertEqual(first.stdout.splitlines(), ["Budget del progetto: 50.50 USD"])
            self.assertEqual(project_file(w)["budget"]["amount"], "50.5")
            second = w.cli("budget", "set", "80", "--currency", "EUR", "--words", "ottanta euro")
            self.assertEqual(len(second.stdout.splitlines()), 1)
            for piece in ("80.00 EUR", "50.50"):
                self.assertIn(piece, second.stdout)

    def test_refusals_say_what_is_wrong(self):
        with TempWorld() as w:
            setup(w)
            cases = ((("budget",), "ERRORE:"),
                     (("budget", "set", "0", "--words", "zero"), "«0»"),
                     (("budget", "set", "-3", "--words", "meno tre"), "«-3»"),
                     (("budget", "set", "50", "--words", " "), "--words"),
                     (("budget", "set", "50", "--currency", "euro", "--words", "x"), "«euro»"))
            for args, piece in cases:
                with self.subTest(args=args):
                    r = w.cli(*args)
                    self.assertEqual(r.returncode, 2)
                    self.assertTrue(r.stderr.startswith("ERRORE:"), r.stderr)
                    self.assertIn(piece, r.stderr)
                    self.assertNotIn("Traceback", r.stderr)
            self.assertIsNone(project_file(w)["budget"])

    def test_ambiguous_amount_sets_no_budget(self):
        with TempWorld() as w:
            setup(w)
            r = w.cli("budget", "set", "1.000", "--words", "mille")
            self.assertEqual((r.returncode, r.stdout), (2, ""))
            self.assertTrue(r.stderr.startswith("ERRORE:"), r.stderr)
            self.assertIn("«1.000»", r.stderr)
            self.assertIsNone(project_file(w)["budget"])
            self.assertFalse((w.project / "registro" / "approvals.jsonl").exists())

    def test_spend_without_a_budget_does_not_crash(self):
        with TempWorld() as w:
            setup(w)
            empty = w.cli("spend")
            self.assertEqual((empty.returncode, empty.stderr), (0, ""))
            self.assertIn("non c'è un budget", empty.stdout.lower())
            budget.set_budget(w.project, Decimal("50"), "USD", "cinquanta")
            budget.record_spend(w.project, Decimal("2"), "USD", "m", "manuale", "stima", production="2026-12-17-spot")
            budget.record_spend(w.project, Decimal("0.5"), "USD", "m", "manuale", "stima")
            budget.record_spend(w.project, Decimal("1"), "USD", "m", "manuale", "stima", production="2026-12-17-spot")
            full = w.cli("spend")
            self.assertEqual(full.stdout.splitlines(),
                             ["Speso: 3.50 USD", "Restano: 46.50 USD di 50.00 USD",
                              "2026-12-17-spot: 3.00 USD", "senza produzione: 0.50 USD"])
            data = project_file(w)
            data["budget"] = None   # il budget tolto a mano: la spesa resta nel registro
            (w.project / "visconti.json").write_text(json.dumps(data), encoding="utf-8")
            orphan = w.cli("spend")
            self.assertEqual((orphan.returncode, orphan.stderr), (0, ""))
            self.assertIn("non c'è un budget", orphan.stdout.lower())
            for piece in ("2026-12-17-spot: 3.00 USD", "senza produzione: 0.50 USD"):
                self.assertIn(piece, orphan.stdout)

    def test_damaged_state_exits_3(self):
        with TempWorld() as w:
            setup(w)
            w.cli("budget", "set", "50", "--words", "cinquanta")
            (w.project / "registro" / "spend.jsonl").write_bytes(b'{"seq": 1, "ts": "x", "amount": "tanto", "currency": "USD"}\n')
            r = w.cli("spend")
            self.assertEqual(r.returncode, 3)
            self.assertTrue(r.stderr.startswith("ERRORE:"), r.stderr)
            self.assertNotIn("Traceback", r.stderr)
