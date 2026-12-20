"""Pruebas de comportamiento con datos ficticios y base aislada."""
import re
import secrets

from app.models import AuditEvent, ChangeRequest, LoginSession, User, db, now


def csrf(client, path="/login"):
    response = client.get(path)
    assert response.status_code == 200
    match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', response.get_data(as_text=True))
    assert match is not None
    return match.group(1)


def login(client, password, username="worker_a"):
    return client.post("/login", data={
        "username": username, "password": password, "csrf_token": csrf(client),
    })


def form_data(client, **extra):
    return {
        "title": "Cambiar módulo de inventario",
        "system": "Inventario",
        "description": "Solicitud ficticia para actualizar el sistema.",
        "csrf_token": csrf(client, "/requests/new"),
        **extra,
    }


def create(client, **extra):
    result = client.post("/requests/new", data=form_data(client, **extra))
    assert result.status_code == 302
    return result.headers["Location"]


def test_hashes_are_argon2id(app, account_password):
    with app.app_context():
        users = db.session.scalars(db.select(User)).all()
        assert all(user.password_hash.startswith("$argon2id$") for user in users)
        assert all(user.password_hash != account_password for user in users)


def test_requires_login(client):
    assert client.get("/requests").status_code == 302


def test_cookie_security(client, account_password):
    response = login(client, account_password)
    assert response.status_code == 302
    cookie = response.headers.get("Set-Cookie")
    assert all(flag in cookie for flag in ("HttpOnly", "Secure", "SameSite=Lax"))


def test_logout_invalidates_old_session(app, client, account_password):
    assert login(client, account_password).status_code == 302
    old_cookie = client.get_cookie("securerequest_session").value
    assert client.post("/logout", data={"csrf_token": csrf(client, "/requests")}).status_code == 302
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count()).select_from(LoginSession)) == 0
    independent_client = app.test_client()
    independent_client.set_cookie("securerequest_session", old_cookie)
    assert independent_client.get("/requests").status_code == 302


def test_expired_session(app, client, account_password):
    login(client, account_password)
    with app.app_context():
        row = db.session.scalar(db.select(LoginSession))
        row.expires_at = now() - 1
        db.session.commit()
    assert client.get("/requests").status_code == 302


def test_rate_limit(client, account_password, caplog):
    token = csrf(client)
    for _ in range(5):
        response = client.post("/login", data={"username":"worker_a",
            "password": secrets.token_urlsafe(16), "csrf_token":token})
        assert response.status_code == 401
    response = client.post("/login", data={"username":"worker_a",
        "password":account_password, "csrf_token":token})
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "60"
    assert "event=login_rate_limited" in caplog.text


def test_account_limit_across_origins(app, account_password):
    # Comprobación de política en clientes de prueba, sin tráfico externo.
    for index in range(6):
        client = app.test_client()
        result = client.post("/login", data={"username":"worker_a",
            "password":secrets.token_urlsafe(16), "csrf_token":csrf(client)},
            environ_overrides={"REMOTE_ADDR": f"192.0.2.{index+1}"})
        assert result.status_code == (429 if index == 5 else 401)


def test_csrf_required_for_login(client, account_password):
    assert client.post("/login", data={"username":"worker_a", "password":account_password}).status_code == 400


def test_worker_cannot_read_or_edit_other_requests(app, client, account_password):
    login(client, account_password)
    path = create(client)
    other = app.test_client()
    login(other, account_password, "worker_b")
    assert other.get(path).status_code == 404
    assert other.get(path + "/edit").status_code == 404
    assert other.post(path+"/edit", data=form_data(other)).status_code == 404
    assert "Cambiar módulo de inventario" not in other.get("/requests").get_data(as_text=True)


def test_employee_cannot_approve(app, client, account_password):
    login(client, account_password)
    path = create(client)
    response = client.post(path+"/decision", data={"csrf_token":csrf(client,path),
        "decision":"approved", "observation":"Decisión de prueba"})
    assert response.status_code == 403
    with app.app_context():
        assert db.session.scalar(db.select(ChangeRequest)).status == "pending"


def test_worker_can_edit_pending(client, account_password):
    login(client, account_password)
    path = create(client)
    response = client.post(path+"/edit", data=form_data(client, title="Nuevo título válido"))
    assert response.status_code == 302
    assert "Nuevo título válido" in client.get(path).get_data(as_text=True)


