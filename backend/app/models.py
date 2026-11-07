"""Database models for the Peer Support Community and Educational
Self-Help Resources module.

Privacy rule used everywhere in this module: posts and comments
store only the anonymous token (`author_token`). The token is never returned
by the API; clients see a derived pseudonym instead.
"""
from datetime import datetime, date

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def _now():
    return datetime.utcnow()


resource_tags = db.Table(
    "resource_tags",
    db.Column("resource_id", db.Integer, db.ForeignKey("resources.id"), primary_key=True),
    db.Column("tag_id", db.Integer, db.ForeignKey("tags.id"), primary_key=True),
)

circle_tags = db.Table(
    "circle_tags",
    db.Column("circle_id", db.Integer, db.ForeignKey("support_circles.id"), primary_key=True),
    db.Column("tag_id", db.Integer, db.ForeignKey("tags.id"), primary_key=True),
)

exam_period_tags = db.Table(
    "exam_period_tags",
    db.Column("exam_period_id", db.Integer, db.ForeignKey("exam_periods.id"), primary_key=True),
    db.Column("tag_id", db.Integer, db.ForeignKey("tags.id"), primary_key=True),
)


class Tag(db.Model):
    __tablename__ = "tags"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)


class SupportCircle(db.Model):
    """A topic-based discussion area inside the community (e.g. exam stress)."""
    __tablename__ = "support_circles"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.String(255), default="")
    created_at = db.Column(db.DateTime, default=_now)
    tags = db.relationship("Tag", secondary=circle_tags, lazy="joined")
    posts = db.relationship("Post", back_populates="circle", lazy="dynamic")


class Post(db.Model):
    """A Peer Tip or question posted in a Support Circle."""
    __tablename__ = "posts"
    id = db.Column(db.Integer, primary_key=True)
    circle_id = db.Column(db.Integer, db.ForeignKey("support_circles.id"), nullable=False, index=True)
    author_token = db.Column(db.String(128), nullable=False, index=True)
    kind = db.Column(db.String(20), default="tip")  # tip | question
    title = db.Column(db.String(150), nullable=False)
    body = db.Column(db.Text, nullable=False)
    # visible -> shown in feeds; removed -> taken down by a moderator
    status = db.Column(db.String(20), default="visible", index=True)
    created_at = db.Column(db.DateTime, default=_now, index=True)
    circle = db.relationship("SupportCircle", back_populates="posts")
    comments = db.relationship("Comment", back_populates="post", lazy="dynamic")


class Comment(db.Model):
    __tablename__ = "comments"
    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.id"), nullable=False, index=True)
    author_token = db.Column(db.String(128), nullable=False, index=True)
    body = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="visible")
    created_at = db.Column(db.DateTime, default=_now)
    post = db.relationship("Post", back_populates="comments")


class Flag(db.Model):
    """A shared post or comment that needs human review.

    Created automatically by the detection hook or by a student's report.
    Only moderators and counselors can read flags; admins see counts only.
    """
    __tablename__ = "flags"
    id = db.Column(db.Integer, primary_key=True)
    target_type = db.Column(db.String(20), nullable=False)  # post | comment
    target_id = db.Column(db.Integer, nullable=False)
    source = db.Column(db.String(20), nullable=False)  # auto | report
    reason = db.Column(db.String(255), default="")
    risk_level = db.Column(db.String(10), default="low")  # low | medium | high
    status = db.Column(db.String(20), default="open", index=True)  # open | actioned | dismissed
    handled_by_role = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=_now)
    handled_at = db.Column(db.DateTime)

    __table_args__ = (db.Index("ix_flags_target", "target_type", "target_id"),)


class Resource(db.Model):
    """An item in the tagged self-help library."""
    __tablename__ = "resources"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    summary = db.Column(db.String(500), default="")
    content_type = db.Column(db.String(20), default="article")  # article | video | audio | exercise
    url = db.Column(db.String(500), default="")
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=_now)
    tags = db.relationship("Tag", secondary=resource_tags, lazy="joined")


class ExamPeriod(db.Model):
    """A configured examination period used by Stress Session Mode."""
    __tablename__ = "exam_periods"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    lead_days = db.Column(db.Integer, default=14)
    tags = db.relationship("Tag", secondary=exam_period_tags, lazy="joined")

    def is_active_on(self, day: date) -> bool:
        from datetime import timedelta
        return self.start_date - timedelta(days=self.lead_days or 0) <= day <= self.end_date
