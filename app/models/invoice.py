from dataclasses import dataclass
from datetime import datetime

@dataclass
class Invoice:
    id: int = None
    appointment_id: int = None
    consultation_fee: int = None
    total: int = None
    payment_status: str = "unpaid"
    paid_at: datetime = None

    def calculate_total(self, items):
        self.total = self.consultation_fee + sum(item.subtotal() for item in items)
        return self.total

    def pay(self, now):
        if self.payment_status == "paid":
            raise ValueError("This invoice has already been paid")
        self.payment_status = "paid"
        self.paid_at = now