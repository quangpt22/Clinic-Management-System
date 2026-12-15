from datetime import date, datetime, timedelta
from app import config
from app.models import Appointment

class AppointmentService:
    """Use cases UC05, UC06, UC17."""

    def __init__(self, appointments, prescriptions, clock):
        self.appointments = appointments
        self.prescriptions = prescriptions
        self.clock = clock

    def list_specialties(self):
        return self.appointments.list_specialties()

    def get_available_slots(self, specialty_id, appt_date):
        """Slots of that day that still have a free place and have not started yet."""
        now = self.clock.now()
        self._check_date(appt_date, now)
        slots = self.appointments.find_slot_availability(specialty_id, appt_date)
        return [
            slot for slot in slots
            if slot["free"] > 0 and datetime.combine(appt_date, slot["start_time"]) > now
        ]

    def book(self, patient_id, form):
        specialty_id = self._to_int(form.get("specialty_id"), "Please choose a specialty")
        slot_id = self._to_int(form.get("time_slot_id"), "Please choose a time")
        appt_date = self._to_date(form.get("appt_date"))
        symptoms = form.get("symptoms", "").strip()
        if not symptoms:
            raise ValueError("Please describe your symptoms")
        if len(symptoms) > 1000:
            raise ValueError("Symptoms are too long (max 1000 characters)")
        self._check_slot(specialty_id, appt_date, slot_id)
        if self.appointments.patient_has_booking(patient_id, appt_date, slot_id):
            raise ValueError("You already have an appointment at that time")
        appointment = Appointment(
            patient_id=patient_id,
            specialty_id=specialty_id,
            appt_date=appt_date,
            time_slot_id=slot_id,
            symptoms=symptoms,
        )
        return self.appointments.create(appointment)

    def list_for_patient(self, patient_id):
        return self.appointments.list_by_patient(patient_id)

    def get_appointment(self, patient_id, appointment_id):
        return self._own(patient_id, appointment_id)

    def cancel(self, patient_id, appointment_id):
        appointment = self._own(patient_id, appointment_id)
        appointment.cancel(self.clock.now())
        self.appointments.save(appointment)

    def reschedule(self, patient_id, appointment_id, form):
        appointment = self._own(patient_id, appointment_id)
        new_date = self._to_date(form.get("appt_date"))
        new_slot_id = self._to_int(form.get("time_slot_id"), "Please choose a time")
        if (new_date, new_slot_id) == (appointment.appt_date, appointment.time_slot_id):
            raise ValueError("Please choose a different time")
        slot = self._check_slot(appointment.specialty_id, new_date, new_slot_id)
        if self.appointments.patient_has_booking(appointment.patient_id, new_date, new_slot_id, appointment.id):
            raise ValueError("You already have an appointment at that time")
        appointment.reschedule(new_date, new_slot_id, slot["start_time"], self.clock.now())
        self.appointments.save(appointment)

    def get_results(self, patient_id, appointment_id):
        """The appointment with its prescription (advice and items) filled in."""
        appointment = self._own(patient_id, appointment_id)
        if appointment.status not in ("examined", "completed"):
            raise ValueError("Results are not available yet")
        prescription = self.prescriptions.find_by_appointment(appointment.id)
        if prescription:
            appointment.advice = prescription.advice
            appointment.items = prescription.items
        return appointment

    def _own(self, patient_id, appointment_id):
        """Load an appointment, only if it belongs to this patient."""
        appointment = self.appointments.find_by_id(appointment_id)
        if appointment is None or appointment.patient_id != patient_id:
            raise ValueError("Appointment not found")
        return appointment

    def _check_slot(self, specialty_id, appt_date, slot_id):
        """Return the free slot (id, start_time, free) or raise if it cannot be booked."""
        for slot in self.get_available_slots(specialty_id, appt_date):
            if slot["id"] == slot_id:
                return slot
        raise ValueError("That time is not available, please choose another")

    def _check_date(self, appt_date, now):
        last_day = now.date() + timedelta(days=config.BOOKING_DAYS)
        if appt_date < now.date() or appt_date > last_day:
            raise ValueError(f"Please choose a date within the next {config.BOOKING_DAYS} days")

    @staticmethod
    def _to_int(value, message):
        try:
            return int(value)
        except (TypeError, ValueError):
            raise ValueError(message)

    @staticmethod
    def _to_date(value):
        try:
            return date.fromisoformat(value or "")
        except ValueError:
            raise ValueError("Please choose a valid date")