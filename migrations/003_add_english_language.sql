DROP TABLE IF EXISTS interview_sessions_new;

CREATE TABLE IF NOT EXISTS interview_sessions_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT UNIQUE NOT NULL,
    artisan_id TEXT, 
    language TEXT NOT NULL CHECK(language IN ('hi', 'kn', 'en')),
    current_question_index INTEGER DEFAULT 0,
    status TEXT DEFAULT 'in_progress' CHECK(status IN ('in_progress', 'completed', 'abandoned')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP NULL
);

INSERT INTO interview_sessions_new SELECT * FROM interview_sessions;

DROP TABLE interview_sessions;

ALTER TABLE interview_sessions_new RENAME TO interview_sessions;
