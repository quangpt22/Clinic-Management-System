from app.db import get_connection

class InvoiceRepository:
    """SQL for dispensing, invoices and payments."""

    def __init__(self, connect=get_connection):
        self.connect = connect
