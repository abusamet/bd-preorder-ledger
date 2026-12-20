<p align="center"><img src="assets/banner.svg" alt="bd-preorder-ledger banner" width="100%"></p>

<h1 align="center">bd-preorder-ledger</h1>
<p align="center"><strong>Advance, batch and ETA guard for Bangladesh F-commerce pre-orders — offline, from one CSV.</strong></p>

<p align="center">
<img src="https://img.shields.io/badge/license-MIT-green" alt="License MIT">
<img src="https://img.shields.io/badge/CI-GitHub%20Actions-blue" alt="CI">
<img src="https://img.shields.io/badge/version-0.1.0-orange" alt="Version 0.1.0">
<img src="https://img.shields.io/badge/python-3.9%2B-blue" alt="Python 3.9+">
<img src="https://img.shields.io/badge/PRs-welcome-brightgreen" alt="PRs Welcome">
</p>

## Why this exists

Bangladeshi pre-order sellers collect a booking advance, order from a supplier, and wait. Three quiet failures hurt them: collecting more advance than their stated limit (Bangladesh's Digital Commerce guidelines cap advance at 10% when a seller cannot hand goods to a courier within 48 hours of full payment, unless an approved escrow is used — verify the current rule for your shop), promising an ETA that silently slips, and losing track of refunds and balances across Messenger, WhatsApp, and a spreadsheet. This tool audits your own bookings CSV and flags exactly those, with a ready-to-send Bangla/English draft for each customer. It is an operational check, not legal advice.

## Key features

- **Advance-cap check** — flags advance above your configured cap (default 10% of total), with the excess taka; escrow-marked bookings are exempt.
- **Refund due** — cancelled bookings where advance minus refund paid is still owed.
- **ETA slips** — promised date passed beyond a grace window, with advance at risk; long slips escalate to high severity.
- **Balance due on arrival** — arrived/dispatched bookings with the exact amount to collect.
- **Duplicate bookings** — same normalized phone + product + batch, across `01…`, `+880…`, and Bangla-digit spellings.
- **Advance missing / invalid phone / overpaid-total** checks before you confirm or dispatch.
- **Batch MOQ fill** — quantity, fill %, and shortfall per import batch before you pay a supplier.
- **EN/BN customer drafts** for delay, arrival, refund, over-advance correction, and duplicate checks. Phone numbers are masked in reports.
- Text, JSON, and Markdown output; `--strict` exits 2 on high-severity findings for automation.
- Zero dependencies, fully offline. Your customer data never leaves your machine.

## Architecture

<p align="center"><img src="assets/architecture.svg" alt="Architecture diagram" width="100%"></p>

Bookings CSV → normalize (BD phone, Bangla digits, amounts) → deterministic audit rules → batch summaries → report with masked phones and EN/BN drafts.

<p align="center"><img src="assets/preview.svg" alt="Terminal preview" width="100%"></p>

## Quick start

```bash
git clone https://github.com/abusamet/bd-preorder-ledger.git
cd bd-preorder-ledger
python -m bd_preorder_ledger audit examples/bookings.csv --batches examples/batches.csv --today 2026-12-21
```

Expected headline output on the fictional sample:

```text
Bookings: 8 (active 7)  Advance collected: Tk 6,708
Refund due: Tk 460  Over-advance excess: Tk 1,172  Balance due (arrived): Tk 4,140
ETA slipped: 1  Duplicate bookings flagged: 2  Findings: 7
```

More:

```bash
python -m bd_preorder_ledger audit examples/bookings.csv --today 2026-12-21 --lang bn --format markdown
python -m bd_preorder_ledger audit examples/bookings.csv --today 2026-12-21 --format json
python -m bd_preorder_ledger audit bookings.csv --max-advance-pct 10 --grace-days 3 --strict
python -m pytest -q
```

Your CSV needs the columns in [docs/fields.md](docs/fields.md). Sample data in `examples/` is entirely fictional.

## Agentic prompts & automation

- [prompts/system_agent.md](prompts/system_agent.md) — system prompt for an agent that runs the audit before answering money questions and never sends without seller approval.
- [prompts/automation_workflow.md](prompts/automation_workflow.md) — daily sweep: strict mode, HIGH findings first, weekly MOQ review.
- [prompts/customer_messages.md](prompts/customer_messages.md) — booking, delay, arrival, and refund message playbook.

## Honest limitations

- It audits the CSV you give it; it cannot see Messenger/WhatsApp, bKash/Nagad statements, or supplier tracking. Pair it with your payment records.
- The 10% default reflects the guideline summary sellers commonly cite; rules and escrow arrangements change — set `--max-advance-pct` to your verified policy. Not legal advice.
- Duplicate detection is phone+product+batch only; a customer using two numbers will not be merged.
- No PyPI package yet — run from the cloned repo. No hosted service, no telemetry.

## Roadmap

- Supplier payment milestones per batch (deposit/balance vs collected advance).
- ETA history: original vs revised promise per booking.
- Optional export of dispatch-ready arrived bookings.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Keep it offline, dependency-free, and tested; fictional sample data only.

## License

MIT — Copyright (c) 2026 Abu Samet Ibna Haque. See [LICENSE](LICENSE).
