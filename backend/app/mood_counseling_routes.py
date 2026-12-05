"""Routes and business logic for Mood Tracking and Counseling Appointments."""

from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request

from .models import db
from .mood_counseling_models import (
    Appointment,
    ChatMessage,
    ChatSession,
    CounselorSlot,
    MoodLog,
)

bp = Blueprint("mood_counseling", __name__)


def _resolve_anon_token(body=None):
    header_token = (request.headers.get("X-Anon-Token") or "").strip()
    if header_token:
        return header_token
    query_token = (request.args.get("anon_token") or "").strip()
    if query_token:
        return query_token
    if isinstance(body, dict):
        body_token = (body.get("anon_token") or "").strip()
        if body_token:
            return body_token
    return ""


def _resolve_role():
    header_role = (request.headers.get("X-Role") or "").strip().lower()
    query_role = (request.args.get("role") or "").strip().lower()
    return query_role or header_role or "student"


def evaluate_low_mood_referral(logs_asc):
    """Evaluate sustained low mood (mood_score <= 2)."""
    if len(logs_asc) < 3:
        return {
            "triggered": False,
            "reason": "insufficient_logs",
            "low_count": 0,
            "max_consecutive_low": 0,
            "summary": "Not enough mood logs yet to assess a sustained trend.",
        }

    low_count = 0
    streak = 0
    max_streak = 0

    for item in logs_asc:
        score = int(item.mood_score)
        if score <= 2:
            low_count += 1
            streak += 1
            if streak > max_streak:
                max_streak = streak
        else:
            streak = 0

    triggered = (max_streak >= 3) or (low_count >= 4)
    avg_score = round(sum(int(x.mood_score) for x in logs_asc) / len(logs_asc), 1)

    return {
        "triggered": triggered,
        "reason": "sustained_low_mood" if triggered else "within_normal_range",
        "low_count": low_count,
        "max_consecutive_low": max_streak,
        "average_score": avg_score,
        "summary": (
            f"Last {len(logs_asc)} logs: avg {avg_score}/5, "
            f"low count {low_count}, max low streak {max_streak}."
        ),
    }


@bp.post("/mood/logs")
def create_mood_log():
    body = request.get_json(silent=True) or {}
    anon_token = _resolve_anon_token(body)
    mood_score = body.get("mood_score")
    mood_tag = (body.get("mood_tag") or "").strip()
    journal_text = body.get("journal_text")

    if not anon_token:
        return jsonify(error="anon_token or X-Anon-Token is required"), 400
    if mood_score is None or not mood_tag:
        return jsonify(error="mood_score and mood_tag are required"), 400

    try:
        mood_score = int(mood_score)
    except (ValueError, TypeError):
        return jsonify(error="mood_score must be an integer"), 400

    if mood_score < 1 or mood_score > 5:
        return jsonify(error="mood_score must be between 1 and 5"), 400

    log = MoodLog(
        anon_token=anon_token,
        mood_score=mood_score,
        mood_tag=mood_tag,
        journal_text=journal_text,
    )
    db.session.add(log)
    db.session.commit()

    return jsonify(
        id=log.id,
        mood_score=log.mood_score,
        mood_tag=log.mood_tag,
        created_at=log.created_at.isoformat() if log.created_at else None,
    ), 201


@bp.get("/mood/trend")
def get_mood_trend():
    anon_token = _resolve_anon_token()
    if not anon_token:
        return jsonify(error="anon_token or X-Anon-Token is required"), 400

    try:
        days = int(request.args.get("days", 7))
    except (ValueError, TypeError):
        days = 7
    days = max(1, min(days, 90))

    since_dt = datetime.utcnow() - timedelta(days=days)
    logs = (
        MoodLog.query.filter(
            MoodLog.anon_token == anon_token,
            MoodLog.created_at >= since_dt,
        )
        .order_by(MoodLog.created_at.asc(), MoodLog.id.asc())
        .all()
    )

    referral = evaluate_low_mood_referral(logs)
    return jsonify(
        days=days,
        logs=[
            {
                "id": item.id,
                "mood_score": item.mood_score,
                "mood_tag": item.mood_tag,
                "journal_text": item.journal_text,
                "created_at": item.created_at.isoformat() if item.created_at else None,
            }
            for item in logs
        ],
        referral_check=referral,
    ), 200


