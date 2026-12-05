CREATE DATABASE IF NOT EXISTS mindcampus
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE mindcampus;

-- Daily mood logs and private journals (bound to anon_token; private journals are excluded from community NLP crisis scanning)
CREATE TABLE IF NOT EXISTS mood_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    anon_token VARCHAR(128) NOT NULL,
    mood_score TINYINT NOT NULL,
    mood_tag VARCHAR(50) NOT NULL,
    journal_text TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_mood_token_time (anon_token, created_at)
);

-- Available counseling time slots
CREATE TABLE IF NOT EXISTS counselor_slots (
    slot_id INT AUTO_INCREMENT PRIMARY KEY,
    counselor_id VARCHAR(64) NOT NULL,
    counselor_name VARCHAR(100) NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    status ENUM('available', 'booked', 'blocked') NOT NULL DEFAULT 'available',
    INDEX idx_slot_status_time (status, start_time)
);

-- Counseling appointments supporting progressive identity disclosure ('anonymous' or 'identified')
CREATE TABLE IF NOT EXISTS appointments (
    appt_id INT AUTO_INCREMENT PRIMARY KEY,
    slot_id INT NOT NULL,
    anon_token VARCHAR(128) NOT NULL,
    disclosure_mode ENUM('anonymous', 'identified') NOT NULL DEFAULT 'anonymous',
    student_real_name VARCHAR(120) NULL,
    student_matric_no VARCHAR(64) NULL,
    mood_summary_snapshot VARCHAR(255) NULL,
    reason_note VARCHAR(500) NULL,
    status ENUM('pending', 'confirmed', 'rescheduled', 'cancelled', 'completed') NOT NULL DEFAULT 'pending',
    suggested_time DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_appt_slot FOREIGN KEY (slot_id) REFERENCES counselor_slots(slot_id),
    INDEX idx_appt_token (anon_token),
    INDEX idx_appt_status (status)
);

-- Secure chat sessions linked to appointments
CREATE TABLE IF NOT EXISTS chat_sessions (
    session_id INT AUTO_INCREMENT PRIMARY KEY,
    appt_id INT NOT NULL UNIQUE,
    anon_token VARCHAR(128) NOT NULL,
    counselor_id VARCHAR(64) NOT NULL,
    is_identity_disclosed BOOLEAN NOT NULL DEFAULT FALSE,
    disclosed_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_chat_appt FOREIGN KEY (appt_id) REFERENCES appointments(appt_id)
);

-- Secure chat messages
CREATE TABLE IF NOT EXISTS chat_messages (
    msg_id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    sender_role ENUM('student', 'counselor') NOT NULL,
    content TEXT NOT NULL,
    sent_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_msg_session FOREIGN KEY (session_id) REFERENCES chat_sessions(session_id),
    INDEX idx_msg_session_time (session_id, sent_at)
);

-- Sample counselor slots for local testing
INSERT INTO counselor_slots (counselor_id, counselor_name, start_time, end_time, status)
VALUES
    ('CNSL-01', 'Dr. Aina Rahman', DATE_ADD(NOW(), INTERVAL 1 DAY), DATE_ADD(DATE_ADD(NOW(), INTERVAL 1 DAY), INTERVAL 1 HOUR), 'available'),
    ('CNSL-02', 'Mr. Daniel Lim', DATE_ADD(NOW(), INTERVAL 2 DAY), DATE_ADD(DATE_ADD(NOW(), INTERVAL 2 DAY), INTERVAL 1 HOUR), 'available');