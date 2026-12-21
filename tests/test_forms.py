
import pytest
from werkzeug.datastructures import MultiDict

from app.forms import LoginForm, RequestForm, DecisionForm


@pytest.fixture(autouse=True)
def form_context(app):
    # Desactiva CSRF solo para estas pruebas unitarias.
    # La protección CSRF se comprueba en test_security.py.
    app.config["WTF_CSRF_ENABLED"] = False

    # Flask-WTF necesita un contexto de solicitud.
    with app.test_request_context("/"):
        yield


def test_login_acepta_usuario_valido(app):
    form = LoginForm(formdata=MultiDict({
        "username": "worker_a",
        "password": "ClaveSegura123"
    }))

    assert form.validate()


def test_request_form_acepta_datos_validos(app):
    form = RequestForm(formdata=MultiDict({
        "title": "Actualización del sistema",
        "system": "Sistema interno",
        "description": "Se solicita actualizar el sistema interno."
    }))

    assert form.validate()


def test_decision_form_acepta_datos_validos(app):
    form = DecisionForm(formdata=MultiDict({
        "decision": "approved",
        "observation": "Solicitud revisada y aprobada."
    }))

    assert form.validate()


def test_login_rechaza_usuario_invalido(app):
    form = LoginForm(formdata=MultiDict({
        "username": "usuario con espacios",
        "password": "ClaveSegura123"
    }))

    assert not form.validate()
