from dataclasses import dataclass

@dataclass
class Medicine:
    id: int = None
    name: str = None
    unit: str = None
    price: int = None
    stock: int = None

    def has_enough(self, quantity):
        return self.stock >= quantity