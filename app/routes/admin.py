from flask import Blueprint, flash, redirect, render_template, request
from app.auth import login_required
from app.repositories.appointment_repository import AppointmentRepository
from app.repositories.medicine_repository import MedicineRepository
from app.repositories.user_repository import UserRepository
from app.services.admin_service import AdminService
 
bp = Blueprint("admin", __name__, url_prefix="/admin")
admin_service = AdminService(UserRepository(), MedicineRepository(), AppointmentRepository())
 
@bp.route("/users", methods=["GET", "POST"])
@login_required("admin")
def users():
    if request.method == "POST":
        try:
            admin_service.create_account(request.form)
            flash("Account created")
        except ValueError as error:
            flash(str(error))
        return redirect("/admin/users")
    return render_template("admin/users.html", users=admin_service.list_users(),
                           specialties=admin_service.list_specialties())
 
@bp.route("/medicines", methods=["GET", "POST"])
@login_required("admin")
def medicines():
    if request.method == "POST":
        try:
            admin_service.save_medicine(request.form)
            flash("Medicine saved")
        except ValueError as error:
            flash(str(error))
        return redirect("/admin/medicines")
    return render_template("admin/medicines.html", medicines=admin_service.list_medicines())
 
@bp.get("/statistics")
@login_required("admin")
def statistics():
    return render_template("admin/statistics.html", stats=admin_service.get_statistics())
 