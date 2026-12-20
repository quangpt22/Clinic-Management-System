from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row
from app.db import get_connection
from app.models import Medicine
 
class MedicineRepository:
    """SQL for the medicines table and statistics."""
 
    def __init__(self, connect=get_connection):
        self.connect = connect
 
    def list_all(self):
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            rows = cur.execute("SELECT * FROM medicines ORDER BY name").fetchall()
        return [Medicine(**r) for r in rows]
 
    def save_medicine(self, medicine):
        """Insert when medicine.id is empty, otherwise update."""
        m = medicine
        try:
            with self.connect() as conn:
                if m.id is None:
                    m.id = conn.execute(
                        "INSERT INTO medicines (name, unit, price, stock) VALUES (%s, %s, %s, %s) RETURNING id",
                        (m.name, m.unit, m.price, m.stock),
                    ).fetchone()[0]
                else:
                    updated = conn.execute(
                        "UPDATE medicines SET name = %s, unit = %s, price = %s, stock = %s WHERE id = %s",
                        (m.name, m.unit, m.price, m.stock, m.id),
                    ).rowcount
                    if updated == 0:
                        raise ValueError("Medicine not found")
        except UniqueViolation:
            raise ValueError("A medicine with that name already exists")
        return m
 
    def get_statistics(self):
        """{"by_status": {"pending": 3, ...}, "revenue": total of paid invoices}"""
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT status, COUNT(*) FROM appointments GROUP BY status ORDER BY status"
            ).fetchall()
            revenue = conn.execute(
                "SELECT COALESCE(SUM(total), 0) FROM invoices WHERE payment_status = 'paid'"
            ).fetchone()[0]
        return {"by_status": dict(rows), "revenue": revenue}
 