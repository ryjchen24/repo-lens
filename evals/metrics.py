def dedupe(paths):                                   # keep order, drop repeats
    seen = set()
    return [p for p in paths if not (p in seen or seen.add(p))]

def recall_at_k(retrieved, expected, k):
    return len(set(dedupe(retrieved)[:k]) & set(expected)) / len(expected)

def mrr(retrieved, expected):
    for i, p in enumerate(dedupe(retrieved), 1):
        if p in expected:
            return 1 / i
    return 0.0