
"""Anonymous identity service for MindCampus."""

import hashlib
import secrets

from .models import db
from .identity_models import User, AnonymousIdentity
from .auth import pseudonym_for


def generate_token():
    """Generate a secure random anonymous token."""
    return secrets.token_urlsafe(32)


def hash_token(token):
    """Store only the SHA-256 hash of the token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_anonymous_identity(user):
    """
    Create a new anonymous identity for an existing user.

    Returns:
        identity: The database identity record.
        raw_token: The original token, shown only once to the client.
    """

    if not isinstance(user, User) or user.id is None:
        raise ValueError("A saved User account is required.")

    # Deactivate previous active identities.
    AnonymousIdentity.query.filter_by(
        user_id=user.id,
        is_active=True
    ).update({"is_active": False})

    # Generate a new token.
    raw_token = generate_token()

    # Create the anonymous identity.
    identity = AnonymousIdentity(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        pseudonym=pseudonym_for(raw_token),
        is_active=True
    )

    db.session.add(identity)
    db.session.flush()

    return identity, raw_token


def get_identity_by_token(raw_token):
    """Find an active anonymous identity for an active account."""

    if not raw_token:
        return None

    token_digest = hash_token(raw_token)

    return (
        AnonymousIdentity.query.join(AnonymousIdentity.user)
        .filter(
            AnonymousIdentity.token_hash == token_digest,
            AnonymousIdentity.is_active.is_(True),
            User.account_status == "active",
        )
        .first()
    )
