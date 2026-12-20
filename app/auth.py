"""Rutas de inicio y cierre de sesión."""
from flask import Blueprint, abort, current_app, g, redirect, render_template, request, url_for
from sqlalchemy import select

from .forms import LoginForm
from .models import User, db
from .security import (allow_login, audit, end_session, hash_password, login_required,
                       log_event, password_hasher, start_session, verify_password)

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user is not None:
        return redirect(url_for("web.dashboard"))
    form = LoginForm()
    if request.method == "POST":
        username = (request.form.get("username") or "").strip().lower()[:40]
        if not allow_login(username):
            audit("login_rate_limited")
            db.session.commit()
            log_event("login_rate_limited")
            abort(429)
        if form.validate_on_submit():
            user = db.session.scalar(select(User).where(User.username == form.username.data))
            encoded = user.password_hash if user else current_app.config["DUMMY_PASSWORD_HASH"]
            valid = verify_password(encoded, form.password.data)
            if user is not None and valid:
                if password_hasher.check_needs_rehash(encoded):
                    user.password_hash = hash_password(form.password.data)
                start_session(user)
                return redirect(url_for("web.dashboard"))
        audit("login_failed")
        db.session.commit()
        log_event("login_failed")
        return render_template("login.html", form=form, login_error=True), 401
    return render_template("login.html", form=form, login_error=False)


@bp.post("/logout")
@login_required
def logout():
    end_session()
    return redirect(url_for("auth.login"))
