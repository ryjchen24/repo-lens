CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS repos (
  id serial PRIMARY KEY,
  owner text NOT NULL, name text NOT NULL,
  last_synced_sha text,
  UNIQUE (owner, name)
);

CREATE TABLE IF NOT EXISTS chunks (
  id bigserial PRIMARY KEY,
  repo_id int NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
  key text NOT NULL,                 -- stable id so re-ingesting updates the same row
  source_type text NOT NULL,         -- code | doc | issue | pr
  path text, symbol text, start_line int, end_line int,
  ref text,                          -- commit SHA, or issue/PR number
  content_hash text NOT NULL,        -- skip re-embedding unchanged chunks
  text text NOT NULL,                -- what the LLM reads
  blurb text,                        -- one-sentence context note (Step 8)
  search_text text,                  -- what keyword search sees
  tsv tsvector GENERATED ALWAYS AS (to_tsvector('simple', coalesce(search_text, ''))) STORED,
  embedding vector(384),             -- must match the embedding model's size
  UNIQUE (repo_id, key)
);
CREATE INDEX IF NOT EXISTS chunks_embedding_idx ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON chunks USING gin (tsv);
CREATE INDEX IF NOT EXISTS chunks_repo_idx ON chunks (repo_id, source_type);

CREATE TABLE IF NOT EXISTS edges (   -- rough "who calls what", used by the agent (Step 10)
  repo_id int REFERENCES repos(id) ON DELETE CASCADE,
  src_path text, src_symbol text, dst_name text, kind text
);
CREATE INDEX IF NOT EXISTS edges_idx ON edges (repo_id, dst_name);
