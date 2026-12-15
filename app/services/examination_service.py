class ExaminationService:
    """Use cases UC14, UC15."""

    def __init__(self, appointments, prescriptions, medicines, clock):
        self.appointments = appointments
        self.prescriptions = prescriptions
        self.medicines = medicines
        self.clock = clock
