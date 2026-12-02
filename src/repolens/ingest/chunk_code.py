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
