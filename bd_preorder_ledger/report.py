# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Abu Samet Ibna Haque

import json
from .core import mask_phone

def to_dict(rep):
    by_id = {b.booking_id: b for b in rep.bookings}
    return {
        "today": rep.today.isoformat(), "max_advance_pct": rep.max_advance_pct,
        "grace_days": rep.grace_days, "totals": rep.totals,
        "batches": [vars(x) for x in rep.batches],
        "findings": [{**vars(f), "phone_masked": mask_phone(by_id[f.booking_id].phone),
                      "product": by_id[f.booking_id].product,
                      "status": by_id[f.booking_id].status} for f in rep.findings],
    }

def render(rep, fmt="text", lang="en"):
    if fmt == "json":
        return json.dumps(to_dict(rep), ensure_ascii=False, indent=2)
    t = rep.totals
    lines = []
    if fmt == "markdown":
        lines += ["# BD Preorder Ledger report", ""]
    lines += [
        f"Date: {rep.today.isoformat()}  Advance cap: {rep.max_advance_pct:g}%  ETA grace: {rep.grace_days} days",
        f"Bookings: {t['bookings']} (active {t['active']})  Advance collected: Tk {t['advance_collected']:,.0f}",
        f"Refund due: Tk {t['refund_due']:,.0f}  Over-advance excess: Tk {t['over_advance_excess']:,.0f}  "
        f"Balance due (arrived): Tk {t['balance_due_arrived']:,.0f}",
        f"ETA slipped: {t['eta_slipped']}  Duplicate bookings flagged: {t['duplicates']}  Findings: {t['findings']}",
        "", "Batches:"]
    for s in rep.batches:
        moq = f" MOQ {s.moq} fill {s.fill_pct:g}% shortfall {s.shortfall_qty}" if s.moq else ""
        lines.append(f"- {s.batch_id} {s.product}: {s.bookings} bookings, qty {s.qty},{moq} "
                     f"advance Tk {s.advance_collected:,.0f}, refund due Tk {s.refund_due:,.0f}, "
                     f"balance due Tk {s.balance_due:,.0f}, slipped {s.slipped}")
    lines += ["", "Findings (high first):"]
    if not rep.findings:
        lines.append("- none. Ledger is clean at the stated cap/grace settings.")
    by_id = {b.booking_id: b for b in rep.bookings}
    for f in rep.findings:
        b = by_id[f.booking_id]
        lines.append(f"- [{f.severity.upper()}] {f.booking_id} {f.kind} {mask_phone(b.phone)} "
                      f"Tk {f.amount:,.0f} — {f.detail}")
        msg = f.message_bn if lang == "bn" else f.message_en
        if msg:
            lines.append(f"  Draft: {msg}")
    lines += ["", "Note: advance-cap findings use your configured limit (default 10%). "
              "This is an operational check, not legal advice; verify current Digital Commerce "
              "guidelines / escrow status for your shop."]
    return "\n".join(lines)
