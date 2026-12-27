import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mcp_server"))
from database import BillingDB  # noqa: E402


@pytest.fixture
def db(tmp_path):
    database = BillingDB(tmp_path / "test.db")
    database.seed_demo()
    return database


def test_phone_is_masked(db):
    assert db.get_customer(1)["phone"] == "***-***-0101"


def test_partial_payment_reduces_balance(db):
    assert db.record_payment(1, 2000, "ref-1") == 6500
    assert db.account_balance(1) == 6500


@pytest.mark.parametrize("amount", [0, -5, 999999])
def test_invalid_amount_rejected(db, amount):
    with pytest.raises(ValueError):
        db.record_payment(1, amount, "ref-x")
    assert db.account_balance(1) == 8500


def test_duplicate_reference_rejected(db):
    db.record_payment(1, 100, "same")
    with pytest.raises(ValueError, match="Duplicate"):
        db.record_payment(1, 100, "same")


def test_unknown_customer(db):
    with pytest.raises(ValueError, match="not found"):
        db.account_balance(99)


def test_seed_is_idempotent(db):
    db.seed_demo()
    assert len(db.list_invoices(1)) == 1
