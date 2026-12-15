from dataclasses import dataclass
from datetime import date, time

@dataclass
class DoctorSlot:
    id: int = None
    doctor_id: int = None
    slot_date: date = None
    time_slot_id: int = None
    start_time: time = None