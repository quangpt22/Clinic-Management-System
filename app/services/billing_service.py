from app.models.invoice import Invoice


class BillingService:
    def __init__(self, appointments, prescriptions, invoices, clock):
        self.invoices = invoices
        self.appointments = appointments
        self.prescriptions = prescriptions
        self.clock = clock

    def list_examined(self):
        return self.invoices.list_examined()

    def get_items(self, appointment_id):
        appointment = self.appointments.find_by_id(appointment_id)
        if appointment is None or appointment.status not in ("examined", "completed"):
            raise ValueError("This appointment is not ready for billing")
        prescription = self.prescriptions.find_by_appointment(appointment_id)
        return appointment, prescription.items if prescription else []

    def dispense(self, appointment_id, buy_outside_ids):
        appointment, items = self.get_items(appointment_id)
        if appointment.status != "examined" or any(i.is_processed() for i in items):
            raise ValueError("Medicines were already dispensed or the bill is paid")
        for item in items:
            medicine = self.invoices.find_medicine(item.medicine_id)
            if item.id in buy_outside_ids or not medicine.has_enough(item.quantity):
                item.mark_buy_outside()
            else:
                item.dispense(medicine.price)
        self.invoices.save_dispense(items)

    def get_invoice(self, appointment_id):
        appointment, items = self.get_items(appointment_id)
        if not all(i.is_processed() for i in items):
            raise ValueError("Dispense the medicines before creating the invoice")
        invoice = self.invoices.find_invoice(appointment_id)
        if invoice is None:
            invoice = Invoice(
                id=None, appointment_id=appointment_id,
                consultation_fee=self.invoices.find_fee(appointment.specialty_id),
                total=0, payment_status="unpaid", paid_at=None)
            invoice.calculate_total(items)
            self.invoices.create_invoice(invoice)
        return appointment, items, invoice

    def pay(self, appointment_id):
        appointment, _, invoice = self.get_invoice(appointment_id)
        invoice.pay(self.clock.now())
        appointment.complete()
        self.invoices.save_payment(invoice, appointment)