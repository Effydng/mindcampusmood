
"""API routes for anonymous identity management."""

from flask import Blueprint, jsonify, request

from .identity import get_identity_by_token

bp = Blueprint("identity", __name__)


@bp.get("/identity/me")
def get_my_identity():
    """Return the current anonymous identity."""

    token = request.headers.get("X-Anon-Token", "").strip()

    if not token:
        return jsonify(error="authentication required"), 401

    identity = get_identity_by_token(token)

    if identity is None:
        return jsonify(error="invalid or expired token"), 401

    return jsonify({
        "pseudonym": identity.pseudonym,
        "is_active": identity.is_active
    }), 200
