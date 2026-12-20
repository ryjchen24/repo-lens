import re

def chunk_markdown(path, text, max_chars=2400):
    """Returns [(heading_path, start, end, body)]"""
    out, heading, buf, start, n, in_fence = [], [], [], 1, 0, False
    def flush(end):
        body = "\n".join(buf).strip()
        for i in range(0, len(body), max_chars):
            out.append((" > ".join(heading), start, end, body[i:i + max_chars]))
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
        m = None if in_fence else re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            flush(n - 1); buf.clear(); start = n
            heading[:] = heading[:len(m.group(1)) - 1] + [m.group(2).strip()]
        buf.append(line)
    flush(n)
    return out

def chunk_issue(issue, comments, max_chars=2400):
    """Returns [(kind, number, text)]"""
    n = issue["number"]
    kind = "pr" if "pull_request" in issue else "issue"
    labels = ", ".join(l["name"] for l in issue.get("labels", []))
    head = f"{kind.upper()} #{n}: {issue['title']}\nState: {issue['state']}  Labels: {labels}\n\n{issue.get('body') or ''}"
    chunks, thread = [(kind, n, head[:max_chars])], ""
    for c in comments:
        piece = f"@{c['user']['login']}: {c['body'] or ''}\n\n"[:max_chars]
        if thread and len(thread) + len(piece) > max_chars:
            chunks.append((kind, n, f"{kind.upper()} #{n} comments:\n{thread}")); thread = ""
        thread += piece
    if thread:
        chunks.append((kind, n, f"{kind.upper()} #{n} comments:\n{thread}"))
    return chunks