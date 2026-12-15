from dataclasses import dataclass, field
from datetime import date

@dataclass
class Prescription:
    id: int = None
    appointment_id: int = None
    issued_date: date = None
    advice: str = None
    items: list = field(default_factory=list) # PrescriptionItem objects