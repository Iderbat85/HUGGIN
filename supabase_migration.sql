-- Huginn: SQLite → Supabase Postgres migration
-- Run this in the Supabase SQL Editor (Dashboard → SQL Editor → New Query)

-- 1. Vocabulary table (master word list)
CREATE TABLE IF NOT EXISTS vocabulary (
    word TEXT PRIMARY KEY,
    mongolian TEXT,
    category TEXT,
    source TEXT NOT NULL,
    page_number INTEGER,
    chapter_number INTEGER,
    example_sentence TEXT,
    difficulty INTEGER DEFAULT 0,
    semantic_group TEXT,
    distractors TEXT
);

-- 2. Vocabulary state (per-word learning progress)
CREATE TABLE IF NOT EXISTS vocabulary_state (
    word TEXT PRIMARY KEY,
    status TEXT DEFAULT 'passive',
    first_seen_date TEXT,
    first_produced_date TEXT,
    times_modeled INTEGER DEFAULT 0,
    times_produced INTEGER DEFAULT 0,
    last_seen_date TEXT,
    last_produced_date TEXT
);

-- 3. Sessions (chat session logs)
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    ended_at TEXT,
    target_words TEXT,
    words_produced TEXT,
    topics TEXT,
    mood TEXT,
    message_count INTEGER DEFAULT 0
);

-- 4. Game sessions (individual game records)
CREATE TABLE IF NOT EXISTS game_sessions (
    id TEXT PRIMARY KEY,
    chat_session_id TEXT,
    game_type TEXT NOT NULL,
    started_at TEXT NOT NULL,
    ended_at TEXT,
    score INTEGER DEFAULT 0,
    words_tested TEXT,
    words_correct TEXT,
    words_wrong TEXT,
    rounds_total INTEGER DEFAULT 0,
    rounds_correct INTEGER DEFAULT 0
);

-- 5. Game progress (aggregate stats per game type)
CREATE TABLE IF NOT EXISTS game_progress (
    game_type TEXT PRIMARY KEY,
    high_score INTEGER DEFAULT 0,
    total_plays INTEGER DEFAULT 0,
    total_words_correct INTEGER DEFAULT 0,
    total_words_tested INTEGER DEFAULT 0,
    last_played TEXT
);

-- Enable Row Level Security (disabled by default for service role access)
ALTER TABLE vocabulary ENABLE ROW LEVEL SECURITY;
ALTER TABLE vocabulary_state ENABLE ROW LEVEL SECURITY;
ALTER TABLE sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE game_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE game_progress ENABLE ROW LEVEL SECURITY;

-- Allow service role full access (backend uses service role key)
CREATE POLICY "Service role full access" ON vocabulary FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Service role full access" ON vocabulary_state FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Service role full access" ON sessions FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Service role full access" ON game_sessions FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Service role full access" ON game_progress FOR ALL USING (true) WITH CHECK (true);
