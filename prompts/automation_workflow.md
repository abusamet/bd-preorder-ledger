# Automation workflow — daily preorder sweep

1. Export bookings to `bookings.csv` (and `batches.csv` if you track MOQ).
2. Run: `python -m bd_preorder_ledger audit bookings.csv --batches batches.csv --lang bn --strict`
3. If exit code is 2, handle HIGH findings first: refunds due, over-advance excess, invalid phones, long ETA slips.
4. Send only seller-approved drafts. Log sent date beside the booking; never auto-send.
5. Weekly: review batch fill vs MOQ before paying a supplier; do not order a batch that is far below MOQ without a seller decision.
6. On arrival: switch status to `arrived`, re-run, and use balance-due drafts for dispatch confirmation.
7. Keep the CSV private. Back it up like cash records — it contains customer phone numbers.
