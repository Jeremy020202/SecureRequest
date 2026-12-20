"""Operaciones de solicitudes y comprobación de salud."""
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy import select, update

from .forms import DecisionForm, RequestForm
from .models import ChangeRequest, db, now
from .security import audit, limit_write, log_event, login_required, requires_role, visible_request

bp = Blueprint("web", __name__)


@bp.get("/")
def index():
    return redirect(url_for("web.dashboard" if g.user else "auth.login"))


@bp.get("/health")
def health():
    # Verifica la conectividad sin revelar información de configuración.
    db.session.execute(select(1))
    return {"status": "ok"}


@bp.get("/requests")
@login_required
def dashboard():
    query = select(ChangeRequest)
    if g.user.role != "admin":
        query = query.where(ChangeRequest.owner_id == g.user.id)
    status = request.args.get("status", "")
    if status and status not in {"pending", "approved", "rejected"}:
        abort(400)
    if status:
        query = query.where(ChangeRequest.status == status)
    page = request.args.get("page", 1, type=int)
    if page < 1 or page > 1000:
        abort(400)
    pagination = db.paginate(query.order_by(ChangeRequest.id.desc()), page=page, per_page=15)
    return render_template("dashboard.html", pagination=pagination, status=status)


@bp.route("/requests/new", methods=["GET", "POST"])
@requires_role("employee")
def create_request():
    form = RequestForm()
    if request.method == "POST":
        limit_write()
        if not form.validate_on_submit():
            return render_template("request_form.html", form=form, editing=False), 400
        item = ChangeRequest(owner_id=g.user.id, title=form.title.data,
                             system=form.system.data, description=form.description.data)
        db.session.add(item)
        db.session.flush()
        audit("request_created", g.user.id, item.id)
        db.session.commit()
        log_event("request_created", g.user.id, item.id)
        flash("Solicitud creada correctamente.")
        return redirect(url_for("web.detail", request_id=item.id))
    return render_template("request_form.html", form=form, editing=False)


@bp.get("/requests/<int:request_id>")
@login_required
def detail(request_id):
    item = visible_request(request_id)
    return render_template("detail.html", item=item, form=DecisionForm())


@bp.route("/requests/<int:request_id>/edit", methods=["GET", "POST"])
@requires_role("employee")
def edit_request(request_id):
    item = visible_request(request_id)
    if item.status != "pending":
        abort(409)
    form = RequestForm(obj=item)
    if request.method == "POST":
        limit_write()
        if not form.validate_on_submit():
            return render_template("request_form.html", form=form, editing=True), 400
        # Condición de estado y propietario repetida en la escritura para evitar carreras.
        result = db.session.execute(update(ChangeRequest).where(
            ChangeRequest.id == request_id, ChangeRequest.owner_id == g.user.id,
            ChangeRequest.status == "pending"
        ).values(title=form.title.data, system=form.system.data,
                 description=form.description.data, updated_at=now()))
        if result.rowcount != 1:
            db.session.rollback()
            abort(409)
        audit("request_updated", g.user.id, request_id)
        db.session.commit()
        log_event("request_updated", g.user.id, request_id)
        flash("Solicitud actualizada.")
        return redirect(url_for("web.detail", request_id=request_id))
    return render_template("request_form.html", form=form, editing=True)


@bp.post("/requests/<int:request_id>/decision")
@requires_role("admin")
def decide(request_id):
    item = visible_request(request_id)
    if item.status != "pending":
        abort(409)
    limit_write()
    form = DecisionForm()
    if not form.validate_on_submit():
        return render_template("detail.html", item=item, form=form), 400
    result = db.session.execute(update(ChangeRequest).where(
        ChangeRequest.id == request_id, ChangeRequest.status == "pending"
    ).values(status=form.decision.data, reviewer_id=g.user.id,
             observation=form.observation.data, reviewed_at=now(), updated_at=now()))
    if result.rowcount != 1:
        db.session.rollback()
        abort(409)
    event = "request_approved" if form.decision.data == "approved" else "request_rejected"
    audit(event, g.user.id, request_id)
    db.session.commit()
    log_event(event, g.user.id, request_id)
    flash("Decisión registrada.")
    return redirect(url_for("web.detail", request_id=request_id))