def test_admin_decision_and_lock(app, client, account_password):
    login(client, account_password)
    path = create(client)
    admin = app.test_client()
    login(admin, account_password, "reviewer")
    assert admin.get(path).status_code == 200
    assert admin.get("/requests/new").status_code == 403
    response = admin.post(path+"/decision", data={"decision":"approved","observation":"Cambio autorizado",
                                                 "csrf_token":csrf(admin,path)})
    assert response.status_code == 302
    assert client.get(path+"/edit").status_code == 409
    assert admin.post(path+"/decision", data={"decision":"rejected","observation":"No",
                                             "csrf_token":csrf(admin,path)}).status_code == 409
    assert "Aprobada" in client.get(path).get_data(as_text=True)
    with app.app_context():
        item = db.session.scalar(db.select(ChangeRequest))
        assert item.status == "approved"
        assert item.reviewer.username == "reviewer"
        events = db.session.scalars(db.select(AuditEvent.event)).all()
        assert "request_created" in events and "request_approved" in events


def test_admin_can_reject(app, client, account_password):
    login(client, account_password)
    path = create(client)
    admin = app.test_client()
    login(admin, account_password, "reviewer")
    assert admin.post(path+"/decision", data={"decision":"rejected","observation":"Faltan detalles",
                 "csrf_token":csrf(admin,path)}).status_code == 302
    assert "Rechazada" in client.get(path).get_data(as_text=True)


def test_admin_decision_requires_csrf(app, client, account_password):
    login(client, account_password)
    path = create(client)
    admin = app.test_client()
    login(admin, account_password, "reviewer")
    assert admin.post(path+"/decision", data={"decision":"approved","observation":"Sin token"}).status_code == 400


def test_only_allowed_fields_are_used(app, client, account_password):
    login(client, account_password)
    create(client, status="approved", role="admin", owner_id="999")
    with app.app_context():
        item = db.session.scalar(db.select(ChangeRequest))
        assert item.status == "pending"
        assert item.owner.username == "worker_a"
        assert item.owner.role == "employee"


def test_invalid_form(client, account_password):
    login(client, account_password)
    response = client.post("/requests/new", data=form_data(client, title="a"))
    assert response.status_code == 400


def test_content_is_escaped_and_persisted_as_text(app, client, account_password):
    login(client, account_password)
    text = "Texto de ejemplo con <b>etiqueta</b> y apóstrofo: O'Reilly."
    path = create(client, description=text)
    body = client.get(path).get_data(as_text=True)
    assert "&lt;b&gt;etiqueta&lt;/b&gt;" in body
    assert "<b>etiqueta</b>" not in body
    with app.app_context():
        assert db.session.scalar(db.select(ChangeRequest)).description == text


def test_headers_health_and_body_limit(client, account_password):
    response = client.get("/health")
    assert response.json == {"status":"ok"}
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
    login(client, account_password)
    assert client.post("/requests/new", data=form_data(client, description="x"*40000)).status_code == 413


def test_generic_login_error(client):
    response = client.post("/login", data={"username":"nonexistent","password":secrets.token_urlsafe(16),
                                          "csrf_token":csrf(client)})
    assert response.status_code == 401
    assert "Usuario o contraseña incorrectos" in response.get_data(as_text=True)


def test_origin_limit_for_multiple_accounts(client):
    token = csrf(client)
    for index in range(6):
        response = client.post("/login", data={"username":f"fictional_{index}",
            "password":secrets.token_urlsafe(16), "csrf_token":token})
        assert response.status_code == (429 if index == 5 else 401)


def test_write_limit(app, client, account_password):
    app.config["WRITE_LIMIT"] = 1
    login(client, account_password)
    create(client)
    assert client.post("/requests/new", data=form_data(client)).status_code == 429


def test_health_unauthenticated(client):
    assert client.get("/health").status_code == 200
    assert client.get("/").status_code == 302
    assert client.get("/requests?status=wrong").status_code == 302


def test_invalid_filter(client, account_password):
    login(client, account_password)
    assert client.get("/requests?status=wrong").status_code == 400
    assert client.get("/requests?page=0").status_code == 400


def test_cli_user_creation(app):
    result = app.test_cli_runner().invoke(args=["create-user","new_worker","--role","employee"],
                                         input=(password := secrets.token_urlsafe(20))+"\n"+password+"\n")
    assert result.exit_code == 0
    assert password not in result.output
    with app.app_context():
        user = db.session.scalar(db.select(User).where(User.username == "new_worker"))
        assert user.role == "employee"
        assert user.password_hash.startswith("$argon2id$")


def test_production_database_configuration():
    import pytest
    from app import database_url
    from sqlalchemy.engine import URL

    value = URL.create("postgresql+psycopg", username="test", host="localhost",
                       database="test").render_as_string(hide_password=False)
    assert database_url(value, True).query["sslmode"] == "require"
    with pytest.raises(RuntimeError):
        database_url(value + "?sslmode=disable", True)
    with pytest.raises(RuntimeError):
        database_url("sqlite:///:memory:", True)
