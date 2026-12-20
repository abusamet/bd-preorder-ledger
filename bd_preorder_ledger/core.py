# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Abu Samet Ibna Haque

import csv, io, re
from collections import Counter, defaultdict
from datetime import date, timedelta
from .models import Batch, BatchSummary, Booking, Finding, Report

BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
ACTIVE_ETA = ("booked", "confirmed", "shipped_from_supplier")
ARRIVED = ("arrived", "dispatched")
STATUSES = ACTIVE_ETA + ARRIVED + ("delivered", "cancelled", "refunded")

def _num(v, default=0.0):
    s = str(v or "").strip().translate(BN_DIGITS).replace(",", "").replace("Tk", "").replace("tk", "").strip()
    if not s: return default
    try: return float(s)
    except ValueError: return default

def _date(v):
    s = str(v or "").strip().translate(BN_DIGITS)
    if not s: return None
    try: return date.fromisoformat(s[:10])
    except ValueError: return None

def normalize_phone(raw):
    """Normalize a Bangladeshi mobile to 01XXXXXXXXX, or return '' if not plausible."""
    s = str(raw or "").translate(BN_DIGITS)
    d = re.sub(r"\D", "", s)
    if d.startswith("880"): d = "0" + d[3:]
    elif d.startswith("88") and len(d) == 13: d = "0" + d[2:]
    if re.fullmatch(r"01[3-9]\d{8}", d): return d
    return ""

def mask_phone(phone):
    return ("*******" + phone[-4:]) if len(phone) == 11 else "(invalid)"

