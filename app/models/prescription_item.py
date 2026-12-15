from dataclasses import dataclass

@dataclass
class PrescriptionItem:
    id: int = None
    prescription_id: int = None
    medicine_id: int = None
    quantity: int = None
    dosage: str = None
    buy_outside: bool = False
    unit_price: int = None # filled when the medicine is dispensed

    # Only for display. The repository fills them with a JOIN.
    medicine_name: str = None
    stock: int = None

    def is_processed(self):
        return self.buy_outside or self.unit_price is not None

    def dispense(self, price):
        if self.is_processed():
            raise ValueError("This medicine has already been processed")
        self.unit_price = price

    def mark_buy_outside(self):
        if self.is_processed():
            raise ValueError("This medicine has already been processed")
        self.buy_outside = True

    def subtotal(self):
        if self.buy_outside or self.unit_price is None:
            return 0
        return self.unit_price * self.quantity