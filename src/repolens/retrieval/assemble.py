def assemble(ranked, max_tokens=6000):
    keep, used = [], 0
    for chunk, _score in ranked:
        t = len(chunk.text) // 4
        if used + t >= max_tokens:
            continue
        keep.append(chunk); used += t
    keep.sort(key=lambda c: (c.path or "~", c.start_line or 0))
    return keep