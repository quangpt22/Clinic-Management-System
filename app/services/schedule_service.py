from datetime import date, time
 
NOON = time(12, 0)
 
class ScheduleService:
    """Use cases UC12."""
 
    def __init__(self, schedule, clock):
        self.schedule = schedule
        self.clock = clock
 
    def get_schedule(self, doctor_id):
        """All working hours (for the checkboxes) and the doctor's own free hours from today."""
        today = self.clock.now().date()
        return self.schedule.list_time_slots(), self.schedule.list_by_doctor(doctor_id, today)
 
    def declare(self, doctor_id, slot_date, time_slot_ids, period=None):
        """Add free hours for one day. Returns how many new hours were added."""
        try:
            slot_date = date.fromisoformat(slot_date or "")
        except ValueError:
            raise ValueError("Please choose a valid date")
        if slot_date < self.clock.now().date():
            raise ValueError("Cannot declare free time for a past day")
 
        all_slots = self.schedule.list_time_slots()
        if period == "morning":
            chosen = [s.id for s in all_slots if s.start_time < NOON]
        elif period == "afternoon":
            chosen = [s.id for s in all_slots if s.start_time >= NOON]
        else:
            valid_ids = {s.id for s in all_slots}
            try:
                chosen = [int(x) for x in time_slot_ids]
            except ValueError:
                raise ValueError("Invalid time slot")
            if any(x not in valid_ids for x in chosen):
                raise ValueError("Invalid time slot")
        if not chosen:
            raise ValueError("Please choose at least one hour")
 
        added = 0
        for time_slot_id in chosen:
            if self.schedule.add_slot(doctor_id, slot_date, time_slot_id):
                added += 1 # already declared hours are skipped
        return added
 
    def remove(self, doctor_id, slot_id):
        slot = self.schedule.find_slot(slot_id)
        if slot is None or slot.doctor_id != doctor_id:
            raise ValueError("Free hour not found") # only your own hours
        if self.schedule.has_patient(slot_id):
            raise ValueError("You already have a patient at this time, it cannot be removed")
        if not self.schedule.has_enough_doctors_without(slot_id):
            raise ValueError("A booking still needs this hour, it cannot be removed")
        self.schedule.delete_slot(slot_id)
 