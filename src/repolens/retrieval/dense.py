from ..ingest.embed import embed_query

def dense(conn, query, repo_ids, k=50, types=None):
    rows = conn.execute(
        """SELECT id FROM chunks
           WHERE repo_id = ANY(%(r)s) AND (%(t)s::text[] IS NULL OR source_type = ANY(%(t)s))
           ORDER BY embedding <=> %(q)s LIMIT %(k)s""",     
    {"r": repo_ids, "t": types, "q": embed_query(query), "k": k}).fetchall()

    return [r[0] for r in rows]