@bp.get("/counseling/slots")
def get_available_slots():
    slots = (
        CounselorSlot.query.filter_by(status="available")
        .order_by(CounselorSlot.start_time.asc(), CounselorSlot.id.asc())
        .all()
    )
    return jsonify(
        slots=[
            {
                "id": s.id,
                "counselor_id": s.counselor_id,
                "counselor_name": s.counselor_name,
                "start_time": s.start_time.isoformat() if s.start_time else None,
                "end_time": s.end_time.isoformat() if s.end_time else None,
                "status": s.status,
            }
            for s in slots
        ]
    ), 200


@bp.post("/counseling/appointments")
def create_appointment():
    body = request.get_json(silent=True) or {}
    anon_token = _resolve_anon_token(body)
    slot_id = body.get("slot_id")
    disclosure_mode = (body.get("disclosure_mode") or "anonymous").strip().lower()
    reason_note = (body.get("reason_note") or "").strip()
    student_real_name = (body.get("student_real_name") or "").strip()
    student_matric_no = (body.get("student_matric_no") or "").strip()

    if not anon_token or not slot_id:
        return jsonify(error="anon_token and slot_id are required"), 400
    if disclosure_mode not in ("anonymous", "identified"):
        return jsonify(error="disclosure_mode must be 'anonymous' or 'identified'"), 400
    if disclosure_mode == "identified" and (not student_real_name or not student_matric_no):
        return jsonify(error="student_real_name and student_matric_no are required for identified booking"), 400

    slot = CounselorSlot.query.get(slot_id)
    if not slot:
        return jsonify(error="Counseling slot not found"), 404
    if slot.status != "available":
        return jsonify(error="Counseling slot is no longer available"), 409

    since_7d = datetime.utcnow() - timedelta(days=7)
    recent_logs = (
        MoodLog.query.filter(
            MoodLog.anon_token == anon_token,
            MoodLog.created_at >= since_7d,
        )
        .order_by(MoodLog.created_at.asc(), MoodLog.id.asc())
        .all()
    )
    mood_summary = evaluate_low_mood_referral(recent_logs)["summary"]

    appt = Appointment(
        slot_id=slot.id,
        anon_token=anon_token,
        disclosure_mode=disclosure_mode,
        student_real_name=student_real_name if disclosure_mode == "identified" else None,
        student_matric_no=student_matric_no if disclosure_mode == "identified" else None,
        mood_summary_snapshot=mood_summary,
        reason_note=reason_note,
        status="pending",
    )
    slot.status = "booked"
    db.session.add(appt)
    db.session.flush()

    session = ChatSession(
        appt_id=appt.id,
        anon_token=anon_token,
        counselor_id=slot.counselor_id,
        is_identity_disclosed=(disclosure_mode == "identified"),
        disclosed_at=datetime.utcnow() if disclosure_mode == "identified" else None,
    )
    db.session.add(session)
    db.session.commit()

    return jsonify(
        id=appt.id,
        session_id=session.id,
        disclosure_mode=appt.disclosure_mode,
        status=appt.status,
        mood_summary_snapshot=appt.mood_summary_snapshot,
    ), 201


@bp.get("/counseling/appointments")
def list_appointments():
    role = _resolve_role()
    anon_token = _resolve_anon_token()

    if role == "counselor":
        appts = Appointment.query.order_by(Appointment.created_at.desc(), Appointment.id.desc()).all()
    else:
        if not anon_token:
            return jsonify(error="anon_token or X-Anon-Token is required"), 400
        appts = (
            Appointment.query.filter_by(anon_token=anon_token)
            .order_by(Appointment.created_at.desc(), Appointment.id.desc())
            .all()
        )

    items = []
    for a in appts:
        session = a.chat_session
        is_disclosed = bool(session.is_identity_disclosed) if session else False
        revealed = (a.disclosure_mode == "identified") or is_disclosed

        if role == "counselor" and revealed:
            student_info = {
                "identity_type": "identified",
                "display_name": a.student_real_name or f"Student ({a.anon_token[:8]})",
                "matric_no": a.student_matric_no,
            }
        else:
            student_info = {
                "identity_type": "anonymous",
                "display_name": f"Anonymous Student ({a.anon_token[:8]})",
                "matric_no": None,
            }

        items.append(
            {
                "id": a.id,
                "session_id": session.id if session else None,
                "slot_id": a.slot_id,
                "counselor_name": a.slot.counselor_name if a.slot else None,
                "start_time": a.slot.start_time.isoformat() if a.slot and a.slot.start_time else None,
                "end_time": a.slot.end_time.isoformat() if a.slot and a.slot.end_time else None,
                "disclosure_mode": a.disclosure_mode,
                "is_identity_disclosed": is_disclosed,
                "mood_summary_snapshot": a.mood_summary_snapshot,
                "reason_note": a.reason_note,
                "status": a.status,
                "suggested_time": a.suggested_time.isoformat() if a.suggested_time else None,
                "student_info": student_info,
            }
        )

    return jsonify(appointments=items), 200


