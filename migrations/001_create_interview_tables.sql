-- Migration: Add Interview System Tables
-- Created: 2026-02-07
-- Description: Creates tables for sequential voice interview feature

-- Table 1: Interview Sessions
CREATE TABLE IF NOT EXISTS interview_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT UNIQUE NOT NULL,
    artisan_id TEXT,  -- NULL for now, will link to auth system later
    language TEXT NOT NULL CHECK(language IN ('hi', 'kn')),
    current_question_index INTEGER DEFAULT 0,
    status TEXT DEFAULT 'in_progress' CHECK(status IN ('in_progress', 'completed', 'abandoned')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP NULL
);

-- Table 2: Interview Questions
CREATE TABLE IF NOT EXISTS interview_questions (
    id TEXT PRIMARY KEY,  -- e.g., 'subject_matter', 'special_technique'
    order_index INTEGER NOT NULL UNIQUE,
    category TEXT NOT NULL,
    english_text TEXT NOT NULL,
    hindi_text TEXT NOT NULL,
    kannada_text TEXT NOT NULL
);

-- Table 3: Interview Answers
CREATE TABLE IF NOT EXISTS interview_answers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    question_id TEXT NOT NULL,
    native_text TEXT NOT NULL,
    english_translation TEXT NOT NULL,
    confidence_score REAL NOT NULL CHECK(confidence_score >= 0.0 AND confidence_score <= 1.0),
    audio_file_path TEXT NULL,
    retry_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES interview_sessions(session_id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES interview_questions(id)
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_interview_sessions_session_id ON interview_sessions(session_id);
CREATE INDEX IF NOT EXISTS idx_interview_sessions_status ON interview_sessions(status);
CREATE INDEX IF NOT EXISTS idx_interview_answers_session_id ON interview_answers(session_id);
CREATE INDEX IF NOT EXISTS idx_interview_answers_question_id ON interview_answers(question_id);
CREATE INDEX IF NOT EXISTS idx_interview_questions_order ON interview_questions(order_index);
