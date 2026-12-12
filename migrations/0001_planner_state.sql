CREATE TABLE IF NOT EXISTS planner_state (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  state_json TEXT NOT NULL CHECK (json_valid(state_json)),
  updated_at TEXT
);
