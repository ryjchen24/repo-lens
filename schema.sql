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
  key text NOT NULL,
  source_type text NOT NULL,
  path text, symbol text, start_line int, end_line int,
  ref text,
  content_hash text NOT NULL,
  text text NOT NULL,
  blurb text,
  search_text text,
  tsv tsvector GENERATED ALWAYS AS (to_tsvector('simple', coalesce(search_text, ''))) STORED,
  embedding vector(384),
  UNIQUE (repo_id, key)
);
CREATE INDEX IF NOT EXISTS chunks_embedding_idx ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON chunks USING gin (tsv);
CREATE INDEX IF NOT EXISTS chunks_repo_idx ON chunks (repo_id, source_type);

CREATE TABLE IF NOT EXISTS edges (
  repo_id int REFERENCES repos(id) ON DELETE CASCADE,
  src_path text, src_symbol text, dst_name text, kind text
);
CREATE INDEX IF NOT EXISTS edges_idx ON edges (repo_id, dst_name);
