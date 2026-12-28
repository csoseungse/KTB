CREATE TABLE users(
  id INTEGER PRIMARY KEY,
  username TEXT NOT NULL UNIQUE,
  salt BLOB NOT NULL,
  password_hash BLOB NOT NULL,
  role TEXT NOT NULL CHECK(role IN ('customer','admin'))
);
CREATE TABLE sessions(
  digest BLOB PRIMARY KEY NOT NULL,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires INTEGER NOT NULL
);
CREATE INDEX session_expiry ON sessions(expires);
ALTER TABLE requests ADD COLUMN owner_id INTEGER REFERENCES users(id);
ALTER TABLE requests ADD COLUMN stage TEXT NOT NULL DEFAULT 'received'
  CHECK(stage IN ('received','researching','ready'));
CREATE INDEX request_owner ON requests(owner_id,id);
PRAGMA user_version=3;
