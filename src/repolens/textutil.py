import re

STOP = {"the", "a", "an", "is", "are", "where", "what", "how", "does", "do", "in", "of", "to", "for", "and", "or", "this", "that"}

def split_ident(s):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", s)
    return re.findall(r"[a-z0-9]+", s.replace("_", " ").lower())