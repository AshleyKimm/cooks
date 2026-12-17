-- Every time someone takes the food type quiz: the result and when. users.food_type stays the one shown on the
-- profile picture (it can be taken off the profile while the history stays, and the history can be cleared).
CREATE TABLE IF NOT EXISTS food_type_results (
  id        INTEGER PRIMARY KEY,
  user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  code      TEXT NOT NULL CHECK (length(code) = 4),
  taken_at  TEXT                  -- NULL: taken before history was kept (the date wasn't recorded)
);
CREATE INDEX IF NOT EXISTS food_type_results_by_user ON food_type_results(user_id, taken_at);
INSERT INTO food_type_results(user_id, code, taken_at) SELECT id, food_type, NULL FROM users WHERE food_type IS NOT NULL;
