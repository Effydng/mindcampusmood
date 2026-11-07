"""Tagged self-help library, recommendations and Stress Session Mode."""
from datetime import date, timedelta

from flask import Blueprint, current_app, jsonify, request, abort

from .auth import require_roles
from .community import _json_body, _text, _get_or_create_tag
from .models import db, Resource, Tag, ExamPeriod, SupportCircle, Post, Comment, resource_tags
from .serializers import resource_json, circle_json, post_json, tag_names, iso
from flask import g

bp = Blueprint("library", __name__)

CONTENT_TYPES = ("article", "video", "audio", "exercise")
STAFF_EDITORS = ("counselor", "admin")


def _parse_tags(raw):
    return [t.strip().lower() for t in (raw or "").split(",") if t.strip()]


def rank_resources(tag_names_wanted, limit=10):
    """Rank active resources by how many requested tags they match.

    Ties are broken by newest first. With no tags, returns the newest items.
    """
    wanted = set(tag_names_wanted)
    resources = Resource.query.filter_by(active=True).order_by(Resource.created_at.desc(), Resource.id.desc()).all()
    if not wanted:
        return resources[:limit]
    scored = []
    for r in resources:
        overlap = len(wanted & {t.name for t in r.tags})
        if overlap:
            scored.append((overlap, r))
    scored.sort(key=lambda pair: pair[0], reverse=True)  # stable: keeps newest-first within a score
    return [r for _score, r in scored[:limit]]


# ---- Self-help library -----------------------------------------------------

@bp.get("/resources")
@require_roles()
def list_resources():
    query = Resource.query.filter_by(active=True)
    for tag in _parse_tags(request.args.get("tag")):
        query = query.filter(Resource.tags.any(Tag.name == tag))
    q = (request.args.get("q") or "").strip()
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Resource.title.ilike(like), Resource.summary.ilike(like)))
    items = query.order_by(Resource.created_at.desc(), Resource.id.desc()).all()
    return jsonify([resource_json(r) for r in items])


@bp.get("/resources/tags")
@require_roles()
def list_tags():
    names = (db.session.query(Tag.name).join(resource_tags, resource_tags.c.tag_id == Tag.id)
             .distinct().order_by(Tag.name).all())
    return jsonify([n for (n,) in names])


@bp.get("/resources/recommended")
@require_roles()
def recommended_resources():
    """Personalised by topic: ?tags=sleep,anxiety. With no tags, falls back to
    the tags of an active exam period, then to the newest resources."""
    tags = _parse_tags(request.args.get("tags"))
    basis = "requested tags"
    if not tags:
        period = active_period(_today())
        if period:
            tags, basis = [t.name for t in period.tags], f"exam period: {period.name}"
        else:
            basis = "newest"
    return jsonify({"basis": basis, "resources": [resource_json(r) for r in rank_resources(tags)]})


@bp.post("/resources")
@require_roles(*STAFF_EDITORS)
def create_resource():
    data = _json_body()
    content_type = data.get("content_type", "article")
    if content_type not in CONTENT_TYPES:
        abort(400, f"'content_type' must be one of {', '.join(CONTENT_TYPES)}")
    resource = Resource(title=_text(data, "title", 150), summary=_text(data, "summary", 500, required=False),
                        content_type=content_type, url=_text(data, "url", 500, required=False))
    tags = data.get("tags", [])
    if not isinstance(tags, list) or not tags:
        abort(400, "at least one tag is required so the resource can be recommended")
    for name in tags:
        resource.tags.append(_get_or_create_tag(name))
    db.session.add(resource)
    db.session.commit()
    return jsonify(resource_json(resource)), 201


@bp.delete("/resources/<int:resource_id>")
@require_roles(*STAFF_EDITORS)
def retire_resource(resource_id):
    resource = db.get_or_404(Resource, resource_id)
    resource.active = False
    db.session.commit()
    return "", 204


# ---- Exam periods and Stress Session Mode ---------------------------------