@bp.route("/counseling/appointments/<int:appt_id>/status", methods=["PATCH", "POST"])
def update_appointment_status(appt_id):
    body = request.get_json(silent=True) or {}
    new_status = (body.get("status") or "").strip().lower()
    suggested_raw = body.get("suggested_time")

    if new_status not in ("confirmed", "rescheduled", "cancelled", "completed"):
        return jsonify(error="Invalid status"), 400

    appt = Appointment.query.get(appt_id)
    if not appt:
        return jsonify(error="Appointment not found"), 404

    appt.status = new_status
    if suggested_raw:
        try:
            appt.suggested_time = datetime.fromisoformat(str(suggested_raw))
        except ValueError:
            return jsonify(error="Invalid suggested_time ISO format"), 400

    if new_status == "cancelled" and appt.slot:
        appt.slot.status = "available"

    db.session.commit()
    return jsonify(id=appt.id, status=appt.status), 200


@bp.post("/counseling/chat/<int:session_id>/disclose-identity")
def disclose_chat_identity(session_id):
    body = request.get_json(silent=True) or {}
    anon_token = _resolve_anon_token(body)
    student_real_name = (body.get("student_real_name") or "").strip()
    student_matric_no = (body.get("student_matric_no") or "").strip()

    if not anon_token or not student_real_name or not student_matric_no:
        return jsonify(error="anon_token, student_real_name, and student_matric_no are required"), 400

    session = ChatSession.query.get(session_id)
    if not session:
        return jsonify(error="Chat session not found"), 404
    if session.anon_token != anon_token:
        return jsonify(error="Token mismatch for this chat session"), 403

    session.is_identity_disclosed = True
    session.disclosed_at = datetime.utcnow()

    appt = Appointment.query.get(session.appt_id)
    if appt:
        appt.student_real_name = student_real_name
        appt.student_matric_no = student_matric_no

    db.session.commit()
    return jsonify(session_id=session.id, is_identity_disclosed=True), 200


@bp.get("/counseling/chat/<int:session_id>/messages")
def get_chat_messages(session_id):
    session = ChatSession.query.get(session_id)
    if not session:
        return jsonify(error="Chat session not found"), 404

    messages = session.messages.all()
    return jsonify(
        session_id=session.id,
        is_identity_disclosed=bool(session.is_identity_disclosed),
        messages=[
            {
                "id": m.id,
                "sender_role": m.sender_role,
                "content": m.content,
                "sent_at": m.sent_at.isoformat() if m.sent_at else None,
            }
            for m in messages
        ],
    ), 200


@bp.post("/counseling/chat/<int:session_id>/messages")
def post_chat_message(session_id):
    body = request.get_json(silent=True) or {}
    sender_role = (body.get("sender_role") or "").strip().lower()
    content = (body.get("content") or "").strip()

    if sender_role not in ("student", "counselor") or not content:
        return jsonify(error="Valid sender_role and non-empty content are required"), 400

    session = ChatSession.query.get(session_id)
    if not session:
        return jsonify(error="Chat session not found"), 404

    msg = ChatMessage(
        session_id=session.id,
        sender_role=sender_role,
        content=content,
    )
    db.session.add(msg)
    db.session.commit()

    return jsonify(
        id=msg.id,
        session_id=session.id,
        sender_role=msg.sender_role,
        content=msg.content,
        sent_at=msg.sent_at.isoformat() if msg.sent_at else None,
    ), 201