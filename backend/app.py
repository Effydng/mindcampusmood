import os
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
from flask_cors import CORS
import pymysql
from pymysql.cursors import DictCursor

app = Flask(__name__)
CORS(app)  # 允许 Flutter Web / 咨询师 Web 端跨域调用


def get_db_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", "222222333Hh."),
        database=os.getenv("DB_NAME", "mindcampus"),
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=True,
    )


def api_response(code=200, message="success", data=None):
    return jsonify({"code": code, "message": message, "data": data}), code


def evaluate_low_mood_referral(logs_asc):
    """
    Evaluate sustained low mood (mood_score <= 2):
    - Require at least 3 logs before evaluating trend to avoid single-log noise.
    - Trigger counseling referral if consecutive low-mood logs >= 3
      or total low-mood logs in the window >= 4.
    """
    if len(logs_asc) < 3:
        return {
            "triggered": False,
            "reason": "insufficient_logs",
            "low_days_count": 0,
            "max_consecutive_low_days": 0,
            "summary": "Not enough mood logs yet to evaluate a trend. Keep checking in daily.",
        }

    low_days_count = 0
    consecutive_low = 0
    max_consecutive_low = 0

    for item in logs_asc:
        score = int(item["mood_score"])
        if score <= 2:
            low_days_count += 1
            consecutive_low += 1
            if consecutive_low > max_consecutive_low:
                max_consecutive_low = consecutive_low
        else:
            consecutive_low = 0

    triggered = (max_consecutive_low >= 3) or (low_days_count >= 4)
    avg_score = round(sum(int(x["mood_score"]) for x in logs_asc) / len(logs_asc), 1)

    return {
        "triggered": triggered,
        "reason": "sustained_low_mood" if triggered else "within_normal_range",
        "low_days_count": low_days_count,
        "max_consecutive_low_days": max_consecutive_low,
        "average_score": avg_score,
        "summary": (
            f"Last {len(logs_asc)} logs: avg mood {avg_score}/5, "
            f"low mood count {low_days_count}, max low streak {max_consecutive_low}."
        ),
    }


@app.get("/api/v1/health")
def health_check():
    return api_response(200, "MindCampus Counseling & Mood API is running")


