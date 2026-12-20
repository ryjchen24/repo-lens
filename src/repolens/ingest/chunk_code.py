from pathlib import Path
import tree_sitter_python as tspy
import tree_sitter_javascript as tsjs
import tree_sitter_typescript as tsts
import tree_sitter_go as tsgo
from tree_sitter import Language, Parser

JS_KINDS = {"function_declaration", "class_declaration", "method_definition", "lexical_declaration"}
PY = Language(tspy.language())
LANGS = {
    ".py":  (PY, {"function_definition", "class_definition", "decorated_definition"}),
    ".js":  (Language(tsjs.language()), JS_KINDS),
    ".ts":  (Language(tsts.language_typescript()), JS_KINDS),
    ".tsx": (Language(tsts.language_tsx()), JS_KINDS),
    ".go":  (Language(tsgo.language()), {"function_declaration", "method_declaration", "type_declaration"}),
}
SUFFIXES = set(LANGS)

def name_of(node):
    if node.type == "decorated_definition":
        node = node.child_by_field_name("definition") or node
    n = node.child_by_field_name("name")
    return n.text.decode() if n else None

def _walk(node, kinds, out, max_chars):
    for child in node.children:
        if child.type == "export_statement":     
            _walk(child, kinds, out, max_chars)
        elif child.type in kinds:
            text = child.text.decode()
            inner = child.child_by_field_name("definition") if child.type == "decorated_definition" else child
            inner = inner or child
            body = inner.child_by_field_name("body")
            if len(text) > max_chars and "class" in inner.type and body is not None:
                _walk(body, kinds, out, max_chars)
            else:
                out.append((name_of(child), child.start_point[0] + 1, child.end_point[0] + 1, text))

def chunk_lines(src, size=60, overlap=10):
    lines, out, i = src.splitlines(), [], 0

    while i < len(lines):
        j = min(i + size, len(lines))
        out.append((None, i + 1, j, "\n".join(lines[i:j])))
        if j == len(lines):
            break
        i = j - overlap
    return out

def chunk_code(path, src, max_chars=3000):
    """Returns [(symbol, start_line, end_line, text)]."""
    suffix = Path(path).suffix
    lang, kinds = LANGS[suffix]
    root = Parser(lang).parse(src.encode()).root_node
    out = []
    _walk(root, kinds, out, max_chars)
    if not out:
        return chunk_lines(src)
    head = src.splitlines()[:30]
    out.insert(0, ("__header__", 1, len(head), "\n".join(head)))
    return out

def python_edges(path, src):
    "Get edges for python code. Rough estimate since it matches only by name"
    root = Parser(PY).parse(src.encode()).root_node
    edges = []
    def visit(n, current):
        if n.type in ("function_definition", "class_definition"):
            current = name_of(n) or current
        if n.type == "call":
            f = n.child_by_field_name("function")
            if f is not None:
                edges.append((path, current, f.text.decode().split(".")[-1], "call"))
        for c in n.children:
            visit(c, current)
    visit(root, None)
    return edges