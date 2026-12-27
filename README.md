# Telecom Customer Billing (sample)

Demo billing service with an MCP server, a Claude Code test hook and two review skills.
Uses synthetic data only. Not affiliated with or endorsed by T-Mobile.

## Setup
    python3 -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    pytest
    claude                           # approve the "billing" MCP server

Start `claude` from the activated environment. On Windows, change `python3` to `python`
in `.mcp.json` and `.claude/settings.json`.

## MCP tools
`get_customer`, `list_invoices`, `account_balance`, `record_payment` (amounts in cents).

The server has no authentication; do not connect it to real customer data.

## Upload to GitHub
Create an empty private repository on GitHub, then:

    git init
    git add .
    git commit -m "Initial billing project"
    git branch -M main
    git remote add origin https://github.com/YOUR_USER/YOUR_REPO.git
    git push -u origin main
