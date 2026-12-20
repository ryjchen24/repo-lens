"""Build evals/golden.jsonl from reviewed candidates + hand-written questions.

Every candidate was checked against the repo source:
  - DROP: duplicates, vague ("this helper"), leaks identifiers, non-English, trivia about links/PR numbers.
  - FIX: reworded question and/or corrected expected_files.
  - Unlisted ids are kept as generated.
Expected files list only files that are each needed for the answer; when several files say the same thing,
the primary one is listed (recall@k divides by len(expected_files), so extra "either/or" files would
unfairly lower recall).

Usage: python -m evals.build_golden
"""
import json
from repolens.config import ROOT

DROP = {
    "click": {1, 7, 8, 20, 31},                 # 1=dup 10, 7=dup 24, 8/31=vague, 20=dup 5
    "cobra": {6, 29},                           # 6=file is one var, 29=dup 12
    "commander.js": {6, 9, 13, 15, 16, 20, 21, 28, 32, 40},   # non-English, trivial, dup 38, link trivia
}

# (new_question or None, expected_files or None, category or None)
FIX = {
    "click": {
        2:  (None, ["CHANGES.md"], "history"),
        3:  (None, ["src/click/globals.py"], None),
        4:  (None, ["docs/commands-and-groups.md"], None),
        5:  (None, ["docs/utils.md"], None),
        6:  ("What happens if I ask Click to open a standard stream by a name other than stdin, stdout, or stderr?", None, None),
        10: (None, ["docs/commands-and-groups.md"], None),
        12: ("On Windows, how does Click open Explorer with a file selected when launch() is called with locate=True?", None, None),
        13: (None, None, "why"),
        15: (None, None, "why"),
        16: ("When a command has no explicit short_help, how does Click build the short description shown in a group's command list, and how are deprecated commands marked?", None, None),
        17: (None, ["src/click/types.py"], None),
        19: (None, None, "history"),
        23: ("How does Click decide which stack frame a deprecation warning should point at, so it blames user code rather than Click's internals?", None, None),
        33: ("How does Click's shell completion split a partially typed command line into tokens without failing on an unclosed quote?", None, None),
        34: ("What should I use now that click.get_terminal_size has been removed?", None, "history"),
        35: ("When click.edit() is used with require_save, how does it detect that the user closed the editor without saving?", None, None),
        36: ("If I register a subcommand from a function named my_command, what name does it get on the command line?", ["src/click/decorators.py"], None),
        40: ("How do I make @click.argument use my own Argument subclass instead of the default class?", None, None),
    },
    "cobra": {
        4:  ("What YAML key does the inherited options section use in Cobra's generated YAML docs?", None, None),
        5:  ("Are breaking changes allowed on Cobra's release branches, or only on master?", None, None),
        7:  ("In generated man pages, what text does Cobra use for the DESCRIPTION section when a command has no Long description?", None, None),
        17: (None, None, "why"),
        19: ("Which third-party library does Cobra's doc package use to convert markdown into man pages?", None, None),
        24: ("How does Cobra compute the edit distance between strings for command suggestions, and can the comparison ignore case?", None, None),
        33: ("How does Cobra's fish completion generator turn a program name containing dashes or colons into a valid variable name?", None, None),
        40: ("What string does Cobra produce when describing a shell completion directive that has no flags set, and what happens with an out-of-range directive value?", None, None),
    },
    "commander.js": {
        2:  (None, None, "history"),
        3:  (None, ["Readme.md"], None),
        18: (None, ["Readme.md"], None),
        19: (None, None, "history"),
        22: (None, None, "history"),
        23: ("How does Commander save and restore a command's option values and name between repeated calls to parse()?", None, None),
        34: (None, None, "history"),
        37: (None, ["Readme.md"], None),
        39: (None, ["Readme.md"], None),
    },
}

# Hand-written: multi-hop / why, plus unanswerable (right behavior = refuse).
UNANSWERABLE = [
    "How do I configure the built-in HTTP server to expose my commands as web endpoints?",
    "How do I turn on telemetry so the library reports which commands my users run?",
    "What connection pooling options does the library provide for database-backed commands?",
    "How do I make a command automatically retry when its handler fails?",
    "How do I make my CLI update itself to the latest published version automatically?",
    "How do I expose my commands through a GraphQL schema?",
    "Is there a built-in scheduler for running commands on a cron schedule?",
]
HAND = {
    "pallets/click": [
        ("When a command raises a UsageError in standalone mode, how does Click show the error and decide the process exit code?",
         ["src/click/exceptions.py", "src/click/core.py"], "multi-hop"),
        ("Why doesn't Click automatically correct mistyped or abbreviated options the way argparse does?",
         ["docs/why.md"], "why"),
        ("How can a group load its subcommands lazily from other modules, and which methods does it need to override?",
         ["docs/complex.md"], "multi-hop"),
    ],
    "spf13/cobra": [
        ("How does the hidden completion request command connect to the script generated by the V2 bash completion?",
         ["completions.go", "bash_completionsV2.go"], "multi-hop"),
        ("In what order do PersistentPreRun, PreRun, Run and the post-run hooks execute, and are a parent's persistent hooks inherited by children?",
         ["site/content/user_guide.md"], "multi-hop"),
        ("Why does Cobra recommend depending on a release rather than tracking the master branch?",
         ["CONDUCT.md"], "why"),
    ],
    "tj/commander.js": [
        ("When an option can come from the command line, an environment variable, or a default, how can I find out where its final value came from?",
         ["Readme.md", "lib/command.js"], "multi-hop"),
        ("How does Commander find and launch a stand-alone executable subcommand?",
         ["Readme.md", "lib/command.js"], "multi-hop"),
        ("How does Commander suggest a similar command or option name after a typo, and how do I turn that off?",
         ["lib/suggestSimilar.js", "Readme.md"], "multi-hop"),
    ],
}

rows = []
for repo in HAND:
    name = repo.split("/")[1]
    for line in (ROOT / "evals" / "candidates" / f"{name}.jsonl").read_text().splitlines():
        r = json.loads(line)
        n = int(r["id"].rsplit("q", 1)[1])
        if n in DROP[name]:
            continue
        q, files, cat = FIX[name].get(n, (None, None, None))
        r["question"] = q or r["question"]
        r["expected_files"] = files or r["expected_files"]
        r["category"] = cat or r["category"]
        rows.append(r)
    extra = [(q, f, c, True) for q, f, c in HAND[repo]] + [(q, [], "unanswerable", False) for q in UNANSWERABLE]
    for i, (q, files, cat, ok) in enumerate(extra, 1):
        rows.append({"id": f"{name}-h{i:02d}", "repo": repo, "question": q, "expected_files": files,
                     "expected_answer": "", "category": cat, "answerable": ok, "split": "test" if i % 4 == 0 else "dev"})

# every expected file must exist in the cloned repo
for r in rows:
    for f in r["expected_files"]:
        assert (ROOT / "data" / "repos" / r["repo"] / f).is_file(), (r["id"], f)

out = ROOT / "evals" / "golden.jsonl"
out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
un = sum(not r["answerable"] for r in rows)
print(f"wrote {len(rows)} questions to {out}: {un} unanswerable ({un / len(rows):.0%}), "
      f"{sum(r['split'] == 'test' for r in rows)} test")
