"""Temporary authentication stub.

The real login (Campus SSO + anonymous token + role-based access) belongs to
the User Management & Dashboard module. Until that is ready, this module reads
two request headers so every endpoint can be developed and tested:

    X-Anon-Token : the student's anonymous token (any non-empty string)
    X-Role       : student | moderator | counselor | admin   (default student)

When the real module exists, replace `current_identity()` only; the rest of
this module does not need to change.
"""
import hashlib
from functools import wraps

from flask import request, g, current_app, jsonify

ROLES = {"student", "moderator", "counselor", "admin"}

_ADJECTIVES = ["Calm", "Brave", "Gentle", "Quiet", "Bright", "Kind", "Steady", "Warm",
               "Hopeful", "Patient", "Sunny", "Mellow", "Curious", "Cozy", "Swift", "Wise"]
_ANIMALS = ["Otter", "Panda", "Heron", "Fox", "Koala", "Sparrow", "Turtle", "Lynx",
            "Dolphin", "Owl", "Rabbit", "Deer", "Finch", "Seal", "Gecko", "Tiger"]


def pseudonym_for(token: str) -> str:
    """Stable display name derived from a token; reveals nothing about it."""
    salt = current_app.config["PSEUDONYM_SALT"]
    digest = hashlib.sha256(f"{salt}:{token}".encode()).digest()
    return f"{_ADJECTIVES[digest[0] % 16]} {_ANIMALS[digest[1] % 16]} {int.from_bytes(digest[2:4], 'big') % 1000:03d}"


def current_identity():
    token = (request.headers.get("X-Anon-Token") or "").strip()
    role = (request.headers.get("X-Role") or "student").strip().lower()
    if not token or role not in ROLES:
        return None
    return {"token": token, "role": role}


def require_roles(*allowed):
    """Require a valid identity. With no roles given, any signed-in user passes."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            ident = current_identity()
            if ident is None:
                return jsonify(error="authentication required"), 401
            if allowed and ident["role"] not in allowed:
                return jsonify(error="not allowed for this role"), 403
            g.identity = ident
            return fn(*args, **kwargs)
        return wrapper
    return decorator
