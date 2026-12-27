CREATE TABLE requests(id INTEGER PRIMARY KEY, product TEXT NOT NULL, country TEXT NOT NULL, criteria TEXT NOT NULL);
CREATE TABLE candidates(id INTEGER PRIMARY KEY, request_id INTEGER NOT NULL REFERENCES requests, name TEXT NOT NULL, domain TEXT NOT NULL, UNIQUE(request_id,domain));
CREATE TABLE evidence(id INTEGER PRIMARY KEY, candidate_id INTEGER NOT NULL REFERENCES candidates, url TEXT NOT NULL, checked_at TEXT NOT NULL, finding TEXT NOT NULL);
CREATE TABLE assessments(candidate_id INTEGER PRIMARY KEY REFERENCES candidates, verdict TEXT NOT NULL, reason TEXT NOT NULL);
CREATE TABLE consents(id INTEGER PRIMARY KEY, candidate_id INTEGER NOT NULL REFERENCES candidates, party TEXT NOT NULL CHECK(party IN ('client','candidate')), scope TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('approved','revoked')), recorded_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX consent_history ON consents(candidate_id,scope,party,id);
PRAGMA user_version=1;
