"""Turn models into JSON. The anonymous token is never included; clients get a
derived pseudonym and an `own` flag so the app can show edit/delete buttons."""
from .auth import pseudonym_for


def iso(dt):
    return dt.isoformat() + "Z" if dt else None


def tag_names(obj):
    return sorted(t.name for t in obj.tags)


def circle_json(c, post_count=None):
    data = {"id": c.id, "name": c.name, "description": c.description, "tags": tag_names(c)}
    if post_count is not None:
        data["post_count"] = post_count
    return data


def post_json(p, viewer_token=None, comment_count=None):
    return {
        "id": p.id,
        "circle_id": p.circle_id,
        "kind": p.kind,
        "title": p.title,
        "body": p.body,
        "author": pseudonym_for(p.author_token),
        "own": viewer_token is not None and p.author_token == viewer_token,
        "created_at": iso(p.created_at),
        "comment_count": comment_count if comment_count is not None else p.comments.filter_by(status="visible").count(),
    }


def comment_json(c, viewer_token=None):
    return {
        "id": c.id,
        "post_id": c.post_id,
        "body": c.body,
        "author": pseudonym_for(c.author_token),
        "own": viewer_token is not None and c.author_token == viewer_token,
        "created_at": iso(c.created_at),
    }


def resource_json(r):
    return {
        "id": r.id,
        "title": r.title,
        "summary": r.summary,
        "content_type": r.content_type,
        "url": r.url,
        "tags": tag_names(r),
    }
