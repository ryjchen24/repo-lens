from ..textutil import split_ident, STOP

def keyword(conn, query, repo_ids, k=50, types=None):
    terms = [t for t in split_ident(query) if t not in STOP]

    if not terms:
        return []
    
    q = " | ".join(terms)

    rows = conn.execute(
        """SELECT id FROM chunks
           WHERE repo_id = ANY(%(r)s) AND (%(t)s::text[] IS NULL OR source_type = ANY(%(t)s))
             AND tsv @@ to_tsquery('simple', %(q)s)
           ORDER BY ts_rank_cd(tsv, to_tsquery('simple', %(q)s)) DESC LIMIT %(k)s""",
        {"r": repo_ids, "t": types, "q": q, "k": k}).fetchall()
    return [r[0] for r in rows]