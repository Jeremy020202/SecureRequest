import secrets

import pytest

from app import create_app
from app.models import User, db
from app.security import hash_password


@pytest.fixture()
def account_password():
    # Generada para cada prueba; no hay una contraseña reutilizable en el código.
    return secrets.token_urlsafe(18)


@pytest.fixture()
def app(tmp_path, account_password):
    database = f"sqlite:///{tmp_path / 'test.db'}"
    application = create_app({
        "TESTING": True,
        "SECRET_KEY": secrets.token_hex(32),
        "SQLALCHEMY_DATABASE_URI": database,
        "SESSION_COOKIE_SECURE": True,
        "TRUSTED_HOSTS": ["localhost"],
    })
    with application.app_context():
        # Base SQLite temporal exclusiva de esta prueba.
        db.create_all()
        db.session.add_all([
            User(username="worker_a", password_hash=hash_password(account_password), role="employee"),
            User(username="worker_b", password_hash=hash_password(account_password), role="employee"),
            User(username="reviewer", password_hash=hash_password(account_password), role="admin"),
        ])
        db.session.commit()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()
