"""Modelos de datos. No se almacenan contraseñas ni tokens de sesión en claro."""
from time import time

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint, Index

db = SQLAlchemy()


def now():
    return int(time())


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(16), nullable=False)
    __table_args__ = (CheckConstraint("role IN ('employee', 'admin')"),)


class LoginSession(db.Model):
    __tablename__ = "login_sessions"
    token_digest = db.Column(db.String(64), primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    expires_at = db.Column(db.BigInteger, nullable=False, index=True)


class ChangeRequest(db.Model):
    __tablename__ = "change_requests"
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    system = db.Column(db.String(80), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(16), nullable=False, default="pending")
    created_at = db.Column(db.BigInteger, nullable=False, default=now)
    updated_at = db.Column(db.BigInteger, nullable=False, default=now)
    reviewer_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    reviewed_at = db.Column(db.BigInteger)
    observation = db.Column(db.Text)
    owner = db.relationship(User, foreign_keys=[owner_id])
    reviewer = db.relationship(User, foreign_keys=[reviewer_id])
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'approved', 'rejected')"),
        Index("ix_request_owner_status", "owner_id", "status"),
    )


class RateBucket(db.Model):
    __tablename__ = "rate_buckets"
    key = db.Column(db.String(64), primary_key=True)
    count = db.Column(db.Integer, nullable=False)
    expires_at = db.Column(db.BigInteger, nullable=False, index=True)


class AuditEvent(db.Model):
    __tablename__ = "audit_events"
    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    request_id = db.Column(db.Integer, db.ForeignKey("change_requests.id"), nullable=True)
    event = db.Column(db.String(40), nullable=False)
    created_at = db.Column(db.BigInteger, nullable=False, default=now)
