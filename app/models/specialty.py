from dataclasses import dataclass

@dataclass
class Specialty:
    id: int = None
    name: str = None
    consultation_fee: int = None