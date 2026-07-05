ALTER TABLE users
  ADD COLUMN IF NOT EXISTS email          TEXT UNIQUE,
  ADD COLUMN IF NOT EXISTS password_hash  TEXT,
  ADD COLUMN IF NOT EXISTS role           TEXT CHECK (role IN ('citizen', 'lawyer')),
  ADD COLUMN IF NOT EXISTS google_id      TEXT UNIQUE,
  ADD COLUMN IF NOT EXISTS avatar_url     TEXT;
