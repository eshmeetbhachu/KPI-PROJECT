CREATE TABLE IF NOT EXISTS threads (
  id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  title       TEXT NOT NULL,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS comments (
  id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  thread_id   BIGINT NOT NULL REFERENCES threads (id),
  -- NULL means a top-level comment.
  parent_id   BIGINT REFERENCES comments (id),
  author      TEXT NOT NULL,
  body        TEXT NOT NULL CHECK (length(body) BETWEEN 1 AND 2000),
  -- Removed comments keep their row so replies and history survive.
  status      TEXT NOT NULL DEFAULT 'visible'
              CHECK (status IN ('visible', 'removed')),
  ai_status   TEXT NOT NULL DEFAULT 'pending'
              CHECK (ai_status IN ('pending', 'passed', 'flagged', 'failed')),
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Pages of replies under one comment, and reply counts.
CREATE INDEX IF NOT EXISTS comments_parent_id_idx ON comments (parent_id, id);

-- Pages of top-level comments in one thread (all of them have parent_id NULL).
CREATE INDEX IF NOT EXISTS comments_top_level_idx ON comments (thread_id, id)
  WHERE parent_id IS NULL;

CREATE TABLE IF NOT EXISTS reports (
  id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  comment_id   BIGINT NOT NULL REFERENCES comments (id),
  source       TEXT NOT NULL CHECK (source IN ('user', 'ai')),
  reporter     TEXT,
  reason       TEXT,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  -- NULL means the report is still open.
  resolved_at  TIMESTAMPTZ,
  resolved_by  TEXT,
  CONSTRAINT reports_reporter_matches_source CHECK (
    (source = 'user' AND reporter IS NOT NULL) OR
    (source = 'ai'   AND reporter IS NULL)
  ),
  CONSTRAINT reports_resolved_together CHECK (
    (resolved_at IS NULL AND resolved_by IS NULL) OR
    (resolved_at IS NOT NULL AND resolved_by IS NOT NULL)
  )
);

-- One open report per person per comment.
CREATE UNIQUE INDEX IF NOT EXISTS reports_one_open_per_user ON reports (comment_id, reporter)
  WHERE resolved_at IS NULL;

-- AI rows have reporter NULL, and NULLs never clash in the index above.
CREATE UNIQUE INDEX IF NOT EXISTS reports_one_open_ai ON reports (comment_id)
  WHERE source = 'ai' AND resolved_at IS NULL;

-- One row per change that live viewers need to hear about. The id is the stream cursor.
CREATE TABLE IF NOT EXISTS events (
  id          BIGSERIAL PRIMARY KEY,
  -- NULL for the moderation nudges, which are not about one thread.
  thread_id   BIGINT REFERENCES threads (id),
  type        TEXT NOT NULL CHECK (type IN
                ('comment_created', 'comment_removed', 'report_created', 'reports_resolved')),
  payload     JSONB NOT NULL DEFAULT '{}',
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- "Events for this thread after id N", read by every open thread stream once a second.
CREATE INDEX IF NOT EXISTS events_thread_id_idx ON events (thread_id, id);
