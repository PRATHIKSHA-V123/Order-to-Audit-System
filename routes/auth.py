from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from database.db import get_connection

auth_bp = Blueprint("auth", __name__)


def login_required(view):
    """Put this above a page to allow only logged-in users."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles):
    """Only the listed roles can open the page, e.g. @role_required("admin")."""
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
        username = request.form["username"].strip().lower()
        password = request.form["password"]
        role = request.form.get("role", "")
        remember = request.form.get("remember") == "1"

        conn = get_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE lower(username) = ? AND active = 1", (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            if role != user["role"]:
                flash("This email ID does not belong to the selected role", "error")
                return render_template("login.html")
            session.clear()
            session["user_id"] = user["id"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]
            session.permanent = remember      # ticked: stay signed in for 31 days
            return redirect(url_for("dashboard"))

        flash("Wrong email ID or password", "error")
    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))