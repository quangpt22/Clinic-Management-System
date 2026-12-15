from app.db import get_connection

class MedicineRepository:
    """SQL for the medicines table and statistics."""

    def __init__(self, connect=get_connection):
        self.connect = connect
