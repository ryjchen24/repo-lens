import json, sys
import anthropic
from repolens.config import load_config, ROOT
from repolens.db import connect, get_repo_ids, parse_repo

repo, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 40
_, name = parse_repo(repo)
cfg, conn, client = load_config(), connect(), anthropic.Anthropic()
# skip test files: questions sampled from tests tend to be about the tests, with the real answer in src/docs
rows = conn.execute(
    """SELECT path, text FROM chunks WHERE repo_id = ANY(%s) AND source_type IN ('code','doc')
       AND length(text) > 400 AND path !~ '(^|/)tests?/|_test\\.go$|\\.test\\.[jt]s$'
       ORDER BY random() LIMIT %s""", (get_repo_ids(conn, repo), n)).fetchall()

out_path = ROOT / "evals" / "candidates" / f"{name}.jsonl"     # one file per repo, so runs don't overwrite each other
out_path.parent.mkdir(exist_ok=True)
with open(out_path, "w") as out:
    for i, (path, text) in enumerate(rows):
        r = client.messages.create(model=cfg.llm_small, max_tokens=1000, messages=[{"role": "user", "content":
            f"Here is a chunk from file {path}. Write ONE question a developer new to this repo might ask whose answer "
            f"is in this chunk. Do not mention the file name or exact function names. Reply with only the question.\n\n{text[:3000]}"}])
        question = "".join(b.text for b in r.content if b.type == "text").strip()   # skip thinking blocks
        out.write(json.dumps({"id": f"{name}-q{i+1:03d}", "repo": repo, "question": question,
                              "expected_files": [path], "expected_answer": "", "category": "lookup",
                              "answerable": True, "split": "dev" if i % 4 else "test"}) + "\n")
        print(f"{i+1}/{len(rows)}", question)
print("wrote", out_path)
