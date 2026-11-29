
import pytest

from app import create_app
from config import TestConfig
from app.models import db
from app.identity_models import User, AnonymousIdentity
from app.identity import (
    create_anonymous_identity,
    get_identity_by_token,
    hash_token
)


@pytest.fixture
def app():
    app = create_app(TestConfig)

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def create_test_user():
    user = User(
        campus_id="TEST001",
        email="test001@usm.my",
        display_name="Test Student",
        role="student"
    )

    db.session.add(user)
    db.session.commit()

    return user


def test_create_anonymous_identity(app):
    user = create_test_user()

    identity, raw_token = create_anonymous_identity(user)
    db.session.commit()

    assert identity.user_id == user.id
    assert identity.is_active is True
    assert identity.pseudonym
    assert identity.token_hash != raw_token
    assert len(identity.token_hash) == 64


def test_get_identity_by_token(app):
    user = create_test_user()

    identity, raw_token = create_anonymous_identity(user)
    db.session.commit()

    result = get_identity_by_token(raw_token)

    assert result is not None
    assert result.id == identity.id


def test_hash_token(app):
    token = "test-anonymous-token"

    hashed = hash_token(token)

    assert hashed != token
    assert len(hashed) == 64
    assert hash_token(token) == hashed


def test_old_identity_becomes_inactive(app):
    user = create_test_user()

    old_identity, old_token = create_anonymous_identity(user)
    db.session.commit()

    new_identity, new_token = create_anonymous_identity(user)
    db.session.commit()

    assert old_identity.is_active is False
    assert new_identity.is_active is True
    assert get_identity_by_token(old_token) is None
    assert get_identity_by_token(new_token) is not None


def test_identity_me_returns_anonymous_identity(app):
    user = create_test_user()
    identity, token = create_anonymous_identity(user)
    db.session.commit()

    response = app.test_client().get(
        "/api/identity/me", headers={"X-Anon-Token": token}
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "pseudonym": identity.pseudonym,
        "is_active": True,
    }


@pytest.mark.parametrize("token_kind", ("missing", "unknown", "rotated"))
def test_identity_me_rejects_unusable_tokens(app, token_kind):
    headers = {}
    if token_kind == "unknown":
        headers["X-Anon-Token"] = "unknown-test-token"
    elif token_kind == "rotated":
        user = create_test_user()
        _, old_token = create_anonymous_identity(user)
        db.session.commit()
        create_anonymous_identity(user)
        db.session.commit()
        headers["X-Anon-Token"] = old_token

    response = app.test_client().get("/api/identity/me", headers=headers)

    assert response.status_code == 401


def test_identity_me_rejects_token_when_account_is_disabled(app):
    user = create_test_user()
    _, token = create_anonymous_identity(user)
    db.session.commit()

    client = app.test_client()
    headers = {"X-Anon-Token": token}
    assert client.get("/api/identity/me", headers=headers).status_code == 200

    user.account_status = "disabled"
    db.session.commit()

    assert client.get("/api/identity/me", headers=headers).status_code == 401
