"""SQLite data layer for customer billing. Money is stored as integer cents."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parent.parent / "billing.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE,
    plan TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    period TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents >= 0),
    UNIQUE (customer_id, period)
);
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY,
    invoice_id INTEGER NOT NULL REFERENCES invoices(id),
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    reference TEXT NOT NULL UNIQUE
);
CREATE INDEX IF NOT EXISTS ix_payments_invoice ON payments(invoice_id);
"""


class BillingDB:
    def __init__(self, path=None):
        self.path = str(path or os.environ.get("BILLING_DB") or DEFAULT_DB)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:  # commits on success, rolls back on error
                yield conn
        finally:
            conn.close()

    def add_customer(self, name, phone, plan):
        with self._connect() as c:
            return c.execute(
                "INSERT INTO customers (name, phone, plan) VALUES (?, ?, ?)",
                (name, phone, plan)).lastrowid

    def get_customer(self, customer_id):
        with self._connect() as c:
            row = c.execute("SELECT * FROM customers WHERE id = ?",
                            (customer_id,)).fetchone()
        if row is None:
            raise ValueError(f"Customer {customer_id} not found")
        customer = dict(row)
        customer["phone"] = "***-***-" + customer["phone"][-4:]
        return customer

    def create_invoice(self, customer_id, period, amount_cents):
        with self._connect() as c:
            return c.execute(
                "INSERT INTO invoices (customer_id, period, amount_cents) "
                "VALUES (?, ?, ?)",
                (customer_id, period, amount_cents)).lastrowid

    def list_invoices(self, customer_id):
        self.get_customer(customer_id)
        with self._connect() as c:
            rows = c.execute(
                "SELECT i.id, i.period, i.amount_cents, "
                "i.amount_cents - COALESCE(SUM(p.amount_cents), 0) AS due_cents "
                "FROM invoices i LEFT JOIN payments p ON p.invoice_id = i.id "
                "WHERE i.customer_id = ? GROUP BY i.id ORDER BY i.period",
                (customer_id,)).fetchall()
        return [dict(r) for r in rows]

    def account_balance(self, customer_id):
        return sum(i["due_cents"] for i in self.list_invoices(customer_id))

    def record_payment(self, invoice_id, amount_cents, reference):
        if amount_cents <= 0:
            raise ValueError("Payment must be positive")
        with self._connect() as c:
            c.execute("BEGIN IMMEDIATE")  # block concurrent overpayment
            row = c.execute(
                "SELECT i.amount_cents - COALESCE(SUM(p.amount_cents), 0) AS due "
                "FROM invoices i LEFT JOIN payments p ON p.invoice_id = i.id "
                "WHERE i.id = ? GROUP BY i.id", (invoice_id,)).fetchone()
            if row is None:
                raise ValueError(f"Invoice {invoice_id} not found")
            if c.execute("SELECT 1 FROM payments WHERE reference = ?",
                         (reference,)).fetchone():
                raise ValueError("Duplicate payment reference")
            if amount_cents > row["due"]:
                raise ValueError("Payment exceeds amount due")
            c.execute(
                "INSERT INTO payments (invoice_id, amount_cents, reference) "
                "VALUES (?, ?, ?)", (invoice_id, amount_cents, reference))
            return row["due"] - amount_cents

    def seed_demo(self):
        """Insert synthetic data into an empty database."""
        with self._connect() as c:
            if c.execute("SELECT COUNT(*) FROM customers").fetchone()[0]:
                return
        for name, phone, plan, cents in [
            ("Demo Customer A", "2025550101", "Unlimited", 8500),
            ("Demo Customer B", "2025550102", "Essentials", 6000),
        ]:
            cid = self.add_customer(name, phone, plan)
            self.create_invoice(cid, "2026-12", cents)