# 1. 提交每日情绪记录与私人日记
@app.post("/api/v1/mood/logs")
def create_mood_log():
    body = request.get_json(silent=True) or {}
    anon_token = (body.get("anon_token") or "").strip()
    mood_score = body.get("mood_score")
    mood_tag = (body.get("mood_tag") or "").strip()
    journal_text = body.get("journal_text")

    if not anon_token or mood_score is None or not mood_tag:
        return api_response(400, "anon_token, mood_score, and mood_tag are required")

    try:
        mood_score = int(mood_score)
    except ValueError:
        return api_response(400, "mood_score must be an integer between 1 and 5")

    if mood_score < 1 or mood_score > 5:
        return api_response(400, "mood_score must be between 1 and 5")

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO mood_logs (anon_token, mood_score, mood_tag, journal_text)
                VALUES (%s, %s, %s, %s)
                """,
                (anon_token, mood_score, mood_tag, journal_text),
            )
            log_id = cursor.lastrowid
    finally:
        conn.close()

    return api_response(201, "Mood log saved", {"log_id": log_id})


# 2. 获取情绪趋势与低落触发评估
@app.get("/api/v1/mood/trend")
def get_mood_trend():
    anon_token = (request.args.get("anon_token") or "").strip()
    days = int(request.args.get("days", 7))
    if not anon_token:
        return api_response(400, "anon_token is required")

    since_dt = datetime.now() - timedelta(days=days)
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT log_id, mood_score, mood_tag, journal_text, created_at
                FROM mood_logs
                WHERE anon_token = %s AND created_at >= %s
                ORDER BY created_at ASC
                """,
                (anon_token, since_dt),
            )
            rows = cursor.fetchall()
    finally:
        conn.close()

    referral = evaluate_low_mood_referral(rows)
    formatted_logs = [
        {
            "log_id": r["log_id"],
            "mood_score": r["mood_score"],
            "mood_tag": r["mood_tag"],
            "journal_text": r["journal_text"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
        }
        for r in rows
    ]

    return api_response(
        200,
        "Mood trend loaded",
        {
            "days": days,
            "logs": formatted_logs,
            "referral_check": referral,
        },
    )


# 3. 查询可预约咨询时段
@app.get("/api/v1/counseling/slots")
def list_available_slots():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT slot_id, counselor_id, counselor_name, start_time, end_time, status
                FROM counselor_slots
                WHERE status = 'available'
                ORDER BY start_time ASC
                """
            )
            slots = cursor.fetchall()
    finally:
        conn.close()

    for s in slots:
        s["start_time"] = s["start_time"].isoformat() if s["start_time"] else None
        s["end_time"] = s["end_time"].isoformat() if s["end_time"] else None

    return api_response(200, "Available slots loaded", {"slots": slots})


# 4. 学生创建预约（支持 anonymous 或 identified）
@app.post("/api/v1/counseling/appointments")
def create_appointment():
    body = request.get_json(silent=True) or {}
    slot_id = body.get("slot_id")
    anon_token = (body.get("anon_token") or "").strip()
    disclosure_mode = body.get("disclosure_mode", "anonymous")
    reason_note = (body.get("reason_note") or "").strip()
    student_real_name = body.get("student_real_name")
    student_matric_no = body.get("student_matric_no")

    if not slot_id or not anon_token:
        return api_response(400, "slot_id and anon_token are required")

    if disclosure_mode not in ("anonymous", "identified"):
        return api_response(400, "disclosure_mode must be anonymous or identified")

    if disclosure_mode == "identified" and (not student_real_name or not student_matric_no):
        return api_response(400, "Real name and matric no are required for identified booking")

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM counselor_slots WHERE slot_id = %s", (slot_id,))
            slot = cursor.fetchone()
            if not slot:
                return api_response(404, "Slot not found")
            if slot["status"] != "available":
                return api_response(409, "Slot is no longer available")

            # 生成近7天情绪摘要快照
            since_7d = datetime.now() - timedelta(days=7)
            cursor.execute(
                """
                SELECT mood_score, created_at
                FROM mood_logs
                WHERE anon_token = %s AND created_at >= %s
                ORDER BY created_at ASC
                """,
                (anon_token, since_7d),
            )
            recent_logs = cursor.fetchall()
            mood_summary = evaluate_low_mood_referral(recent_logs)["summary"]

            # 匿名预约时不保存真实姓名与学号
            real_name_to_save = student_real_name if disclosure_mode == "identified" else None
            matric_no_to_save = student_matric_no if disclosure_mode == "identified" else None

            cursor.execute(
                """
                INSERT INTO appointments (
                    slot_id, anon_token, disclosure_mode,
                    student_real_name, student_matric_no,
                    mood_summary_snapshot, reason_note, status
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, 'pending')
                """,
                (
                    slot_id,
                    anon_token,
                    disclosure_mode,
                    real_name_to_save,
                    matric_no_to_save,
                    mood_summary,
                    reason_note,
                ),
            )
            appt_id = cursor.lastrowid

            cursor.execute(
                "UPDATE counselor_slots SET status = 'booked' WHERE slot_id = %s",
                (slot_id,),
            )

            cursor.execute(
                """
                INSERT INTO chat_sessions (appt_id, anon_token, counselor_id, is_identity_disclosed)
                VALUES (%s, %s, %s, %s)
                """,
                (appt_id, anon_token, slot["counselor_id"], disclosure_mode == "identified"),
            )
            session_id = cursor.lastrowid
    finally:
        conn.close()

    return api_response(
        201,
        "Appointment created",
        {
            "appt_id": appt_id,
            "session_id": session_id,
            "disclosure_mode": disclosure_mode,
            "mood_summary_snapshot": mood_summary,
        },
    )


# 5. 咨询师/学生查看预约列表（咨询师端严格遵守渐进式身份披露）
@app.get("/api/v1/counseling/appointments")
def list_appointments():
    role = request.args.get("role", "student")
    anon_token = (request.args.get("anon_token") or "").strip()

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            if role == "counselor":
                cursor.execute(
                    """
                    SELECT a.*, s.counselor_name, s.start_time, s.end_time, cs.session_id, cs.is_identity_disclosed
                    FROM appointments a
                    JOIN counselor_slots s ON a.slot_id = s.slot_id
                    LEFT JOIN chat_sessions cs ON a.appt_id = cs.appt_id
                    ORDER BY a.created_at DESC
                    """
                )
            else:
                if not anon_token:
                    return api_response(400, "anon_token is required for student role")
                cursor.execute(
                    """
                    SELECT a.*, s.counselor_name, s.start_time, s.end_time, cs.session_id, cs.is_identity_disclosed
                    FROM appointments a
                    JOIN counselor_slots s ON a.slot_id = s.slot_id
                    LEFT JOIN chat_sessions cs ON a.appt_id = cs.appt_id
                    WHERE a.anon_token = %s
                    ORDER BY a.created_at DESC
                    """,
                    (anon_token,),
                )
            items = cursor.fetchall()
    finally:
        conn.close()

    result = []
    for row in items:
        can_see_real_identity = (
            row["disclosure_mode"] == "identified" or bool(row["is_identity_disclosed"])
        )
        display_student = (
            {
                "identity_type": "identified",
                "display_name": row["student_real_name"] or f"Student ({row['anon_token'][:8]})",
                "matric_no": row["student_matric_no"],
            }
            if can_see_real_identity and role == "counselor"
            else {
                "identity_type": "anonymous",
                "display_name": f"Anonymous Student ({row['anon_token'][:8]})",
                "matric_no": None,
            }
        )
        result.append(
            {
                "appt_id": row["appt_id"],
                "session_id": row["session_id"],
                "slot_id": row["slot_id"],
                "counselor_name": row["counselor_name"],
                "start_time": row["start_time"].isoformat() if row["start_time"] else None,
                "end_time": row["end_time"].isoformat() if row["end_time"] else None,
                "disclosure_mode": row["disclosure_mode"],
                "is_identity_disclosed": bool(row["is_identity_disclosed"]),
                "mood_summary_snapshot": row["mood_summary_snapshot"],
                "reason_note": row["reason_note"],
                "status": row["status"],
                "suggested_time": row["suggested_time"].isoformat() if row["suggested_time"] else None,
                "student_info": display_student,
            }
        )

    return api_response(200, "Appointments loaded", {"appointments": result})


# 6. 咨询师确认预约或建议改期
@app.patch("/api/v1/counseling/appointments/<int:appt_id>/status")
def update_appointment_status(appt_id):
    body = request.get_json(silent=True) or {}
    new_status = body.get("status")
    suggested_time = body.get("suggested_time")

    if new_status not in ("confirmed", "rescheduled", "cancelled", "completed"):
        return api_response(400, "Invalid status")

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM appointments WHERE appt_id = %s", (appt_id,))
            appt = cursor.fetchone()
            if not appt:
                return api_response(404, "Appointment not found")

            cursor.execute(
                """
                UPDATE appointments
                SET status = %s, suggested_time = %s
                WHERE appt_id = %s
                """,
                (new_status, suggested_time, appt_id),
            )

            # 如果取消预约，释放时段
            if new_status == "cancelled":
                cursor.execute(
                    "UPDATE counselor_slots SET status = 'available' WHERE slot_id = %s",
                    (appt["slot_id"],),
                )
    finally:
        conn.close()

    return api_response(200, "Appointment status updated", {"appt_id": appt_id, "status": new_status})


# 7. 学生在聊天过程中按需披露真实身份
@app.post("/api/v1/counseling/chat/<int:session_id>/disclose-identity")
def disclose_identity_in_chat(session_id):
    body = request.get_json(silent=True) or {}
    anon_token = (body.get("anon_token") or "").strip()
    student_real_name = (body.get("student_real_name") or "").strip()
    student_matric_no = (body.get("student_matric_no") or "").strip()

    if not anon_token or not student_real_name or not student_matric_no:
        return api_response(400, "anon_token, student_real_name, and student_matric_no are required")

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM chat_sessions WHERE session_id = %s", (session_id,))
            session = cursor.fetchone()
            if not session:
                return api_response(404, "Chat session not found")
            if session["anon_token"] != anon_token:
                return api_response(403, "Token mismatch")

            now_dt = datetime.now()
            cursor.execute(
                """
                UPDATE chat_sessions
                SET is_identity_disclosed = TRUE, disclosed_at = %s
                WHERE session_id = %s
                """,
                (now_dt, session_id),
            )
            cursor.execute(
                """
                UPDATE appointments
                SET student_real_name = %s, student_matric_no = %s
                WHERE appt_id = %s
                """,
                (student_real_name, student_matric_no, session["appt_id"]),
            )
    finally:
        conn.close()

    return api_response(200, "Identity disclosed in chat session", {"session_id": session_id, "is_identity_disclosed": True})


# 8. 获取与发送安全聊天消息
@app.get("/api/v1/counseling/chat/<int:session_id>/messages")
def get_chat_messages(session_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT msg_id, sender_role, content, sent_at
                FROM chat_messages
                WHERE session_id = %s
                ORDER BY sent_at ASC, msg_id ASC
                """,
                (session_id,),
            )
            msgs = cursor.fetchall()
    finally:
        conn.close()

    for m in msgs:
        m["sent_at"] = m["sent_at"].isoformat() if m["sent_at"] else None

    return api_response(200, "Messages loaded", {"messages": msgs})


@app.post("/api/v1/counseling/chat/<int:session_id>/messages")
def send_chat_message(session_id):
    body = request.get_json(silent=True) or {}
    sender_role = body.get("sender_role")
    content = (body.get("content") or "").strip()

    if sender_role not in ("student", "counselor") or not content:
        return api_response(400, "Valid sender_role and non-empty content are required")

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT session_id FROM chat_sessions WHERE session_id = %s", (session_id,))
            if not cursor.fetchone():
                return api_response(404, "Chat session not found")

            cursor.execute(
                """
                INSERT INTO chat_messages (session_id, sender_role, content)
                VALUES (%s, %s, %s)
                """,
                (session_id, sender_role, content),
            )
            msg_id = cursor.lastrowid
    finally:
        conn.close()

    return api_response(201, "Message sent", {"msg_id": msg_id})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)