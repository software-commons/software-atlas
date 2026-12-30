"""Private transfer rehearsal. There is no connection to a live accounting system."""
import csv
from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
import io
from pathlib import Path
import re
import sqlite3

HEADER = ("tenant", "invoice_id", "amount_minor", "comment")
MAX_COUNT = 50
MAX_BYTES = 128 * 1024
RETENTION = 60
ROUTE = ("book-2", "ledger-3", "post")


class Refusal(ValueError):
    """An explicit condition of this demonstration failed."""


class LostReply(TimeoutError):
    """Test interruption after the transaction became durable."""


def require(condition, reason):
    if not condition:
        raise Refusal(reason)


def opaque(value):
    return type(value) is str and re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value)


@dataclass(frozen=True)
class Invoice:
    tenant: str
    invoice_id: str
    amount_minor: int
    comment: str

    def __post_init__(self):
        require(opaque(self.tenant) and opaque(self.invoice_id), "invalid-identity")
        require(type(self.amount_minor) is int and 0 < self.amount_minor <= 10**12, "invalid-amount")
        require(type(self.comment) is str and len(self.comment) <= 200 and
                all(c == "\n" or c.isprintable() for c in self.comment), "invalid-comment")

    @property
    def key(self):
        return self.tenant, self.invoice_id

    def fields(self):
        return (*self.key, self.amount_minor, self.comment)


def sample(count=20):
    """Deliberately repeat each local number across tenants."""
    require(type(count) is int and 1 <= count <= MAX_COUNT + 1, "sample-size")
    notes = ('North, west', 'A "quoted" value', 'first\nsecond', 'café', '')
    return tuple(Invoice(("north", "south")[i % 2], f"{i // 2 + 1:05d}",
                         10001 + i, notes[i % len(notes)]) for i in range(count))


def encode_csv(invoices):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\r\n")
    writer.writerow(HEADER)
    writer.writerows(row.fields() for row in invoices)
    return stream.getvalue().encode("utf-8")


def decode_csv(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "invalid-size")
    items = []
    keys = set()
    try:
        reader = csv.reader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True)
        require(tuple(next(reader, ())) == HEADER, "wrong-columns")
        for row in reader:
            require(len(items) < MAX_COUNT, "above-capacity")
            require(len(row) == 4, "wrong-column-count")
            tenant, identifier, amount, comment = row
            require(re.fullmatch("[1-9][0-9]{0,12}", amount), "invalid-amount")
            item = Invoice(tenant, identifier, int(amount), comment)
            require(item.key not in keys, "duplicate-in-batch")
            keys.add(item.key)
            items.append(item)
    except (UnicodeError, csv.Error) as exc:
        raise Refusal("invalid-csv") from exc
    require(items, "empty-batch")
    require(encode_csv(items) == raw, "noncanonical-csv")
    return tuple(items)


class Ledger:
    """A batch and all its rows share a single durable SQLite transaction."""

    def __init__(self, folder: Path):
        self.db = folder / "demo.sqlite3"
        with self.connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS receipts(
                    token TEXT PRIMARY KEY NOT NULL, body TEXT NOT NULL,
                    committed INTEGER NOT NULL, last_seen INTEGER NOT NULL,
                    size INTEGER NOT NULL, total INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS invoices(
                    tenant TEXT NOT NULL, invoice_id TEXT NOT NULL,
                    amount_minor INTEGER NOT NULL, comment TEXT NOT NULL,
                    token TEXT NOT NULL REFERENCES receipts(token),
                    PRIMARY KEY(tenant, invoice_id)
                );
            """)

    def connection(self):
        conn = sqlite3.connect(self.db, isolation_level=None, timeout=5)
        conn.execute("PRAGMA foreign_keys=ON")
        return closing(conn)

    def snapshot(self):
        with self.connection() as conn:
            conn.execute("BEGIN")
            receipts = conn.execute("SELECT token,body,committed,last_seen,size,total FROM receipts "
                                    "ORDER BY token").fetchall()
            lines = conn.execute("SELECT tenant,invoice_id,amount_minor,comment,token FROM invoices "
                                 "ORDER BY tenant,invoice_id").fetchall()
        return dict(receipts=receipts, lines=lines)

    def submit(self, originals, wire, token, tick, *, route=ROUTE, permitted=True, fault=None):
        require(route == ROUTE, "wrong-direction-or-operation")
        require(permitted is True, "permission-required")
        require(opaque(token), "invalid-token")
        require(type(tick) is int and 0 <= tick <= 10**12, "invalid-clock")
        require(fault in (None, "interrupt", "lost-reply"), "unknown-fault")
        lines = decode_csv(wire)
        require(type(originals) in (list, tuple) and len(originals) == len(lines)
                and all(type(row) is Invoice for row in originals) and tuple(originals) == lines,
                "source-mismatch")
        body = sha256(wire).hexdigest()
        total = sum(row.amount_minor for row in lines)
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                prior = conn.execute("SELECT body, committed, last_seen, size, total FROM receipts "
                                     "WHERE token=?", (token,)).fetchone()
                if prior is not None:
                    previous, first, last, size, paid = prior
                    require(type(first) is int and type(last) is int and 0 <= first <= last <= 10**12,
                            "invalid-receipt-times")
                    require(tick >= last, "clock-reversed")
                    require(body == previous, "key-body-conflict")
                    require(tick - first < RETENTION, "reconcile-before-retry")
                    stored = conn.execute("SELECT tenant,invoice_id,amount_minor,comment FROM invoices "
                                          "WHERE token=? ORDER BY tenant,invoice_id", (token,)).fetchall()
                    require((size, paid) == (len(lines), total) and
                            stored == sorted(row.fields() for row in lines), "incomplete-ledger")
                    conn.execute("UPDATE receipts SET last_seen=? WHERE token=?", (tick, token))
                    if fault == "interrupt":
                        raise InterruptedError("before-commit")
                    state = "replayed"
                else:
                    conn.execute("INSERT INTO receipts VALUES(?,?,?,?,?,?)",
                                 (token, body, tick, tick, len(lines), total))
                    for index, row in enumerate(lines):
                        conn.execute("INSERT INTO invoices VALUES(?,?,?,?,?)", (*row.fields(), token))
                        if index == 0 and fault == "interrupt":
                            raise InterruptedError("before-commit")
                    state = "committed"
                conn.commit()
            except sqlite3.IntegrityError as exc:
                conn.rollback()
                raise Refusal("already-recorded") from exc
            except BaseException:
                conn.rollback()
                raise
        if fault == "lost-reply":
            raise LostReply("after-commit")
        return dict(state=state, rows=len(lines), total_minor=total, token=token, sha256=body)