def _today():
    """Date used by Stress Session Mode; ?date=YYYY-MM-DD overrides it for demos and tests."""
    raw = request.args.get("date")
    if raw:
        try:
            return date.fromisoformat(raw)
        except ValueError:
            abort(400, "'date' must look like 2026-12-01")
    return date.today()


def active_period(day):
    periods = [p for p in ExamPeriod.query.all() if p.is_active_on(day)]
    # If periods overlap, the one ending soonest is the most urgent.
    return min(periods, key=lambda p: p.end_date) if periods else None


def _period_json(p):
    return {"id": p.id, "name": p.name, "start_date": p.start_date.isoformat(), "end_date": p.end_date.isoformat(),
            "lead_days": p.lead_days, "tags": tag_names(p)}


@bp.get("/exam-periods")
@require_roles()
def list_exam_periods():
    periods = ExamPeriod.query.order_by(ExamPeriod.start_date).all()
    return jsonify([_period_json(p) for p in periods])


@bp.post("/exam-periods")
@require_roles(*STAFF_EDITORS)
def create_exam_period():
    data = _json_body()
    try:
        start = date.fromisoformat(str(data.get("start_date")))
        end = date.fromisoformat(str(data.get("end_date")))
    except ValueError:
        abort(400, "'start_date' and 'end_date' must look like 2026-12-01")
    if end < start:
        abort(400, "'end_date' cannot be before 'start_date'")
    lead = data.get("lead_days", current_app.config["DEFAULT_STRESS_LEAD_DAYS"])
    if not isinstance(lead, int) or not 0 <= lead <= 60:
        abort(400, "'lead_days' must be a whole number from 0 to 60")
    period = ExamPeriod(name=_text(data, "name", 100), start_date=start, end_date=end, lead_days=lead)
    for name in data.get("tags", []):
        period.tags.append(_get_or_create_tag(name))
    db.session.add(period)
    db.session.commit()
    return jsonify(_period_json(period)), 201


@bp.delete("/exam-periods/<int:period_id>")
@require_roles(*STAFF_EDITORS)
def delete_exam_period(period_id):
    db.session.delete(db.get_or_404(ExamPeriod, period_id))
    db.session.commit()
    return "", 204


@bp.get("/stress-session")
@require_roles()
def stress_session():
    """Stress Session Mode.

    Active from `lead_days` before an exam period starts until it ends. When
    active, returns Support Circles and self-help resources that match the
    period's topic tags, plus the most discussed recent posts in those circles.
    The app uses `show_counseling_link` to highlight campus counseling services.
    """
    today = _today()
    period = active_period(today)
    if period is None:
        upcoming = (ExamPeriod.query.filter(ExamPeriod.start_date > today)
                    .order_by(ExamPeriod.start_date).first())
        return jsonify(active=False, date=today.isoformat(),
                       next_period=_period_json(upcoming) if upcoming else None)

    wanted = {t.name for t in period.tags}
    circles = [c for c in SupportCircle.query.order_by(SupportCircle.name).all()
               if wanted & {t.name for t in c.tags}]
    resources = rank_resources(list(wanted), limit=8)

    highlighted = []
    if circles:
        recent = (Post.query.filter(Post.circle_id.in_([c.id for c in circles]), Post.status == "visible",
                                    Post.created_at >= _utc_cutoff(today, days=14))
                  .all())
        scored = sorted(((p.comments.filter_by(status="visible").count(), p) for p in recent),
                        key=lambda pair: (pair[0], pair[1].created_at), reverse=True)
        highlighted = [post_json(p, g.identity["token"], comment_count=n) for n, p in scored[:5]]

    phase = "exam_period" if period.start_date <= today else "preparing"
    return jsonify(
        active=True,
        date=today.isoformat(),
        phase=phase,
        days_until_start=max((period.start_date - today).days, 0),
        period=_period_json(period),
        recommended_circles=[circle_json(c) for c in circles],
        recommended_resources=[resource_json(r) for r in resources],
        highlighted_posts=highlighted,
        show_counseling_link=True,
    )


def _utc_cutoff(day, days):
    from datetime import datetime
    return datetime.combine(day, datetime.min.time()) - timedelta(days=days)
