"""Self-contained exercise of transaction errors, recovery and contention."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase

from transaction import Invoice, Ledger, LostReply, Refusal, decode_csv, encode_csv, sample


class TransferTests(TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.path = Path(scratch.name)
        self.store = Ledger(self.path)
        self.batch = sample()
        self.payload = encode_csv(self.batch)

    def post(self, token="x", tick=0, batch=None, raw=None, **kw):
        if batch is None:
            batch = self.batch
        return self.store.submit(batch, encode_csv(batch) if raw is None else raw, token, tick, **kw)

    def refused(self, reason, **kwargs):
        before = self.store.snapshot()
        with self.assertRaisesRegex(Refusal, "^" + reason + "$"):
            self.post(**kwargs)
        self.assertEqual(self.store.snapshot(), before)

    def test_preserve_tenant_number_and_text(self):
        self.assertEqual(len({item.invoice_id for item in self.batch}), 10)
        self.assertEqual(len({item.key for item in self.batch}), 20)
        self.assertEqual(decode_csv(self.payload), self.batch)
        self.assertIn(b'"North, west"', self.payload)
        self.assertIn(b'"first\nsecond"', self.payload)
        self.assertIn(b'"A ""quoted"" value"', self.payload)
        self.assertEqual(self.post()["total_minor"], 200210)
        self.assertEqual(Ledger(self.path).snapshot()["lines"],
                         sorted((*r.fields(), "x") for r in self.batch))

    def test_boundary_counts(self):
        self.refused("empty-batch", batch=())
        self.refused("above-capacity", batch=sample(51))
        self.assertEqual(self.post(batch=sample(50))["rows"], 50)

    def test_transfer_contract(self):
        self.refused("wrong-direction-or-operation", route=("ledger-3", "book-2", "post"))
        self.refused("wrong-direction-or-operation", route=("book-2", "ledger-3", "read"))
        for value in (None, 1, False, "true"):
            self.refused("permission-required", permitted=value)
        for token in ("", None, " bad", "a"*65):
            self.refused("invalid-token", token=token)
        for tick in (True, -1, "1", 3.1):
            self.refused("invalid-clock", tick=tick)

    def test_loss_and_duplicate_identity(self):
        for originals in (None, 1, iter(self.batch), self.batch + self.batch):
            with self.assertRaisesRegex(Refusal, "source-mismatch"):
                self.store.submit(originals, self.payload, "invalid", 0)
        self.refused("source-mismatch", raw=self.payload.replace(b"00001", b"1", 1))
        self.refused("source-mismatch", raw=self.payload.replace(b"10001", b"10002", 1))
        self.refused("source-mismatch", raw=encode_csv(self.batch[::-1]))
        self.refused("duplicate-in-batch", raw=self.payload.replace(b"south", b"north"))
        self.refused("invalid-identity", raw=self.payload.replace(b"00001", b""))

    def test_reject_malformed_transport(self):
        for reason, raw in [("invalid-csv", self.payload+b"\xff"), ("invalid-csv", self.payload+b'"'),
                            ("invalid-size", b"z"*131073), ("invalid-size", b""),
                            ("wrong-columns", self.payload.replace(b"tenant", b"user")),
                            ("wrong-column-count", self.payload.replace(b'"North, west"', b"North, west")),
                            ("noncanonical-csv", self.payload.replace(b"\r\n", b"\n"))]:
            self.refused(reason, raw=raw)
        for amount in (b"-1", b"0", b"1.00", b"01", b"1000000000001", b"1e3"):
            self.refused("invalid-amount", raw=self.payload.replace(b"10001", amount))
        with self.assertRaises(Refusal):
            Invoice("a", "1", True, "")

    def test_crash_then_restart(self):
        with self.assertRaises(InterruptedError):
            self.post(fault="interrupt")
        self.store = Ledger(self.path)
        self.assertEqual(self.store.snapshot(), dict(receipts=[], lines=[]))
        self.assertEqual(self.post()["state"], "committed")

    def test_reply_loss_and_replay_boundary(self):
        with self.assertRaises(LostReply):
            self.post(tick=21, fault="lost-reply")
        self.store = Ledger(self.path)
        snapshot = self.store.snapshot()
        self.assertEqual(self.post(tick=80)["state"], "replayed")
        self.refused("clock-reversed", tick=79)
        self.refused("reconcile-before-retry", tick=81)
        self.refused("reconcile-before-retry", tick=141)
        self.assertEqual(self.store.snapshot()["lines"], snapshot["lines"])

    def test_interrupted_replay_retains_original_receipt(self):
        self.post(tick=4)
        before = self.store.snapshot()
        with self.assertRaises(InterruptedError):
            self.post(tick=12, fault="interrupt")
        self.assertEqual(Ledger(self.path).snapshot(), before)
        self.assertEqual(self.post(tick=15)["state"], "replayed")

    def test_body_conflict_new_token_and_partial_overlap(self):
        self.post()
        changed = (replace(self.batch[0], amount_minor=1), *self.batch[1:])
        self.refused("key-body-conflict", batch=changed)
        self.refused("already-recorded", token="new")
        extra = Invoice("north", "later", 1, "")
        self.refused("already-recorded", token="overlap", batch=(extra, self.batch[-1]))
        self.assertEqual(self.post(token="fresh", batch=(extra,))["rows"], 1)

    def test_missing_ledger_row_invalidates_cached_success(self):
        self.post()
        with self.store.connection() as conn:
            conn.execute("DELETE FROM invoices WHERE tenant='north' AND invoice_id='00001'")
        self.refused("incomplete-ledger", tick=1)

    def test_corrupt_receipt_times_cannot_extend_replay(self):
        self.post()
        for start, last in ((1000, 0), (-1, 0), (0, "none")):
            with self.store.connection() as conn:
                conn.execute("UPDATE receipts SET committed=?,last_seen=?", (start, last))
            self.refused("invalid-receipt-times", tick=70)

    def test_concurrent_duplicate_has_only_one_effect(self):
        clients = Barrier(2, timeout=5)

        def attempt(_):
            clients.wait()
            return self.post()["state"]

        with ThreadPoolExecutor(2) as pool:
            results = sorted(pool.map(attempt, (1, 2)))
        self.assertEqual(results, ["committed", "replayed"])
        snapshot = self.store.snapshot()
        self.assertEqual(len(snapshot["lines"]), 20)
        self.assertEqual(len(snapshot["receipts"]), 1)
