
from datetime import datetime

from .models import db


class User(db.Model):
    """Core user account for MindCampus."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    campus_id = db.Column(
        db.String(64),
        unique=True,
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    display_name = db.Column(
        db.String(80),
        nullable=False
    )

    role = db.Column(
        db.String(20),
        nullable=False,
        default="student",
        index=True
    )

    account_status = db.Column(
        db.String(20),
        nullable=False,
        default="active"
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )


class AnonymousIdentity(db.Model):
    """Anonymous identity linked to a real user."""

    __tablename__ = "anonymous_identities"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    token_hash = db.Column(
        db.String(64),
        unique=True,
        nullable=False
    )

    pseudonym = db.Column(
        db.String(80),
        nullable=False
    )

    is_active = db.Column(
        db.Boolean,
        default=True,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    user = db.relationship(
        "User",
        backref="anonymous_identities"
    )