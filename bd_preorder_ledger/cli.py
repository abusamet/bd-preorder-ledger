# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Abu Samet Ibna Haque

import argparse, sys
from datetime import date
from .core import audit, parse_batches, parse_bookings
from .report import render

def main(argv=None):
    p = argparse.ArgumentParser(prog="bd-preorder-ledger",
        description="Audit Bangladesh F-commerce pre-order advances, batches, ETAs and refunds from CSV.")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("audit", help="audit a bookings CSV")
    a.add_argument("bookings", help="bookings CSV path, or - for stdin")
    a.add_argument("--batches", help="optional batches CSV (batch_id,product,moq,supplier_eta,status)")
    a.add_argument("--today", help="YYYY-MM-DD (default: today)")
    a.add_argument("--max-advance-pct", type=float, default=10.0,
                   help="advance cap as %% of total (default 10; set your shop policy)")
    a.add_argument("--grace-days", type=int, default=3)
    a.add_argument("--lang", choices=["en", "bn"], default="en")
    a.add_argument("--format", choices=["text", "json", "markdown"], default="text")
    a.add_argument("--strict", action="store_true", help="exit 2 if any high-severity finding")
    args = p.parse_args(argv)
    text = sys.stdin.read() if args.bookings == "-" else open(args.bookings, encoding="utf-8-sig").read()
    batches = parse_batches(open(args.batches, encoding="utf-8-sig").read()) if args.batches else []
    today = date.fromisoformat(args.today) if args.today else None
    rep = audit(parse_bookings(text), batches, today=today,
                max_advance_pct=args.max_advance_pct, grace_days=args.grace_days)
    print(render(rep, fmt=args.format, lang=args.lang))
    if args.strict and any(f.severity == "high" for f in rep.findings):
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
