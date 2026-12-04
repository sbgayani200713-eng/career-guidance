-- CareerPath MySQL Schema
-- Verified Indian & Telangana Post-10th Career Guidance Database

CREATE DATABASE IF NOT EXISTS careerpath_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE careerpath_db;

-- 1. Education Pathways after 10th Standard
CREATE TABLE IF NOT EXISTS pathways (
    id INT AUTO_INCREMENT PRIMARY KEY,
    slug VARCHAR(64) NOT NULL UNIQUE,
    code VARCHAR(32) NOT NULL,
    name VARCHAR(150) NOT NULL,
    category ENUM('Intermediate', 'Polytechnic Diploma', 'ITI & Vocational') NOT NULL,
    duration VARCHAR(60) NOT NULL,
    eligibility TEXT NOT NULL,
    core_subjects TEXT NOT NULL,
    further_study_options TEXT NOT NULL,
    entrance_exams VARCHAR(255) NOT NULL,
    telangana_notes TEXT NOT NULL,
    official_portal_name VARCHAR(150) NOT NULL,
    official_portal_url VARCHAR(255) NOT NULL,
    is_verified BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Career Exploration Directory
CREATE TABLE IF NOT EXISTS careers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    slug VARCHAR(80) NOT NULL UNIQUE,
    title VARCHAR(150) NOT NULL,
    domain ENUM(
        'Engineering',
        'Medicine',
        'Commerce',
        'Law',
        'Design',
        'Government Jobs',
        'Agriculture',
        'Technology',
        'Creative Careers'
    ) NOT NULL,
    recommended_10th_pathway VARCHAR(180) NOT NULL,
    qualifications TEXT NOT NULL,
    key_skills TEXT NOT NULL,
    entrance_exams VARCHAR(255) NOT NULL,
    career_opportunities TEXT NOT NULL,
    telangana_pathway_note TEXT NOT NULL,
    official_source_name VARCHAR(150) NOT NULL,
    official_source_url VARCHAR(255) NOT NULL,
    is_verified BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 3. Verified College & Institution Explorer
CREATE TABLE IF NOT EXISTS colleges (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    state VARCHAR(80) NOT NULL,
    district VARCHAR(80) NOT NULL,
    institution_type ENUM('Government', 'Autonomous / National', 'State University / Aided') NOT NULL,
    course_stream VARCHAR(120) NOT NULL,
    courses_offered TEXT NOT NULL,
    eligibility TEXT NOT NULL,
    admission_mode VARCHAR(200) NOT NULL,
    fee_information VARCHAR(255) NOT NULL,
    telangana_highlight BOOLEAN NOT NULL DEFAULT FALSE,
    official_website VARCHAR(255) NOT NULL,
    admission_portal_url VARCHAR(255) NOT NULL,
    verification_source VARCHAR(180) NOT NULL,
    is_verified BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_colleges_state_district (state, district),
    INDEX idx_colleges_stream (course_stream)
) ENGINE=InnoDB;

-- 4. Verified Scholarship Finder
CREATE TABLE IF NOT EXISTS scholarships (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    provider_type ENUM('Telangana State Government', 'Central Government', 'Statutory / Board', 'Private / CSR') NOT NULL,
    provider_name VARCHAR(180) NOT NULL,
    education_level VARCHAR(120) NOT NULL,
    eligibility_summary TEXT NOT NULL,
    income_limit VARCHAR(150) NOT NULL,
    benefit_summary VARCHAR(200) NOT NULL,
    application_window VARCHAR(180) NOT NULL,
    official_portal_name VARCHAR(150) NOT NULL,
    official_url VARCHAR(255) NOT NULL,
    is_verified BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_scholarships_type (provider_type)
) ENGINE=InnoDB;

-- 5. AI Career Assessment Submissions (Stores user inputs + clearly marked AI output)
CREATE TABLE IF NOT EXISTS assessment_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_name VARCHAR(100) NULL,
    state_region VARCHAR(80) NOT NULL DEFAULT 'Telangana',
    interests_json JSON NOT NULL,
    favorite_subjects_json JSON NOT NULL,
    strengths_json JSON NOT NULL,
    work_style VARCHAR(80) NOT NULL,
    financial_preference VARCHAR(100) NOT NULL,
    ambition_note TEXT NULL,
    ai_recommendations_json JSON NOT NULL,
    generation_mode ENUM('gemini_ai', 'rule_based_fallback') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 6. AI Career Chatbot Logs
CREATE TABLE IF NOT EXISTS chat_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_token VARCHAR(64) NOT NULL,
    user_message TEXT NOT NULL,
    bot_reply TEXT NOT NULL,
    generation_mode ENUM('gemini_ai', 'rule_based_fallback') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_chat_session (session_token)
) ENGINE=InnoDB;
