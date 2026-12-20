# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Abu Samet Ibna Haque

from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional

@dataclass
class Booking:
    booking_id: str; batch_id: str; customer_name: str; phone_raw: str; phone: str
    product: str; variant: str; qty: int; unit_price: float; delivery_charge: float
    advance_paid: float; advance_method: str; booked_date: Optional[date]
    promised_eta: Optional[date]; status: str; refund_paid: float; escrow: bool; notes: str
    @property
    def total(self): return round(self.qty * self.unit_price + self.delivery_charge, 2)
    @property
    def balance_due(self): return round(max(self.total - self.advance_paid, 0.0), 2)
    @property
    def active(self): return self.status not in ("cancelled", "refunded", "delivered")

@dataclass
class Batch:
    batch_id: str; product: str; moq: int; supplier_eta: Optional[date]; status: str

@dataclass
class Finding:
    booking_id: str; kind: str; severity: str; amount: float; detail: str; message_en: str; message_bn: str

@dataclass
class BatchSummary:
    batch_id: str; product: str; bookings: int; qty: int; moq: int; fill_pct: float
    shortfall_qty: int; advance_collected: float; refund_due: float; balance_due: float; slipped: int

@dataclass
class Report:
    today: date; max_advance_pct: float; grace_days: int
    bookings: List[Booking]; findings: List[Finding]; batches: List[BatchSummary]
    totals: dict = field(default_factory=dict)
