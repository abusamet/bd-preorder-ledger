# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Abu Samet Ibna Haque

from datetime import date
from bd_preorder_ledger.core import audit, normalize_phone, parse_batches, parse_bookings
from bd_preorder_ledger.report import render, to_dict

HEADER = "booking_id,batch_id,customer_name,phone,product,variant,qty,unit_price,delivery_charge,advance_paid,advance_method,booked_date,promised_eta,status,refund_paid,escrow,notes\n"
def run(rows, batches="", **kw):
    kw.setdefault("today", date(2026, 12, 21))
    return audit(parse_bookings(HEADER + rows), parse_batches(batches), **kw)
def kinds(rep): return [f.kind for f in rep.findings]

def test_phone_local(): assert normalize_phone("01700000001") == "01700000001"
def test_phone_plus880(): assert normalize_phone("+880 1700-000001") == "01700000001"
def test_phone_880(): assert normalize_phone("8801700000001") == "01700000001"
def test_phone_bangla_digits(): assert normalize_phone("০১৭০০০০০০০১") == "01700000001"
def test_phone_invalid(): assert normalize_phone("12345") == ""
def test_phone_bad_prefix(): assert normalize_phone("01200000001") == ""

def test_clean_booking_no_findings():
    rep = run("P1,B1,A,01700000001,Bag,,1,3200,80,328,bKash,2026-12-01,2026-12-25,confirmed,0,no,\n")
    assert rep.findings == []
def test_over_advance():
    rep = run("P1,B1,A,01700000001,Bag,,1,3200,80,1500,bKash,2026-12-01,2026-12-25,confirmed,0,no,\n")
    f = [x for x in rep.findings if x.kind == "over_advance"][0]
    assert f.amount == 1172.0 and f.severity == "high"
def test_escrow_exempts_over_advance():
    rep = run("P1,B1,A,01700000001,Bag,,1,3200,0,1600,escrow,2026-12-01,2026-12-25,confirmed,0,yes,\n")
    assert "over_advance" not in kinds(rep)
def test_custom_cap():
    rep = run("P1,B1,A,01700000001,Bag,,1,1000,0,200,bKash,2026-12-01,2026-12-25,confirmed,0,no,\n", max_advance_pct=25)
    assert "over_advance" not in kinds(rep)
def test_refund_due_partial():
    rep = run("P1,B1,A,01700000001,Bag,,1,3200,80,328,bKash,2026-12-01,2026-12-25,cancelled,100,no,\n")
    f = [x for x in rep.findings if x.kind == "refund_due"][0]; assert f.amount == 228.0
def test_refund_paid_no_finding():
    rep = run("P1,B1,A,01700000001,Bag,,1,3200,80,328,bKash,2026-12-01,2026-12-25,cancelled,328,no,\n")
    assert "refund_due" not in kinds(rep)
def test_eta_slipped_after_grace():
    rep = run("P1,B1,A,01700000001,Bag,,1,3200,80,328,bKash,2026-11-01,2026-12-10,confirmed,0,no,\n")
    assert "eta_slipped" in kinds(rep)
def test_eta_within_grace():
    rep = run("P1,B1,A,01700000001,Bag,,1,3200,80,328,bKash,2026-12-01,2026-12-19,confirmed,0,no,\n")
    assert "eta_slipped" not in kinds(rep)
def test_arrived_balance_due():
    rep = run("P1,B1,A,01700000001,Shoes,,1,4500,100,460,bKash,2026-11-01,2026-12-15,arrived,0,no,\n")
    f = [x for x in rep.findings if x.kind == "balance_due"][0]; assert f.amount == 4140.0
def test_advance_missing_confirmed():
    rep = run("P1,B1,A,01700000001,Shoes,,1,4500,100,0,,2026-12-01,2026-12-28,confirmed,0,no,\n")
    assert "advance_missing" in kinds(rep)
def test_booked_no_advance_not_flagged():
    rep = run("P1,B1,A,01700000001,Shoes,,1,4500,100,0,,2026-12-01,2026-12-28,booked,0,no,\n")
    assert "advance_missing" not in kinds(rep)
def test_duplicate_same_phone_product():
    rep = run("P1,B1,A,01700000001,Bag,,1,3200,80,328,bKash,2026-12-01,2026-12-25,confirmed,0,no,\n"
              "P2,B1,A,+8801700000001,Bag,,1,3200,80,328,bKash,2026-12-02,2026-12-25,booked,0,no,\n")
    assert kinds(rep).count("duplicate") == 2
def test_duplicate_cancelled_ignored():
    rep = run("P1,B1,A,01700000001,Bag,,1,3200,80,328,bKash,2026-12-01,2026-12-25,confirmed,0,no,\n"
              "P2,B1,A,01700000001,Bag,,1,3200,80,328,bKash,2026-12-02,2026-12-25,cancelled,328,no,\n")
    assert "duplicate" not in kinds(rep)
def test_invalid_phone_flagged():
    rep = run("P1,B1,A,123,Bag,,1,3200,80,328,bKash,2026-12-01,2026-12-25,confirmed,0,no,\n")
    assert "invalid_phone" in kinds(rep)
def test_overpaid_total():
    rep = run("P1,B1,A,01700000001,Bag,,1,1000,0,1500,bKash,2026-12-01,2026-12-25,confirmed,0,yes,\n")
    assert "overpaid_total" in kinds(rep)
def test_batch_moq_fill():
    rep = run("P1,B1,A,01700000001,Bag,,3,3200,80,984,bKash,2026-12-01,2026-12-25,confirmed,0,no,\n",
              batches="batch_id,product,moq,supplier_eta,status\nB1,Bag,10,2026-12-20,open\n")
    s = rep.batches[0]; assert s.qty == 3 and s.fill_pct == 30.0 and s.shortfall_qty == 7
def test_totals():
    rep = run("P1,B1,A,01700000001,Bag,,1,3200,80,328,bKash,2026-12-01,2026-12-25,cancelled,0,no,\n")
    assert rep.totals["refund_due"] == 328.0 and rep.totals["bookings"] == 1
def test_messages_en_bn():
    rep = run("P1,B1,Sample A,01700000001,Bag,,1,3200,80,328,bKash,2026-11-01,2026-12-01,confirmed,0,no,\n")
    f = rep.findings[0]; assert "P1" in f.message_en and "P1" in f.message_bn
def test_render_masks_phone():
    rep = run("P1,B1,A,01700000001,Bag,,1,3200,80,1500,bKash,2026-12-01,2026-12-25,confirmed,0,no,\n")
    out = render(rep); assert "01700000001" not in out and "*******0001" in out
def test_json_dict():
    rep = run("P1,B1,A,01700000001,Bag,,1,3200,80,328,bKash,2026-12-01,2026-12-25,confirmed,0,no,\n")
    d = to_dict(rep); assert d["totals"]["bookings"] == 1
def test_bangla_digit_amounts():
    rep = run("P1,B1,A,01700000001,Bag,,১,৩২০০,৮০,৩২৮,bKash,2026-12-01,2026-12-25,confirmed,0,no,\n")
    assert rep.bookings[0].total == 3280.0
def test_high_first_sorting():
    rep = run("P1,B1,A,01700000001,Shoes,,1,4500,100,460,bKash,2026-11-01,2026-12-15,arrived,0,no,\n"
              "P2,B1,B,01800000002,Bag,,1,3200,80,328,bKash,2026-12-01,2026-12-25,cancelled,0,no,\n")
    assert rep.findings[0].severity == "high"
