"""Peer Tips forum, Support Circles and comments."""
from flask import Blueprint, g, jsonify, request, abort
from sqlalchemy import func

from . import detection
from .auth import require_roles
from .models import db, SupportCircle, Post, Comment, Flag, Tag
from .serializers import circle_json, post_json, comment_json

bp = Blueprint("community", __name__)

STAFF = ("moderator", "counselor", "admin")
MAX_TITLE, MAX_BODY = 150, 5000


def _json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "JSON body required")
    return data


def _text(data, key, max_len, required=True):
    value = data.get(key)
    if value is None:
        if required:
            abort(400, f"'{key}' is required")
        return ""
    if not isinstance(value, str):
        abort(400, f"'{key}' must be text")
    value = value.strip()
    if required and not value:
        abort(400, f"'{key}' cannot be empty")
    if len(value) > max_len:
        abort(400, f"'{key}' is too long (max {max_len})")
    return value


def _auto_flag(target_type, target_id, text):
    """Run the detection hook on shared content; create a Flag if needed."""
    result = detection.analyze(text)
    if result["flagged"]:
        db.session.add(Flag(target_type=target_type, target_id=target_id, source="auto",
                            reason=result["reason"], risk_level=result["risk_level"]))
    return result


def _support_notice(result):
    """Tell the app to gently show support options to the author."""
    return {"show_support_resources": result["flagged"], "risk_level": result["risk_level"]}


# ---- Support Circles -------------------------------------------------------

@bp.get("/circles")
@require_roles()
def list_circles():
    counts = dict(
        db.session.query(Post.circle_id, func.count(Post.id))
        .filter(Post.status == "visible").group_by(Post.circle_id).all()
    )
    circles = SupportCircle.query.order_by(SupportCircle.name).all()
    return jsonify([circle_json(c, counts.get(c.id, 0)) for c in circles])


@bp.post("/circles")
@require_roles("moderator", "admin")
def create_circle():
    data = _json_body()
    name = _text(data, "name", 100)
    if SupportCircle.query.filter(func.lower(SupportCircle.name) == name.lower()).first():
        abort(400, "a circle with this name already exists")
    circle = SupportCircle(name=name, description=_text(data, "description", 255, required=False))
    for tag_name in data.get("tags", []):
        circle.tags.append(_get_or_create_tag(tag_name))
    db.session.add(circle)
    db.session.commit()
    return jsonify(circle_json(circle, 0)), 201


def _get_or_create_tag(name):
    name = str(name).strip().lower()
    if not name or len(name) > 50:
        abort(400, "invalid tag")
    tag = Tag.query.filter_by(name=name).first()
    if tag is None:
        tag = Tag(name=name)
        db.session.add(tag)
    return tag


# ---- Posts -----------------------------------------------------------------

@bp.get("/circles/<int:circle_id>/posts")
@require_roles()
def list_posts(circle_id):
    db.get_or_404(SupportCircle, circle_id)
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 20, type=int), 1), 50)
    query = (Post.query.filter_by(circle_id=circle_id, status="visible")
             .order_by(Post.created_at.desc(), Post.id.desc()))
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    return jsonify({
        "page": page,
        "per_page": per_page,
        "total": query.count(),
        "posts": [post_json(p, g.identity["token"]) for p in items],
    })


@bp.post("/circles/<int:circle_id>/posts")
@require_roles("student")
def create_post(circle_id):
    db.get_or_404(SupportCircle, circle_id)
    data = _json_body()
    kind = data.get("kind", "tip")
    if kind not in ("tip", "question"):
        abort(400, "'kind' must be 'tip' or 'question'")
    post = Post(circle_id=circle_id, author_token=g.identity["token"], kind=kind,
                title=_text(data, "title", MAX_TITLE), body=_text(data, "body", MAX_BODY))
    db.session.add(post)
    db.session.flush()
    result = _auto_flag("post", post.id, f"{post.title}\n{post.body}")
    db.session.commit()
    body = post_json(post, g.identity["token"], comment_count=0)
    body["support_notice"] = _support_notice(result)
    return jsonify(body), 201


@bp.get("/posts/<int:post_id>")
@require_roles()
def get_post(post_id):
    post = db.get_or_404(Post, post_id)
    if post.status != "visible" and g.identity["role"] not in STAFF:
        abort(404)
    comments = post.comments.filter_by(status="visible").order_by(Comment.created_at, Comment.id).all()
    data = post_json(post, g.identity["token"], comment_count=len(comments))
    data["comments"] = [comment_json(c, g.identity["token"]) for c in comments]
    return jsonify(data)


@bp.delete("/posts/<int:post_id>")
@require_roles("student")
def delete_own_post(post_id):
    post = db.get_or_404(Post, post_id)
    if post.author_token != g.identity["token"] or post.status != "visible":
        abort(404)
    post.status = "removed"
    db.session.commit()
    return "", 204


# ---- Comments --------------------------------------------------------------

@bp.post("/posts/<int:post_id>/comments")
@require_roles("student")
def add_comment(post_id):
    post = db.get_or_404(Post, post_id)
    if post.status != "visible":
        abort(404)
    comment = Comment(post_id=post.id, author_token=g.identity["token"],
                      body=_text(_json_body(), "body", 2000))
    db.session.add(comment)
    db.session.flush()
    result = _auto_flag("comment", comment.id, comment.body)
    db.session.commit()
    body = comment_json(comment, g.identity["token"])
    body["support_notice"] = _support_notice(result)
    return jsonify(body), 201


@bp.delete("/comments/<int:comment_id>")
@require_roles("student")
def delete_own_comment(comment_id):
    comment = db.get_or_404(Comment, comment_id)
    if comment.author_token != g.identity["token"] or comment.status != "visible":
        abort(404)
    comment.status = "removed"
    db.session.commit()
    return "", 204


# ---- Reports (student -> moderators) --------------------------------------

@bp.post("/posts/<int:post_id>/report")
@require_roles("student")
def report_post(post_id):
    post = db.get_or_404(Post, post_id)
    if post.status != "visible":
        abort(404)
    reason = _text(_json_body(), "reason", 255, required=False) or "reported by a student"
    db.session.add(Flag(target_type="post", target_id=post.id, source="report",
                        reason=reason, risk_level="low"))
    db.session.commit()
    return jsonify(message="Thank you. A moderator will review this post."), 201
