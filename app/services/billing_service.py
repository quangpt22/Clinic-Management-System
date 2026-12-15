class BillingService:
    """Use cases UC18, UC19."""

    def __init__(self, appointments, prescriptions, invoices, clock):
        self.appointments = appointments
        self.prescriptions = prescriptions
        self.invoices = invoices
        self.clock = clock
