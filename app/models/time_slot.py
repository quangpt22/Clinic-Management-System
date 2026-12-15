from dataclasses import dataclass
from datetime import time

@dataclass
class TimeSlot:
    id: int = None
    start_time: time = None
    end_time: time = None
    active: bool = True