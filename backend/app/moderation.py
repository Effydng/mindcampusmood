"""Moderation of flagged community content.

Access rules from the proposal:
  * moderators and counselors can see flagged content and act on it;
  * administrators see aggregated data only, with small counts hidden.
"""
from datetime import datetime

from flask import Blueprint, g, jsonify, request, abort
from sqlalchemy import func

from .auth import require_roles
from .community import _json_body
from .models import db, Flag, Post, Comment
from .serializers import iso

bp = Blueprint("moderation", __name__)

REVIEWERS = ("moderator", "counselor")
TARGETS = {"post": Post, "comment": Comment}
RISK_ORDER = {"high": 0, "medium": 1, "low": 2}
SMALL_GROUP = 5  # counts below this are shown as "<5" to protect privacy


def _target_snapshot(flag):
    model = TARGETS[flag.target_type]
    obj = db.session.get(model, flag.target_id)
    if obj is None:
        return None
    if flag.target_type == "post":
        text = f"{obj.title}\n{obj.body}"
    else:
        text = obj.body
    return {"text": text, "status": obj.status}


def _flag_json(flag):
    return {
        "id": flag.id,
        "target_type": flag.target_type,
        "target_id": flag.target_id,
        "source": flag.source,
        "reason": flag.reason,
        "risk_level": flag.risk_level,
        "status": flag.status,
        "created_at": iso(flag.created_at),
        "content": _target_snapshot(flag),
    }


@bp.get("/moderation/flags")
@require_roles(*REVIEWERS)
def list_flags():
    status = request.args.get("status", "open")
    flags = Flag.query.filter_by(status=status).all()
    flags.sort(key=lambda f: (RISK_ORDER.get(f.risk_level, 3), f.created_at))  # high risk first, oldest first
    return jsonify([_flag_json(f) for f in flags])


@bp.post("/moderation/flags/<int:flag_id>/resolve")
@require_roles(*REVIEWERS)
def resolve_flag(flag_id):
    """action = "remove": take the content down. action = "dismiss": keep it."""
    flag = db.get_or_404(Flag, flag_id)
    if flag.status != "open":
        abort(400, "this flag has already been handled")
    action = _json_body().get("action")
    if action not in ("remove", "dismiss"):
        abort(400, "'action' must be 'remove' or 'dismiss'")

    target = db.session.get(TARGETS[flag.target_type], flag.target_id)
    if target is not None and action == "remove":
        target.status = "removed"

    flag.status = "actioned" if action == "remove" else "dismissed"
    flag.handled_by_role = g.identity["role"]
    flag.handled_at = datetime.utcnow()
    db.session.commit()
    return jsonify(_flag_json(flag))


@bp.get("/moderation/summary")
@require_roles("moderator", "counselor", "admin")
def summary():
    """Aggregate numbers only; safe for administrators."""
    def shown(n):
        return n if n >= SMALL_GROUP or n == 0 else f"<{SMALL_GROUP}"

    by_status = dict(db.session.query(Flag.status, func.count(Flag.id)).group_by(Flag.status).all())
    open_by_risk = dict(db.session.query(Flag.risk_level, func.count(Flag.id))
                        .filter(Flag.status == "open").group_by(Flag.risk_level).all())
    return jsonify(
        posts=shown(Post.query.filter_by(status="visible").count()),
        comments=shown(Comment.query.filter_by(status="visible").count()),
        flags_open=shown(by_status.get("open", 0)),
        flags_actioned=shown(by_status.get("actioned", 0)),
        flags_dismissed=shown(by_status.get("dismissed", 0)),
        open_by_risk={k: shown(open_by_risk.get(k, 0)) for k in ("high", "medium", "low")},
    )
