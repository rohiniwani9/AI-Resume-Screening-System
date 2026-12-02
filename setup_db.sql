-- Run this script in MySQL to set up the database
CREATE DATABASE IF NOT EXISTS resume_screening CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE resume_screening;

-- Table is created automatically by SQLAlchemy on startup.
-- This file is for reference or manual setup.

CREATE TABLE IF NOT EXISTS screening_results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    candidate_name VARCHAR(255) NOT NULL,
    experience VARCHAR(100),
    matched_skills TEXT,
    missing_skills TEXT,
    score FLOAT,
    strengths TEXT,
    weaknesses TEXT,
    final_decision VARCHAR(50),
    justification TEXT,
    job_description TEXT,
    required_skills TEXT,
    resume_filename VARCHAR(255),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_created_at (created_at),
    INDEX idx_final_decision (final_decision)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
