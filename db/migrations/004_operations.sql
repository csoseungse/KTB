ALTER TABLE requests ADD COLUMN notify_email TEXT;
ALTER TABLE candidates ADD COLUMN analysis TEXT;
ALTER TABLE candidates ADD COLUMN reviewed_by INTEGER REFERENCES users(id);
ALTER TABLE candidates ADD COLUMN reviewed_at TEXT;
CREATE TABLE reports(
 request_id INTEGER PRIMARY KEY REFERENCES requests(id),
 body TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE notifications(
 id INTEGER PRIMARY KEY,
 request_id INTEGER NOT NULL REFERENCES requests(id),
 event TEXT NOT NULL,
 recipient TEXT NOT NULL,
 attempts INTEGER NOT NULL DEFAULT 0,
 next_try INTEGER NOT NULL DEFAULT 0,
 sent_at TEXT,
 last_error TEXT
);
CREATE INDEX mail_queue ON notifications(sent_at,next_try);
CREATE TABLE operations(name TEXT PRIMARY KEY, result TEXT NOT NULL, updated_at TEXT NOT NULL);
PRAGMA user_version=4;
