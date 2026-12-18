# tests/test_registers.py
import json
import unittest
from datetime import datetime, timedelta, timezone
from tests.helpers import TempWorld
from visconti_engine import registers
from visconti_engine.errors import DataError, UsageError

class Registers(unittest.TestCase):
    def test_append_then_read(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            a = registers.append(w.project, "spend", {"amount": "0.80", "note": "è"})
            b = registers.append(w.project, "spend", {"amount": "1"})
            self.assertEqual((a["seq"], b["seq"]), (1, 2))
            self.assertEqual([r["amount"] for r in registers.read(w.project, "spend")], ["0.80", "1"])
            self.assertIn("ts", a)

    def test_missing_register_reads_empty(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            self.assertEqual(registers.read(w.project, "jobs"), [])

    def test_unknown_register(self):
        with TempWorld() as w:
            with self.assertRaises(UsageError):
                registers.read(w.project, "altro")

    def test_truncated_last_line_is_data_error(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            registers.append(w.project, "spend", {"amount": "1"})
            f = w.project / "registro" / "spend.jsonl"
            f.write_text(f.read_text(encoding="utf-8") + '{"amount": "2', encoding="utf-8")
            with self.assertRaises(DataError) as ctx:
                registers.read(w.project, "spend")
            self.assertIn("spend.jsonl", str(ctx.exception))
            self.assertIn("riga 2", str(ctx.exception))

    def test_append_refuses_a_damaged_register(self):
        with TempWorld() as w:
            w.cli("new-project", str(w.project), "--name", "Prova")
            (w.project / "registro").mkdir(exist_ok=True)
            (w.project / "registro" / "spend.jsonl").write_text("{rotto\n", encoding="utf-8")
            with self.assertRaises(DataError):
                registers.append(w.project, "spend", {"amount": "1"})


class RegistersDecisions(unittest.TestCase):
    """Le scelte sui registri che il codice fissa."""

    def test_registers_are_exactly_three(self):
        self.assertEqual(registers.REGISTERS, ("approvals", "spend", "jobs"))

    def test_unknown_register_is_named_with_the_allowed_ones(self):
        with TempWorld() as w:   # la cartella non è nemmeno un progetto: il nome si controlla per primo
            for call in (lambda: registers.read(w.project, "altro"),
                         lambda: registers.append(w.project, "altro", {"amount": "1"})):
                with self.assertRaises(UsageError) as ctx:
                    call()
                for word in ("altro", "approvals", "spend", "jobs"):
                    self.assertIn(word, str(ctx.exception))
            self.assertEqual(list(w.project.iterdir()), [])

    def test_ts_is_utc_to_the_second(self):
        with TempWorld() as w:
            rome = datetime(2026, 12, 17, 10, 30, 0, 999, tzinfo=timezone(timedelta(hours=1)))
            naive = datetime(2026, 12, 17, 9, 30, 0)
            a = registers.append(w.project, "jobs", {}, now=rome)
            b = registers.append(w.project, "jobs", {}, now=naive)
            c = registers.append(w.project, "jobs", {})
            self.assertEqual(a["ts"], "2026-12-17T09:30:00+00:00")
            self.assertEqual(b["ts"], "2026-12-17T09:30:00+00:00")
            self.assertRegex(c["ts"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00$")

    def test_seq_and_ts_are_the_engines(self):
        with TempWorld() as w:
            given = {"seq": 99, "ts": "ieri", "amount": "1"}
            written = registers.append(w.project, "spend", given,
                                       now=datetime(2026, 12, 17, 9, 30, tzinfo=timezone.utc))
            self.assertEqual(written, {"seq": 1, "ts": "2026-12-17T09:30:00+00:00", "amount": "1"})
            self.assertEqual(given, {"seq": 99, "ts": "ieri", "amount": "1"})
            self.assertEqual(registers.read(w.project, "spend"), [written])

    def test_append_creates_the_folder_but_not_the_project(self):
        with TempWorld() as w:
            registers.append(w.project, "approvals", {"path": "a.md"})
            self.assertTrue((w.project / "registro" / "approvals.jsonl").is_file())
            with self.assertRaises(OSError):
                registers.append(w.project / "non c'è", "approvals", {"path": "a.md"})
            self.assertFalse((w.project / "non c'è").exists())

    def test_file_is_utf8_one_json_line_per_record(self):
        with TempWorld() as w:
            registers.append(w.project, "spend", {"note": "è\u2028qui"})
            registers.append(w.project, "spend", {"note": "due\nrighe"})
            raw = (w.project / "registro" / "spend.jsonl").read_bytes()
            self.assertIn("è".encode("utf-8"), raw)
            self.assertNotIn(b"\r", raw)
            lines = raw.decode("utf-8").split("\n")
            self.assertEqual((len(lines), lines[-1]), (3, ""))
            self.assertEqual([json.loads(line)["seq"] for line in lines[:-1]], [1, 2])
            self.assertEqual([r["note"] for r in registers.read(w.project, "spend")], ["è\u2028qui", "due\nrighe"])

    def test_blank_lines_are_skipped_and_still_counted(self):
        with TempWorld() as w:
            folder = w.project / "registro"
            folder.mkdir()
            (folder / "jobs.jsonl").write_bytes(b'{"seq": 1}\r\n\r\n   \n{"seq": 2}\n\n')
            self.assertEqual(registers.read(w.project, "jobs"), [{"seq": 1}, {"seq": 2}])
            self.assertEqual(registers.append(w.project, "jobs", {})["seq"], 3)
            (folder / "jobs.jsonl").write_bytes(b'{"seq": 1}\n\n{rotto\n')
            with self.assertRaises(DataError) as ctx:
                registers.read(w.project, "jobs")
            self.assertIn("riga 3", str(ctx.exception))

    def test_a_line_that_is_not_an_object_is_damaged(self):
        with TempWorld() as w:
            folder = w.project / "registro"
            folder.mkdir()
            for damaged in (b'{"seq": 1}\n[1, 2]\n', b'{"seq": 1}\n"testo"\n', b'{"seq": 1}\n\xff\xfe\n'):
                (folder / "approvals.jsonl").write_bytes(damaged)
                with self.assertRaises(DataError) as ctx:
                    registers.read(w.project, "approvals")
                self.assertIn("approvals.jsonl", str(ctx.exception))
                self.assertIn("riga 2", str(ctx.exception))
                self.assertNotIn("\n", str(ctx.exception))

    def test_append_refuses_a_last_record_without_seq(self):
        with TempWorld() as w:
            folder = w.project / "registro"
            folder.mkdir()
            for last in (b'{"amount": "1"}\n', b'{"seq": "7"}\n', b'{"seq": true}\n'):
                (folder / "spend.jsonl").write_bytes(b'{"seq": 1}\n' + last)
                with self.assertRaises(DataError) as ctx:
                    registers.append(w.project, "spend", {"amount": "2"})
                self.assertIn("riga 2", str(ctx.exception))
                self.assertEqual((folder / "spend.jsonl").read_bytes(), b'{"seq": 1}\n' + last)

    def test_append_after_a_line_without_newline_starts_a_new_line(self):
        with TempWorld() as w:   # la scrittura si è fermata un attimo prima dell'a capo
            folder = w.project / "registro"
            folder.mkdir()
            (folder / "spend.jsonl").write_bytes(b'{"seq": 1, "amount": "1"}')
            registers.append(w.project, "spend", {"amount": "2"})
            self.assertEqual([r["seq"] for r in registers.read(w.project, "spend")], [1, 2])
