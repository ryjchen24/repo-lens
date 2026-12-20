import argparse, json, statistics, time
from pathlib import Path
from repolens.config import load_config
from repolens.db import connect, get_repo_ids
from repolens.retrieval.search import search
from evals.metrics import recall_at_k, mrr

ap = argparse.ArgumentParser()
ap.add_argument("--config", default="config.yaml")
ap.add_argument("--split", default="dev")
ap.add_argument("--name", default="run")
a = ap.parse_args()

cfg = load_config(a.config)
cfg.retrieval.final_k = 10
conn = connect()
rows = [json.loads(l) for l in Path("evals/golden.jsonl").read_text().splitlines() if l.strip()]
rows = [r for r in rows if r["split"] == a.split]

per, lat, ans_scores, unans_scores = [], [], [], []
for r in rows:
    t = time.time()
    sr = search(conn, r["question"], get_repo_ids(conn, r["repo"]), cfg)
    lat.append(time.time() - t)
    paths = [c.path for c, _ in sr.ranked if c.path]
    if not r["answerable"]:
        if sr.top_score is not None: unans_scores.append(sr.top_score)
        continue
    if sr.top_score is not None: ans_scores.append(sr.top_score)
    per.append({"id": r["id"], "q": r["question"], "expected": r["expected_files"], "got": paths[:10],
                "recall5": recall_at_k(paths, r["expected_files"], 5),
                "recall10": recall_at_k(paths, r["expected_files"], 10),
                "mrr": mrr(paths, r["expected_files"])})

mean = lambda k: round(statistics.mean(x[k] for x in per), 3)
summary = {"n": len(per), "recall5": mean("recall5"), "recall10": mean("recall10"), "mrr": mean("mrr"),
           "p50_latency_s": round(statistics.median(lat), 2)}
if ans_scores and unans_scores:
    summary["median_rerank_score_answerable"] = round(statistics.median(ans_scores), 2)
    summary["median_rerank_score_unanswerable"] = round(statistics.median(unans_scores), 2)
Path("evals/results").mkdir(exist_ok=True)
Path(f"evals/results/{a.name}.json").write_text(json.dumps({"summary": summary, "per_question": per}, indent=2))
print(json.dumps(summary, indent=2))
for p in per:
    if p["recall10"] == 0:
        print("MISS", p["id"], p["q"], "| expected", p["expected"], "| got", p["got"][:3])