def parse_bookings(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    out = []
    for i, r in enumerate(rows, 1):
        g = lambda k: str(r.get(k) or "").strip()
        status = g("status").lower().replace(" ", "_") or "booked"
        if status not in STATUSES: status = "booked"
        out.append(Booking(
            booking_id=g("booking_id") or f"B{i}", batch_id=g("batch_id") or "-",
            customer_name=g("customer_name"), phone_raw=g("phone"), phone=normalize_phone(g("phone")),
            product=g("product"), variant=g("variant"), qty=max(int(_num(g("qty"), 1)), 0),
            unit_price=_num(g("unit_price")), delivery_charge=_num(g("delivery_charge")),
            advance_paid=_num(g("advance_paid")), advance_method=g("advance_method"),
            booked_date=_date(g("booked_date")), promised_eta=_date(g("promised_eta")),
            status=status, refund_paid=_num(g("refund_paid")),
            escrow=g("escrow").lower() in ("yes", "y", "true", "1"), notes=g("notes")))
    return out

def parse_batches(text):
    if not text or not text.strip(): return []
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        g = lambda k: str(r.get(k) or "").strip()
        if g("batch_id"):
            out.append(Batch(g("batch_id"), g("product"), int(_num(g("moq"))),
                             _date(g("supplier_eta")), g("status").lower() or "open"))
    return out

def _msgs(b, kind, amount, extra=""):
    name = b.customer_name or "Customer"
    if kind == "over_advance":
        return (f"Hello {name}, for booking {b.booking_id} ({b.product}) we collected Tk {b.advance_paid:,.0f} advance, "
                f"which is above our stated advance limit. Tk {amount:,.0f} will be adjusted/refunded — please confirm your preferred method.",
                f"আসসালামু আলাইকুম {name}, বুকিং {b.booking_id} ({b.product})-এ আমরা Tk {b.advance_paid:,.0f} অগ্রিম নিয়েছি, যা আমাদের ঘোষিত সীমার বেশি। "
                f"Tk {amount:,.0f} সমন্বয়/ফেরত দেওয়া হবে — অনুগ্রহ করে আপনার পছন্দের মাধ্যম জানান।")
    if kind == "refund_due":
        return (f"Hello {name}, booking {b.booking_id} ({b.product}) is cancelled. Your refund of Tk {amount:,.0f} is due; please confirm the number/method to receive it.",
                f"আসসালামু আলাইকুম {name}, বুকিং {b.booking_id} ({b.product}) বাতিল হয়েছে। আপনার Tk {amount:,.0f} ফেরত পাওনা আছে; কোন নম্বর/মাধ্যমে নেবেন জানান।")
    if kind == "eta_slipped":
        return (f"Hello {name}, update on booking {b.booking_id} ({b.product}): it is delayed beyond the promised date ({extra}). "
                f"We will confirm the new date shortly; if you prefer, you may cancel for a full advance refund.",
                f"আসসালামু আলাইকুম {name}, বুকিং {b.booking_id} ({b.product})-এর আপডেট: প্রতিশ্রুত তারিখের ({extra}) চেয়ে দেরি হচ্ছে। "
                f"নতুন তারিখ শীঘ্রই জানাব; চাইলে বাতিল করে সম্পূর্ণ অগ্রিম ফেরত নিতে পারবেন।")
    if kind == "balance_due":
        return (f"Hello {name}, your pre-order {b.booking_id} ({b.product}) has arrived. Balance due on delivery: Tk {amount:,.0f}. Please confirm your delivery address.",
                f"আসসালামু আলাইকুম {name}, আপনার প্রি-অর্ডার {b.booking_id} ({b.product}) এসে গেছে। ডেলিভারির সময় বাকি Tk {amount:,.0f}। অনুগ্রহ করে ডেলিভারির ঠিকানা নিশ্চিত করুন।")
    if kind == "duplicate":
        return (f"Hello {name}, we see two active bookings for {b.product} ({extra}). Is this one order or two? Please confirm so we do not book twice.",
                f"আসসালামু আলাইকুম {name}, {b.product}-এর জন্য দুটি সক্রিয় বুকিং দেখছি ({extra})। এটি একটি অর্ডার নাকি দুটি? অনুগ্রহ করে নিশ্চিত করুন।")
    if kind == "advance_missing":
        return (f"Hello {name}, to confirm pre-order {b.booking_id} ({b.product}) please pay the booking advance of Tk {amount:,.0f} and share the transaction ID.",
                f"আসসালামু আলাইকুম {name}, প্রি-অর্ডার {b.booking_id} ({b.product}) নিশ্চিত করতে অনুগ্রহ করে Tk {amount:,.0f} বুকিং অগ্রিম পাঠিয়ে ট্রান্সাকশন আইডি জানান।")
    return ("", "")

def audit(bookings, batches=None, today=None, max_advance_pct=10.0, grace_days=3):
    today = today or date.today()
    batches = batches or []
    findings = []
    def add(b, kind, sev, amount, detail, extra=""):
        en, bn = _msgs(b, kind, amount, extra)
        findings.append(Finding(b.booking_id, kind, sev, round(amount, 2), detail, en, bn))
    # duplicates: same phone + same batch/product, both active
    groups = defaultdict(list)
    for b in bookings:
        if b.active and b.phone:
            groups[(b.phone, b.batch_id, b.product.lower())].append(b)
    dup_ids = {}
    for key, grp in groups.items():
        if len(grp) > 1:
            ids = ", ".join(x.booking_id for x in grp)
            for x in grp: dup_ids[x.booking_id] = ids
    for b in bookings:
        cap = round(b.total * max_advance_pct / 100.0, 2)
        if not b.phone and b.active:
            findings.append(Finding(b.booking_id, "invalid_phone", "high", 0.0,
                f"phone {b.phone_raw!r} is not a valid BD mobile; cannot confirm or refund safely", "", ""))
        if b.active and not b.escrow and b.advance_paid > cap + 0.5:
            add(b, "over_advance", "high", b.advance_paid - cap,
                f"advance Tk {b.advance_paid:,.0f} exceeds {max_advance_pct:g}% cap Tk {cap:,.0f} of total Tk {b.total:,.0f} (escrow not marked)")
        if b.status in ("confirmed", "shipped_from_supplier") and b.advance_paid <= 0 and cap > 0:
            add(b, "advance_missing", "medium", cap,
                f"status {b.status} but no advance collected; expected booking advance up to Tk {cap:,.0f}")
        if b.status == "cancelled" and b.advance_paid > b.refund_paid + 0.5:
            add(b, "refund_due", "high", b.advance_paid - b.refund_paid,
                f"cancelled; advance Tk {b.advance_paid:,.0f}, refunded Tk {b.refund_paid:,.0f}")
        if b.status in ACTIVE_ETA and b.promised_eta and today > b.promised_eta + timedelta(days=grace_days):
            days = (today - b.promised_eta).days
            add(b, "eta_slipped", "high" if days > 14 else "medium", b.advance_paid,
                f"promised {b.promised_eta.isoformat()}, {days} days past (grace {grace_days}); advance at risk Tk {b.advance_paid:,.0f}",
                extra=b.promised_eta.isoformat())
        if b.status in ARRIVED and b.balance_due > 0:
            add(b, "balance_due", "medium", b.balance_due,
                f"arrived/dispatched; collect balance Tk {b.balance_due:,.0f} (total Tk {b.total:,.0f} - advance Tk {b.advance_paid:,.0f})")
        if b.advance_paid > b.total + 0.5 and b.active:
            findings.append(Finding(b.booking_id, "overpaid_total", "high",
                round(b.advance_paid - b.total, 2),
                f"advance Tk {b.advance_paid:,.0f} exceeds full total Tk {b.total:,.0f}", "", ""))
        if b.booking_id in dup_ids:
            add(b, "duplicate", "medium", 0.0,
                f"same phone/product active bookings: {dup_ids[b.booking_id]}", extra=dup_ids[b.booking_id])
    # batch summaries
    batch_meta = {x.batch_id: x for x in batches}
    by_batch = defaultdict(list)
    for b in bookings: by_batch[b.batch_id].append(b)
    summaries = []
    for bid in sorted(set(list(by_batch) + list(batch_meta))):
        grp = by_batch.get(bid, [])
        meta = batch_meta.get(bid)
        qty = sum(x.qty for x in grp if x.active or x.status == "delivered")
        moq = meta.moq if meta else 0
        summaries.append(BatchSummary(
            batch_id=bid, product=(meta.product if meta else (grp[0].product if grp else "")),
            bookings=len(grp), qty=qty, moq=moq,
            fill_pct=round(100.0 * qty / moq, 1) if moq else 0.0,
            shortfall_qty=max(moq - qty, 0) if moq else 0,
            advance_collected=round(sum(x.advance_paid for x in grp if x.status != "refunded"), 2),
            refund_due=round(sum(max(x.advance_paid - x.refund_paid, 0) for x in grp if x.status == "cancelled"), 2),
            balance_due=round(sum(x.balance_due for x in grp if x.status in ARRIVED), 2),
            slipped=sum(1 for f in findings if f.kind == "eta_slipped" and
                        any(x.booking_id == f.booking_id for x in grp))))
    kinds = Counter(f.kind for f in findings)
    totals = {
        "bookings": len(bookings),
        "active": sum(1 for b in bookings if b.active),
        "advance_collected": round(sum(b.advance_paid for b in bookings if b.status != "refunded"), 2),
        "refund_due": round(sum(f.amount for f in findings if f.kind == "refund_due"), 2),
        "over_advance_excess": round(sum(f.amount for f in findings if f.kind == "over_advance"), 2),
        "balance_due_arrived": round(sum(f.amount for f in findings if f.kind == "balance_due"), 2),
        "eta_slipped": kinds.get("eta_slipped", 0),
        "duplicates": kinds.get("duplicate", 0),
        "findings": len(findings),
        "by_kind": dict(sorted(kinds.items())),
    }
    order = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda f: (order.get(f.severity, 3), f.kind, f.booking_id))
    return Report(today, max_advance_pct, grace_days, bookings, findings, summaries, totals)
