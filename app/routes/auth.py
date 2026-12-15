from flask import Blueprint, flash, redirect, render_template, request, session
from app.auth import HOME_URLS
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService

bp = Blueprint("auth", __name__)
auth_service = AuthService(UserRepository())

@bp.get("/")
def home():
    return redirect(HOME_URLS.get(session.get("role"), "/login"))

@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            auth_service.register_patient(request.form)
        except ValueError as error:
            flash(str(error))
            # Show the form again, so the template can refill it from request.form
            return render_template("auth/register.html")
        flash("Account created, please log in")
        return redirect("/login")
    return render_template("auth/register.html")

@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            user = auth_service.authenticate(
                request.form.get("username", ""), request.form.get("password", "")
            )
        except ValueError as error:
            flash(str(error))
            return redirect("/login")
        session.clear()
        session["user_id"] = user.id
        session["role"] = user.role
        session["full_name"] = user.full_name
        return redirect(HOME_URLS[user.role])
    return render_template("auth/login.html")

@bp.get("/logout")
def logout():
    session.clear()
    return redirect("/login")