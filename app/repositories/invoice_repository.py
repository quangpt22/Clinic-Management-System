from psycopg.rows import dict_row

from app.db import get_connection
from app.models import Appointment, Invoice, Medicine
from app.repositories.appointment_repository import SELECT


class InvoiceRepository:
    def __init__(self, connect=get_connection):
        self.connect = connect

    def _one(self, sql, params):
        with self.connect() as conn:
            return conn.cursor(row_factory=dict_row).execute(sql, params).fetchone()

    def list_examined(self):
        with self.connect() as conn:
            rows = conn.cursor(row_factory=dict_row).execute(
                SELECT + " WHERE a.status = 'examined'"
                " ORDER BY a.appt_date, t.start_time").fetchall()
        return [Appointment(**row) for row in rows]

    def find_medicine(self, medicine_id):
        row = self._one("SELECT id, name, unit, price, stock FROM medicines "
                        "WHERE id = %s", (medicine_id,))
        return Medicine(**row) if row else None

    def save_dispense(self, items):
        # Một transaction: lỗi ở dòng nào thì rollback tất cả
        with self.connect() as conn:
            for item in items:
                updated = conn.execute("""
                    UPDATE prescription_items SET buy_outside = %s, unit_price = %s
                    WHERE id = %s AND unit_price IS NULL AND buy_outside IS NOT TRUE""",
                    (item.buy_outside, item.unit_price, item.id))
                if updated.rowcount != 1:
                    raise ValueError("This prescription was already dispensed")
                if not item.buy_outside:
                    stock = conn.execute("""
                        UPDATE medicines SET stock = stock - %s
                        WHERE id = %s AND stock >= %s""",
                        (item.quantity, item.medicine_id, item.quantity))
                    if stock.rowcount != 1:
                        raise ValueError("Stock just changed, please dispense again")

    def find_fee(self, specialty_id):
        return self._one("SELECT consultation_fee FROM specialties WHERE id = %s",
                         (specialty_id,))["consultation_fee"]

    def find_invoice(self, appointment_id):
        row = self._one("""
            SELECT id, appointment_id, consultation_fee, total,
                   payment_status, paid_at
            FROM invoices WHERE appointment_id = %s""", (appointment_id,))
        return Invoice(**row) if row else None

    def create_invoice(self, invoice):
        with self.connect() as conn:
            invoice.id = conn.execute("""
                INSERT INTO invoices (appointment_id, consultation_fee, total,
                                      payment_status)
                VALUES (%s, %s, %s, 'unpaid') RETURNING id""",
                (invoice.appointment_id, invoice.consultation_fee,
                 invoice.total)).fetchone()[0]

    def save_payment(self, invoice, appointment):
        with self.connect() as conn:
            paid = conn.execute("""
                UPDATE invoices SET payment_status = %s, paid_at = %s
                WHERE appointment_id = %s AND payment_status <> 'paid'""",
                (invoice.payment_status, invoice.paid_at, invoice.appointment_id))
            done = conn.execute("""
                UPDATE appointments SET status = %s
                WHERE id = %s AND status = 'examined'""",
                (appointment.status, appointment.id))
            if paid.rowcount != 1 or done.rowcount != 1:
                raise ValueError("This invoice was already processed")