from datetime import timedelta
from types import SimpleNamespace

from app import config


class ReceptionService:
    def __init__(self, appointments, reception, clock):
        self.reception = reception
        self.appointments = appointments
        self.clock = clock

    def _find(self, appointment_id):
        appointment = self.appointments.find_by_id(appointment_id)
        if appointment is None:
            raise ValueError("Appointment not found")
        return appointment

    def get_queue(self):
        pending = self.reception.list_pending()
        for appointment in pending:
            appointment.doctors = self.reception.find_free_doctors(appointment)
        today = self.reception.list_by_date(self.clock.now().date())
        return pending, today, self.list_follow_ups()

    def assign(self, appointment_id, doctor_id):
        appointment = self._find(appointment_id)
        doctor = next((d for d in self.reception.find_free_doctors(appointment)
                       if d.id == doctor_id), None)
        if doctor is None or not doctor.can_treat(appointment):
            raise ValueError("That doctor is no longer free, please choose another")
        appointment.assign(doctor.id)
        self.appointments.save(appointment)

    def reject(self, appointment_id, reason):
        appointment = self._find(appointment_id)
        appointment.reject(reason.strip())
        self.appointments.save(appointment)

    def checkin(self, appointment_id):
        appointment = self._find(appointment_id)
        appointment.check_in(self.clock.now().date())
        self.appointments.save(appointment)

    def mark_no_shows(self, day):
        if day > self.clock.now().date():
            raise ValueError("Cannot process a future date")
        assigned = self.reception.list_assigned_until(day)
        pending = self.reception.list_pending_until(day)
        for appointment in assigned:
            appointment.mark_no_show()
            self.appointments.save(appointment)
        for appointment in pending:
            appointment.reject("Không được xử lý kịp")
            self.appointments.save(appointment)
        return len(assigned) + len(pending)

    def list_follow_ups(self):
        return self.reception.list_needing_follow_up()

    def date_range(self):
        today = self.clock.now().date()
        return (today + timedelta(days=1),
                today + timedelta(days=config.BOOKING_DAYS))

    def get_follow_up_options(self, appointment_id, day):
        appointment = self._find(appointment_id)
        if appointment.status not in ("examined", "completed"):
            raise ValueError("The appointment has not been examined yet")
        slots = []
        if day is not None:
            first, last = self.date_range()
            if not first <= day <= last:
                raise ValueError("Date is outside the allowed range")
            for slot in self.appointments.find_slot_availability(
                    appointment.specialty_id, day):
                if slot["free"] <= 0:
                    continue
                doctors = self.reception.find_free_doctors(SimpleNamespace(
                    specialty_id=appointment.specialty_id,
                    appt_date=day, time_slot_id=slot["id"]))
                if doctors:
                    slots.append({**slot, "doctors": doctors})
        return appointment, slots

    def schedule_follow_up(self, appointment_id, day, slot_id, doctor_id):
        appointment, slots = self.get_follow_up_options(appointment_id, day)
        slot = next((s for s in slots if s["id"] == slot_id), None)
        if slot is None or all(d.id != doctor_id for d in slot["doctors"]):
            raise ValueError("That time or doctor is no longer available")
        if self.appointments.patient_has_booking(
                appointment.patient_id, day, slot_id):
            raise ValueError("The patient already has an appointment at that time")
        if self.reception.has_follow_up(appointment_id):
            raise ValueError("A follow-up already exists for this visit")
        self.appointments.create(
            appointment.create_follow_up(day, slot_id, doctor_id))