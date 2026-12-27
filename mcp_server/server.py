"""MCP server exposing billing operations over stdio."""
from mcp.server.fastmcp import FastMCP

from database import BillingDB

mcp = FastMCP("billing")
db = BillingDB()


@mcp.tool()
def get_customer(customer_id: int) -> dict:
    """Get a customer's profile (phone number is masked)."""
    return db.get_customer(customer_id)


@mcp.tool()
def list_invoices(customer_id: int) -> list[dict]:
    """List a customer's invoices with amounts due, in cents."""
    return db.list_invoices(customer_id)


@mcp.tool()
def account_balance(customer_id: int) -> int:
    """Total amount a customer owes, in cents."""
    return db.account_balance(customer_id)


@mcp.tool()
def record_payment(invoice_id: int, amount_cents: int, reference: str) -> int:
    """Record a payment and return the invoice's remaining due, in cents."""
    return db.record_payment(invoice_id, amount_cents, reference)


if __name__ == "__main__":
    db.seed_demo()
    mcp.run()
