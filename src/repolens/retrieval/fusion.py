def rrf(results_list, k=60):
    scores = {}
    for lst in results_list:
        for rank, cid in enumerate(lst, 1):
            scores[cid] = scores.get(cid, 0) + 1 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)