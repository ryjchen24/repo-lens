import re

CODE = re.compile(r"\[([^\[\]:#]+):(\d+)-(\d+)\]")
ISSUE = re.compile(r"\[#(\d+)\]")

def verify(text, chunks):
    bad = []
    for path, s, e in CODE.findall(text):
        s, e = int(s), int(e)
        if not any(c.path == path and c.start_line is not None and c.start_line <= e and s <= c.end_line for c in chunks):
            bad.append(f"{path}:{s}-{e}")
    for n in ISSUE.findall(text):
        if not any(c.ref == n and c.path is None for c in chunks):
            bad.append(f"#{n}")
    return bad