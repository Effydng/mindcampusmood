"""Database models for the Counseling & Mood Tracking module.

Privacy rules:
- Mood logs and private journals are tied to anon_token and are not routed
  to community crisis NLP scanning.
- Progressive identity disclosure supports 'anonymous' or 'identified' booking
  and allows on-demand identity disclosure inside a chat session.
"""

from datetime import datetime

from .models import db


def _utc_now():
    return datetime.utcnow()


class MoodLog(db.Model):
    """Daily mood check-in and optional private journal entry."""

    __tablename__ = "mood_logs"

    id = db.Column(db.Integer, primary_key=True)
    anon_token = db.Column(db.String(128), nullable=False, index=True)
    mood_score = db.Column(db.Integer, nullable=False)  # 1 (very low) .. 5 (very good)
    mood_tag = db.Column(db.String(50), nullable=False)
    journal_text = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utc_now, index=True)


class CounselorSlot(db.Model):
    """Counselor availability time slot."""

    __tablename__ = "counselor_slots"

    id = db.Column(db.Integer, primary_key=True)
    counselor_id = db.Column(db.String(64), nullable=False, index=True)
    counselor_name = db.Column(db.String(100), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False, index=True)
    end_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default="available", index=True)  # available | booked | blocked


class Appointment(db.Model):
    """Counseling appointment supporting progressive identity disclosure."""

    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    slot_id = db.Column(db.Integer, db.ForeignKey("counselor_slots.id"), nullable=False, index=True)
    anon_token = db.Column(db.String(128), nullable=False, index=True)
    disclosure_mode = db.Column(db.String(20), default="anonymous")  # anonymous | identified
    student_real_name = db.Column(db.String(120), nullable=True)
    student_matric_no = db.Column(db.String(64), nullable=True)
    mood_summary_snapshot = db.Column(db.String(255), nullable=True)
    reason_note = db.Column(db.String(500), nullable=True)
    status = db.Column(db.String(20), default="pending", index=True)  # pending | confirmed | rescheduled | cancelled | completed
    suggested_time = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utc_now)
    updated_at = db.Column(db.DateTime, default=_utc_now, onupdate=_utc_now)

    slot = db.relationship("CounselorSlot", backref="appointments")
    chat_session = db.relationship("ChatSession", back_populates="appointment", uselist=False)


class ChatSession(db.Model):
    """Secure chat session linked to an appointment."""

    __tablename__ = "chat_sessions"

    id = db.Column(db.Integer, primary_key=True)
    appt_id = db.Column(db.Integer, db.ForeignKey("appointments.id"), nullable=False, unique=True)
    anon_token = db.Column(db.String(128), nullable=False, index=True)
    counselor_id = db.Column(db.String(64), nullable=False)
    is_identity_disclosed = db.Column(db.Boolean, default=False)
    disclosed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utc_now)

    appointment = db.relationship("Appointment", back_populates="chat_session")
    messages = db.relationship(
        "ChatMessage",
        back_populates="session",
        order_by="ChatMessage.id.asc()",
        lazy="dynamic",
    )


class ChatMessage(db.Model):
    """Individual message within a counseling chat session."""

    __tablename__ = "chat_messages"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("chat_sessions.id"), nullable=False, index=True)
    sender_role = db.Column(db.String(20), nullable=False)  # student | counselor
    content = db.Column(db.Text, nullable=False)
    sent_at = db.Column(db.DateTime, default=_utc_now)

    session = db.relationship("ChatSession", back_populates="messages")