from datetime import date

from flask import Blueprint, flash, redirect, render_template, request

from app import clock
from app.auth import login_required
from app.repositories.appointment_repository import AppointmentRepository
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.prescription_repository import PrescriptionRepository
from app.repositories.reception_repository import ReceptionRepository
from app.services.billing_service import BillingService
from app.services.reception_service import ReceptionService

bp = Blueprint("reception", __name__)
reception_service = ReceptionService(
    AppointmentRepository(), ReceptionRepository(), clock)
billing_service = BillingService(
    AppointmentRepository(), PrescriptionRepository(), InvoiceRepository(), clock)

QUEUE = "/reception/queue"
BILLING = "/reception/billing"


def run(action, success, target):
    try:
        action()
        flash(success)
    except ValueError as error:
        flash(str(error))
    return redirect(target)


def form_id():
    return int(request.form["appointment_id"])


@bp.get(QUEUE)
@login_required("receptionist")
def queue():
    pending, today, follow_ups = reception_service.get_queue()
    return render_template("reception/queue.html", pending=pending,
                           today=today, follow_ups=follow_ups)


@bp.post("/reception/assign")
@login_required("receptionist")
def assign():
    return run(lambda: reception_service.assign(
        form_id(), int(request.form["doctor_id"])), "Doctor assigned", QUEUE)


@bp.post("/reception/reject")
@login_required("receptionist")
def reject():
    return run(lambda: reception_service.reject(
        form_id(), request.form["reason"]), "Appointment rejected", QUEUE)


@bp.post("/reception/checkin")
@login_required("receptionist")
def checkin():
    return run(lambda: reception_service.checkin(form_id()),
               "Patient checked in", QUEUE)


@bp.route("/reception/follow-up/<int:id>", methods=["GET", "POST"])
@login_required("receptionist")
def follow_up(id):
    if request.method == "POST":
        return run(lambda: reception_service.schedule_follow_up(
            id, date.fromisoformat(request.form["date"]),
            int(request.form["time_slot_id"]),
            int(request.form["doctor_id"])), "Follow-up scheduled", QUEUE)
    selected = request.args.get("date")
    try:
        appointment, slots = reception_service.get_follow_up_options(
            id, date.fromisoformat(selected) if selected else None)
    except ValueError as error:
        flash(str(error))
        return redirect(QUEUE)
    min_date, max_date = reception_service.date_range()
    return render_template("reception/follow_up.html", appointment=appointment,
                           slots=slots, selected_date=selected,
                           min_date=min_date, max_date=max_date)


@bp.get(BILLING)
@login_required("receptionist")
def billing():
    return render_template("reception/billing.html",
                           appointments=billing_service.list_examined())


@bp.route("/reception/dispense/<int:id>", methods=["GET", "POST"])
@login_required("receptionist")
def dispense(id):
    if request.method == "POST":
        ids = {int(x) for x in request.form.getlist("buy_outside")}
        return run(lambda: billing_service.dispense(id, ids),
                   "Medicines dispensed", f"/reception/invoice/{id}")
    try:
        appointment, items = billing_service.get_items(id)
    except ValueError as error:
        flash(str(error))
        return redirect(BILLING)
    return render_template("reception/dispense.html",
                           appointment=appointment, items=items)


@bp.get("/reception/invoice/<int:id>")
@login_required("receptionist")
def invoice(id):
    try:
        appointment, items, bill = billing_service.get_invoice(id)
    except ValueError as error:
        flash(str(error))
        return redirect(BILLING)
    return render_template("reception/invoice.html", appointment=appointment,
                           items=items, invoice=bill)


@bp.post("/reception/pay")
@login_required("receptionist")
def pay():
    return run(lambda: billing_service.pay(form_id()),
               "Payment recorded", BILLING)