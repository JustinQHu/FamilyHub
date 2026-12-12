CREATE TABLE users (
  id TEXT PRIMARY KEY,
  email TEXT NOT NULL UNIQUE,
  created_at INTEGER NOT NULL
);

CREATE TABLE families (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  created_at INTEGER NOT NULL
);

CREATE TABLE family_memberships (
  family_id TEXT NOT NULL REFERENCES families(id),
  user_id TEXT NOT NULL REFERENCES users(id),
  role TEXT NOT NULL CHECK (role IN ('owner', 'member')),
  PRIMARY KEY (family_id, user_id)
);

CREATE INDEX family_memberships_user ON family_memberships(user_id);

CREATE TABLE family_sessions (
  token_hash TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id),
  active_family_id TEXT REFERENCES families(id),
  expires_at INTEGER NOT NULL
);

CREATE INDEX family_sessions_expiry ON family_sessions(expires_at);

CREATE TABLE email_tokens (
  token_hash TEXT PRIMARY KEY,
  email TEXT NOT NULL,
  family_id TEXT REFERENCES families(id),
  expires_at INTEGER NOT NULL
);

CREATE INDEX email_tokens_expiry ON email_tokens(expires_at);

CREATE TABLE auth_rate_limits (
  key TEXT PRIMARY KEY,
  window_start INTEGER NOT NULL,
  attempts INTEGER NOT NULL
);

CREATE INDEX auth_rate_limits_window ON auth_rate_limits(window_start);

CREATE TABLE family_planners (
  family_id TEXT PRIMARY KEY REFERENCES families(id),
  state_json TEXT NOT NULL CHECK (json_valid(state_json)),
  updated_at TEXT
);
