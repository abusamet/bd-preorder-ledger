# CSV fields

## bookings.csv
`booking_id,batch_id,customer_name,phone,product,variant,qty,unit_price,delivery_charge,advance_paid,advance_method,booked_date,promised_eta,status,refund_paid,escrow,notes`

- `phone`: BD mobile in 01…, +880…, 880…, or Bangla digits; normalized before duplicate checks.
- `status`: booked | confirmed | shipped_from_supplier | arrived | dispatched | delivered | cancelled | refunded.
- `escrow`: `yes` only when the advance genuinely sits in an approved escrow arrangement; escrow bookings skip the advance-cap finding.
- Amounts are taka. Bangla digits and commas are accepted.

## batches.csv (optional)
`batch_id,product,moq,supplier_eta,status` — MOQ drives batch fill/shortfall.
