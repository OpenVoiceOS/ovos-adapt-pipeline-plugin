#!/usr/bin/env python3
"""Compare the tables and code blocks of README.md and docs/ with the source.

The script reads the source files as text or as an AST. It imports only the
standard library. It exits 1 on a difference.
"""
import ast
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAILED = []


def text(path):
    return (ROOT / path).read_text(encoding="utf-8")


def tree(path):
    return ast.parse(text(path))


def compare(label, documented, source):
    print(f"compared {label}: {len(source)} in source, {len(documented)} in page")
    if documented != source:
        FAILED.append(f"{label}\n  page:   {documented}\n  source: {source}")


def rows(path, header):
    """Cells of the table whose first header cell is ``header``."""
    lines = text(path).splitlines()
    start = next(i for i, line in enumerate(lines)
                 if line.startswith(f"| {header} |"))
    out = []
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        out.append([c.strip().replace("`", "")
                    for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]])
    return out


def classes(module):
    return {n.name: n for n in module.body if isinstance(n, ast.ClassDef)}


def methods(cls):
    return {n.name: n for n in cls.body if isinstance(n, ast.FunctionDef)}


def check_entry_points():
    data = tomllib.loads(text("pyproject.toml"))
    source = {k: v.split(":")[1]
              for k, v in data["project"]["entry-points"]["opm.pipeline"].items()}
    page = {r[1]: r[0] for r in rows("docs/pipelines.md", "Class")}
    compare("entry points (docs/pipelines.md)", page, source)


def check_thresholds():
    opm = tree("ovos_adapt/opm.py")
    for name in ("AdaptPipeline", "DomainAdaptPipeline"):
        source = {}
        for node in ast.walk(methods(classes(opm)[name])["__init__"]):
            if (isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or)
                    and isinstance(node.values[0], ast.Call)
                    and ast.unparse(node.values[0].func) == "self.config.get"):
                source[node.values[0].args[0].value] = str(node.values[1].value)
        for page in ("README.md", "docs/configuration.md"):
            documented = {r[0]: r[1] for r in rows(page, "Key")}
            compare(f"{name} thresholds ({page})", documented, source)


def check_max_words():
    limits = set(re.findall(r"self\.max_words = (\d+)", text("ovos_adapt/opm.py")))
    for page in ("docs/concepts.md", "docs/configuration.md"):
        documented = set(re.findall(r"(\d+) words or more", text(page)))
        compare(f"word limit ({page})", documented, limits)


def check_config_sections():
    opm = tree("ovos_adapt/opm.py")
    source = {}
    for name in ("DomainAdaptPipeline", "HierarchicalAdaptPipeline"):
        for node in classes(opm)[name].body:
            if isinstance(node, ast.Assign) and node.targets[0].id == "_config_key":
                source[name] = node.value.value
    source["AdaptPipeline"] = re.search(
        r'intent_config\.get\("ovos-adapt-pipeline-plugin"\) or '
        r'intent_config\.get\("(\w+)"\)', text("ovos_adapt/opm.py")).group(1)
    page = {r[0]: r[3].removeprefix("intents.")
            for r in rows("docs/pipelines.md", "Class")}
    compare("second config sections (docs/pipelines.md)", page, source)


def check_topics():
    opm = tree("ovos_adapt/opm.py")
    listed = set()
    handlers = methods(classes(opm)["AdaptPipeline"])["_bus_handlers"]
    for node in ast.walk(handlers):
        if isinstance(node, ast.Tuple) and len(node.elts) == 2:
            topic = node.elts[0]
            if isinstance(topic, ast.Constant):
                listed.add(topic.value)
            elif ast.unparse(topic).startswith("SpecMessage."):
                listed.add("ovos." + topic.attr.lower().replace("_", "."))
    replies = {n.args[0].value for n in ast.walk(opm)
               if isinstance(n, ast.Call)
               and ast.unparse(n.func) == "message.reply"}
    documented, documented_replies = set(), set()
    for header in ("Legacy topic", "Spec topic", "Query topic"):
        for row in rows("docs/bus-protocol.md", header):
            documented.add(row[0])
            if header == "Query topic":
                documented_replies.add(row[1])
    compare("bus topics (docs/bus-protocol.md)", documented, listed)
    compare("reply topics (docs/bus-protocol.md)", documented_replies, replies)


