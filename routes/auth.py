
from functools import wraps

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, flash
)

from werkzeug.security import check_password_hash
from database.db import get_connection

auth_bp = Blueprint("auth", __name__)


def login_required(view):
    """Allow only logged-in users to access the page."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles):
    """Allow only users with the specified roles."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("auth.login"))

            if session.get("role") not in roles:
                return "You are not allowed to open this page", 403

            return view(*args, **kwargs)
        return wrapped
    return decorator


@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        selected_role = request.form.get("role", "").strip().lower()
        remember = request.form.get("remember") == "1"

        valid_roles = {
            "salesman",
            "admin",
            "production",
            "accountant",
            "owner"
        }

        if selected_role not in valid_roles:
            flash("Please select a valid role.", "error")
            return render_template("login.html")

        conn = get_connection()

        try:
            user = conn.execute(
                """
                SELECT * FROM users
                WHERE lower(username) = ?
                AND active = 1
                """,
                (username,)
            ).fetchone()
        finally:
            conn.close()

        if (
            user
            and check_password_hash(user["password_hash"], password)
            and user["role"] == selected_role
        ):

            session.clear()

            session["user_id"] = user["id"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]

            session.permanent = remember

            return redirect(url_for("dashboard"))

        flash(
            "Invalid email ID, password, or selected role.",
            "error"
        )

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
