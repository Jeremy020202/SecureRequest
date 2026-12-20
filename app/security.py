"""Autenticación, sesiones, autorización y límites de frecuencia."""
import hashlib
import hmac
import secrets
from functools import wraps

from argon2 import PasswordHasher, Type
from argon2.exceptions import VerificationError, InvalidHashError
from flask import abort, current_app, g, redirect, request, session, url_for
from sqlalchemy import case, delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from .models import AuditEvent, LoginSession, RateBucket, User, db, now

password_hasher = PasswordHasher(type=Type.ID)


def hash_password(password):
    return password_hasher.hash(password)


def verify_password(encoded, password):
    try:
        return password_hasher.verify(encoded, password)
    except (VerificationError, InvalidHashError):
        return False


def digest(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def audit(event, actor_id=None, request_id=None):
    # Solo metadatos controlados por el servidor; no entradas, contraseñas ni cookies.
    db.session.add(AuditEvent(event=event, actor_id=actor_id, request_id=request_id))


def log_event(event, actor_id=None, request_id=None):
    current_app.logger.info("event=%s actor_id=%s request_id=%s", event, actor_id, request_id)


def load_identity():
    g.user = None
    g.login_session = None
    token = session.get("auth_token")
    if not isinstance(token, str) or not token:
        return
    row = db.session.get(LoginSession, digest(token))
    if row is None or row.expires_at <= now():
        session.clear()
        if row is not None:
            db.session.delete(row)
            db.session.commit()
        return
    user = db.session.get(User, row.user_id)
    if user is None:
        session.clear()
        return
    g.user = user
    g.login_session = row


def start_session(user):
    # Nueva sesión aleatoria después de autenticar; no se acepta un token previo.
    timestamp = now()
    db.session.execute(delete(LoginSession).where(LoginSession.expires_at <= timestamp))
    if g.login_session is not None:
        db.session.delete(g.login_session)
    token = secrets.token_urlsafe(32)
    db.session.add(LoginSession(token_digest=digest(token), user_id=user.id,
                                expires_at=timestamp + current_app.config["SESSION_TTL"]))
    audit("login_success", user.id)
    db.session.commit()
    session.clear()
    session["auth_token"] = token
    session.permanent = True
    log_event("login_success", user.id)


def end_session():
    actor = g.user.id
    db.session.delete(g.login_session)
    audit("logout", actor)
    db.session.commit()
    session.clear()
    log_event("logout", actor)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def requires_role(role):
    def decorate(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if g.user.role != role:
                log_event("access_denied", g.user.id)
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorate


def visible_request(request_id):
    from .models import ChangeRequest
    query = select(ChangeRequest).where(ChangeRequest.id == request_id)
    if g.user.role != "admin":
        query = query.where(ChangeRequest.owner_id == g.user.id)
    item = db.session.scalar(query)
    if item is None:
        log_event("request_not_visible", g.user.id)
        abort(404)
    return item


def bucket_key(value):
    secret = current_app.config["SECRET_KEY"].encode("utf-8")
    return hmac.new(secret, value.encode("utf-8"), hashlib.sha256).hexdigest()


def consume_limits(labels, maximum, seconds=60):
    """Contadores persistentes y atómicos por ventana, compartidos entre procesos."""
    timestamp = now()
    insert = pg_insert if db.engine.dialect.name == "postgresql" else sqlite_insert
    db.session.execute(delete(RateBucket).where(RateBucket.expires_at <= timestamp))
    counts = []
    # Orden estable para reducir conflictos cuando se actualizan dos contadores.
    for key in sorted({bucket_key(label) for label in labels}):
        statement = insert(RateBucket).values(key=key, count=1, expires_at=timestamp + seconds)
        statement = statement.on_conflict_do_update(
            index_elements=[RateBucket.key],
            set_={
                "count": case(
                    (RateBucket.expires_at <= timestamp, 1),
                    (RateBucket.count >= maximum + 1, maximum + 1),
                    else_=RateBucket.count + 1,
                ),
                "expires_at": case(
                    (RateBucket.expires_at <= timestamp, timestamp + seconds),
                    else_=RateBucket.expires_at,
                ),
            },
        ).returning(RateBucket.count)
        counts.append(db.session.execute(statement).scalar_one())
    db.session.commit()
    return all(count <= maximum for count in counts)


def allow_login(username):
    address = request.remote_addr or "unknown"
    return consume_limits([f"login:account:{username}", f"login:origin:{address}"],
                          current_app.config["LOGIN_LIMIT"])


def limit_write():
    if not consume_limits([f"write:{g.user.id}"], current_app.config["WRITE_LIMIT"]):
        log_event("write_rate_limited", g.user.id)
        abort(429)