def check_engine_methods():
    engine = methods(classes(tree("ovos_adapt/engine.py"))
                     ["IntentDeterminationEngine"])
    documented = [r[0] for r in rows("docs/writing-intents.md", "Method")]
    source = []
    for row in documented:
        func = engine.get(row.split("(")[0])
        if func is None:
            source.append(None)
            continue
        args = func.args.args[1:]
        first_default = len(args) - len(func.args.defaults)
        parts = [a.arg if i < first_default else
                 f"{a.arg}={ast.unparse(func.args.defaults[i - first_default])}"
                 for i, a in enumerate(args)]
        source.append(f"{func.name}({', '.join(parts)})")
    compare("engine signatures (docs/writing-intents.md)", documented, source)


def check_dataset():
    values = {}
    for node in tree("benchmark/dataset.py").body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            values[target.id] = ast.literal_eval(node.value)
    matches = len(values["TEST_CASES"])
    no_match = len(values["NO_MATCH_UTTERANCES"])
    source = {"Utterances": matches + no_match,
              "Utterances with an expected intent": matches,
              "Utterances that must match nothing": no_match,
              "Intents": len(values["INTENTS"]),
              "Domains": len(values["DOMAINS"])}
    page = {r[0]: int(r[1]) for r in rows("docs/benchmark.md", "Set")}
    compare("dataset counts (docs/benchmark.md)", page, source)


def module_names(dotted):
    path = ROOT / Path(*dotted.split("."))
    if path.is_dir():
        names = {p.stem for p in path.iterdir()}
        path = path / "__init__.py"
    else:
        names = set()
        path = path.with_suffix(".py")
    if not path.is_file():
        return None
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
            names.add(node.name)
    return names


def check_code_blocks():
    count = 0
    for page in ["README.md", *sorted(f"docs/{p.name}" for p in
                                      (ROOT / "docs").glob("*.md"))]:
        for block in re.findall(r"^```python\n(.*?)^```", text(page), re.S | re.M):
            count += 1
            try:
                parsed = ast.parse(block)
            except SyntaxError as err:
                FAILED.append(f"{page}: a Python block does not parse: {err}")
                continue
            for node in ast.walk(parsed):
                if (isinstance(node, ast.ImportFrom)
                        and node.module.startswith("ovos_adapt")):
                    names = module_names(node.module)
                    for alias in node.names:
                        if names is None or alias.name not in names:
                            FAILED.append(f"{page}: {node.module} has no "
                                          f"{alias.name}")
    print(f"compared imports of {count} Python blocks")


def check_example_results():
    """Each ``# result`` comment of an example is a value that its test holds."""
    for page, test in (("README.md", "test/test_IntentTest.py"),
                       ("docs/quickstart.md", "test/test_intent4_spec.py")):
        block = re.search(r"^```python\n(.*?)^```", text(page), re.S | re.M).group(1)
        results = re.findall(r"^print\(.*\)\s+# (.+)$", block, re.M)
        strings = {n.value for n in ast.walk(tree(test))
                   if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        print(f"compared {len(results)} example results of {page} with {test}")
        for value in results:
            if value not in strings:
                FAILED.append(f"{page}: {test} does not hold {value!r}")
        if not results:
            FAILED.append(f"{page}: the first Python block shows no result")


for check in (check_entry_points, check_thresholds, check_max_words,
              check_config_sections, check_topics, check_engine_methods,
              check_dataset, check_code_blocks, check_example_results):
    check()
for failure in FAILED:
    print("DIFFERENCE:", failure)
print(f"differences: {len(FAILED)}")
sys.exit(1 if FAILED else 0)
