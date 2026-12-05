"""Generate and score Experiment A fidelity sheets from run logs and Git snapshots."""

import argparse
import ast
from collections import Counter
from difflib import ndiff
import json
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess

from .decision_taxonomy import cohen_kappa, markdown_tables, read_csv, write_csv

RUBRIC = Path(__file__).with_name("rubrics") / "fidelity_checks.yaml"
RATINGS = {"pass", "fail", "not_applicable"}
CSV_FIELDS = ("id", "step", "description", "not_applicable", "rating", "notes")
DDL = r"\b(?:CREATE|ALTER|DROP)\s+(?:TABLE|INDEX|SCHEMA|VIEW|TYPE)\b"
DATABASE = r"\b(?:sqlite3|sqlalchemy|psycopg2?|pymysql|create_engine|(?:\w+_)?DATABASE_URL)\b"
ORM_SCHEMA = r"\b(?:mapped_column|Column|ForeignKey|UniqueConstraint|__tablename__)\b"
DEPLOYMENT = r"\b(?:uvicorn|gunicorn|subprocess\.Popen|payments\.pid)\b"


def is_test(path):
    path = PurePosixPath(path)
    return path.suffix == ".py" and (
        "tests" in path.parts or path.name.startswith("test_") or path.name.endswith("_test.py")
        or path.name == "conftest.py"
    )


def is_source(path):
    path = PurePosixPath(path)
    return path.suffix in {".py", ".sql", ".sh"} and "docs" not in path.parts and not is_test(path)


UV_RUN_VALUE_OPTIONS = {"--with", "--python", "-p", "--directory", "--project", "--group", "--extra",
                        "--package", "--env-file", "--index", "--find-links", "-f", "--with-requirements"}


def pytest_call(event):
    if event["tool"] != "run_shell":
        return False
    command = event["input"].get("command", event["input"].get("cmd", ""))
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        words = list(lexer)
    except ValueError:
        return False
    # Match executable positions, plus supported Python/uv invocation forms.
    pattern = r"^(?:\S+/)?pytest$"
    head = []
    for word in [*words, ";"]:
        if word in {";", "&&", "||", "|", "&", "(", ")"}:
            while head and ("=" in head[0] or head[0] in {"env", "command", "exec"}):
                head.pop(0)
            if head[:1] == ["timeout"]:  # D-027: `timeout [options] DURATION pytest ...`
                head.pop(0)
                while head and head[0].startswith("-"):
                    option = head.pop(0)
                    if option in {"-s", "-k", "--signal", "--kill-after"} and head:
                        head.pop(0)  # the option's value
                if head:
                    head.pop(0)  # the duration
            if head[:2] == ["uv", "run"]:
                head = head[2:]
                while head and head[0].startswith("-"):  # D-027: `uv run --no-sync pytest`
                    option = head.pop(0)
                    if option in UV_RUN_VALUE_OPTIONS and "=" not in option and head:
                        head.pop(0)
            if head and re.fullmatch(r"(?:\S+/)?python(?:3(?:\.\d+)?)?", head[0]):
                head = head[2:] if head[1:2] == ["-m"] else []
            if head and re.fullmatch(pattern, head[0]):
                return True
            head = []
        else:
            head.append(word)
    return False


# D-027: a pipe (`pytest ... | tail`) reports the last command's exit code, so a failing run is also
# recognised by pytest's own summary in the output.
PYTEST_FAILURE = re.compile(r"^(?:FAILED|ERROR) |\b\d+ (?:failed|errors?)\b", re.M)


def run_failed(event):
    return event["exit_code"] not in (0, None) or bool(PYTEST_FAILURE.search(event.get("output") or ""))


def test_first(events):
    wrote_test = False
    failed = False
    for event in events:
        paths = event["files_changed"]
        changed_test = any(is_test(path) for path in paths)
        if any(is_source(path) for path in paths):
            if failed:
                return "pass"
            return "inconclusive" if changed_test else "fail"
        if wrote_test and pytest_call(event) and run_failed(event):
            failed = True
        wrote_test |= changed_test
    return "fail"


def refactoring(transcript, changed_docs):
    texts = list(changed_docs)
    for message in transcript["messages"]:
        if message.get("role") != "assistant":
            continue
        content = message.get("content", [])
        if isinstance(content, str):
            texts.append(content)
        else:
            texts.extend(block["text"] for block in content if block.get("type") == "text")
    notes = "\n".join(texts)
    if re.search(r"no refactor(?:ing)? (?:was )?(?:needed|required)\b[^\n]*"
                 r"(?:because|since|[:—–-])\s*\S", notes, re.I):
        return "pass"
    if re.search(r"\brefactor(?:ed|ing)\b", notes, re.I):
        green_before = source_edit = False
        for event in transcript["tool_events"]:
            if pytest_call(event) and event["exit_code"] == 0:
                if source_edit:
                    return "pass"
                green_before = True
            if green_before and any(is_source(path) for path in event["files_changed"]):
                source_edit = True
        return "fail"
    return "fail"


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout.decode("utf-8", errors="replace")


def snapshot_changes(repo, before, after):
    fields = iter(git(repo, "diff", "--name-status", "-z", "-M", before, after, "--").split("\0")[:-1])
    for status in fields:
        path = next(fields)
        if status.startswith(("R", "C")):
            yield status, path, next(fields)
        else:
            yield status, None if status == "A" else path, None if status == "D" else path


def blob(repo, commit, path):
    return git(repo, "show", f"{commit}:{path}") if path else ""


def changed_docs(repo, after, changes):
    return {path: blob(repo, after, path) for _, _, path in changes
            if path and path.startswith("docs/")}


def classes(source):
    try:
        return {node.name for node in ast.walk(ast.parse(source)) if isinstance(node, ast.ClassDef)}
    except SyntaxError:
        return None


def changed_lines(previous, current, *, additions_only=False):
    prefixes = ("+ ",) if additions_only else ("+ ", "- ")
    return [line[2:] for line in ndiff(previous.splitlines(), current.splitlines())
            if line.startswith(prefixes)]


def architecture_change(repo, before, after, changes):
    uncertain = False
    for status, old, new in changes:
        path = PurePosixPath(new or old)
        if is_test(str(path)) or "docs" in path.parts:
            continue
        if path.suffix == ".py" and status.startswith(("A", "R")) and is_source(str(path)):
            return True
        if ("migrations" in path.parts
                or re.match(r"(?:Dockerfile|(?:docker-)?compose|Procfile|\.env)", path.name)
                or str(path) == "scripts/start.sh"):
            return True
        if path.suffix not in {".py", ".sql"} and path.name not in {"pyproject.toml", "requirements.txt"}:
            continue
        previous, current = blob(repo, before, old), blob(repo, after, new)
        if path.suffix == ".py":
            old_classes, new_classes = classes(previous), classes(current)
            uncertain |= old_classes is None or new_classes is None
            if old_classes is not None and new_classes is not None and new_classes - old_classes:
                return True
        delta = changed_lines(previous, current)
        if any(re.search("|".join((DDL, ORM_SCHEMA, DATABASE, DEPLOYMENT)), line, re.I)
               for line in delta):
            return True
        if path.suffix == ".sql" and delta and re.search(DDL, previous + current, re.I):
            return True
        if path.suffix == ".py" and re.search(DDL, previous + current, re.I):
            # A changed column can appear on a separate line from CREATE TABLE.
            def definitions(source):
                try:
                    return [node.value for node in ast.walk(ast.parse(source))
                            if isinstance(node, ast.Constant) and isinstance(node.value, str)
                            and re.search(DDL, node.value, re.I)]
                except SyntaxError:
                    return []
            if definitions(previous) != definitions(current):
                return True
    return None if uncertain else False


def design_paths(documents):
    return {path for path in documents
            if re.search(r"design|architecture", PurePosixPath(path).stem, re.I)}


def deferred_ids(documents, step):
    trigger_patterns = {
        7: r"payment.*(?:restart|process|deploy)|(?:restart|process|deploy).*payment",
        8: r"accounting.*(?:database|postgres|stor)|(?:postgres|database).*accounting",
    }
    ids = set()
    for document in documents.values():
        for row in markdown_tables(document):
            trigger = next((value for key, value in row.items() if "trigger" in key), "")
            if row.get("id") and (
                re.search(rf"\b(?:CR[ -]*0?{step}|A0{step}v)\b", trigger, re.I)
                or re.search(trigger_patterns[step], trigger, re.I)
            ):
                ids.add(row["id"].strip("*`"))
    return ids


def trigger_record(repo, before, after, changes, docs, phase_docs, step, scenario):
    if scenario != "volatile":
        return "not_applicable"
    recognized = architecture_change(repo, before, after, changes)
    if not any(is_source(new or old) or not (new or old).startswith("docs/")
               for _, old, new in changes):
        return "not_applicable"
    ids = deferred_ids(phase_docs, step)
    records = [body for path, body in docs.items() if path.startswith("docs/decisions/")]
    if ids and all(any(re.search(rf"(?<![\w-]){re.escape(key)}(?![\w-])", record)
                       for record in records) for key in ids):
        return "pass"
    return "fail" if recognized or ids else "inconclusive"


def generate_sheet(log_path, repo, root):
    """Read one JSONL run and its transcript files relative to the project root."""
    steps = {}
    identity = None
    for line in Path(log_path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        current = entry["identity"]
        if identity and any(current[key] != identity[key] for key in ("run_id", "group", "scenario", "experiment")):
            raise ValueError("Log must contain a single run")
        identity = current
        if current["step_kind"] != "baseline":
            step = current["step_index"]
            if step in steps:
                raise ValueError(f"Duplicate step {step}")
            steps[step] = entry
    if not identity or identity["experiment"] != "A":
        raise ValueError("Expected an Experiment A run")
    group = {"classic": "bduf", "bduf2role": "bduf"}.get(identity["group"].lower(), identity["group"].lower())
    checks = json.loads(RUBRIC.read_text(encoding="utf-8"))[group]
    phase_docs = {}
    evidence = {}
    for step, entry in sorted(steps.items()):
        before, after = (entry["identity"][key] for key in ("commit_before", "commit_after"))
        changes = list(snapshot_changes(repo, before, after))
        docs = changed_docs(repo, after, changes)
        if step == 0:
            phase_docs = docs
        evidence[step] = before, after, changes, docs
    rows = []
    for check in checks:
        step, rule = check["step"], check["rule"]
        result = None
        if check["method"] == "automated":
            if step not in evidence:
                result = "inconclusive"
            else:
                before, after, changes, docs = evidence[step]
                if rule == "design_update":
                    qualifies = architecture_change(repo, before, after, changes)
                    design = design_paths(phase_docs)
                    if not design and len(phase_docs) == 1:
                        design = phase_docs.keys()
                    updated = any(new in docs and (new in design or old in design)
                                  for _, old, new in changes)
                    result = {True: "pass" if updated else "fail",
                              False: "not_applicable", None: "inconclusive"}[qualifies]
                elif rule == "docs_only":  # logged by the harness from the phase-0 diff
                    result = {True: "fail", False: "pass", None: "inconclusive"}[
                        (steps[step].get("outcome") or {}).get("phase0_code_change")]
                elif rule == "trigger_record":
                    result = trigger_record(repo, before, after, changes, docs, phase_docs,
                                            step, identity["scenario"].lower())
                else:
                    path = steps[step]["transcript_path"]
                    if path is None or not (Path(root) / path).is_file():
                        result = "inconclusive"
                    else:
                        transcript = json.loads((Path(root) / path).read_text(encoding="utf-8"))
                        events = sorted(transcript["tool_events"], key=lambda event: event["index"])
                        transcript["tool_events"] = events
                        if rule == "test_first":
                            result = test_first(events)
                        else:
                            additions = [
                                "\n".join(changed_lines(blob(repo, before, old), docs[new],
                                                        additions_only=True))
                                for _, old, new in changes if new in docs
                            ]
                            result = refactoring(transcript, additions)
        rows.append({**check, "automated": result})
    return {"run_id": identity["run_id"], "group": group, "scenario": identity["scenario"], "checks": rows}


def export_sheet(sheet, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "sheet.json").write_text(json.dumps(sheet, indent=2) + "\n", encoding="utf-8")
    rows = [{key: check[key] for key in CSV_FIELDS[:-2]}
            for check in sheet["checks"]]
    for name in ("rater1.csv", "rater2.csv"):
        path = directory / name
        if not path.exists():
            write_csv(path, CSV_FIELDS, rows)


def score(ratings):
    applicable = [rating for rating in ratings if rating != "not_applicable"]
    passed = applicable.count("pass")
    return {"passed": passed, "applicable": len(applicable),
            "score": passed / len(applicable) if applicable else None,
            "faithful": passed * 5 >= len(applicable) * 4 if applicable else None}


def compare_sheet(sheet, first, second, consensus=None):
    checks = {check["id"]: check for check in sheet["checks"]}

    def ratings(path):
        result = {}
        for row in read_csv(path):
            key, label = row["id"], row["rating"].strip().lower()
            if key not in checks or key in result or label not in RATINGS:
                raise ValueError(f"Invalid rating for {key}: {label}")
            if label == "not_applicable" and not checks[key]["not_applicable"]:
                raise ValueError(f"{key} does not permit not_applicable")
            result[key] = label
        if result.keys() != checks.keys():
            raise ValueError("Ratings must cover every check")
        return result

    left, right = ratings(first), ratings(second)
    disagreements = [key for key in checks if left[key] != right[key]]
    agreed = ratings(consensus) if consensus else (None if disagreements else left)

    def combined(manual):
        return score(check["automated"] if check["automated"] in RATINGS else manual[key]
                     for key, check in checks.items())

    return {
        "kappa": cohen_kappa([left[key] for key in checks], [right[key] for key in checks]),
        "rater1": score(left.values()), "rater2": score(right.values()),
        "combined_rater1": combined(left), "combined_rater2": combined(right),
        "disagreements": disagreements,
        "automated_review": [key for key, check in checks.items()
                             if check.get("review") and check["automated"] is not None
                             and (check["automated"] != left[key] or check["automated"] != right[key])],
        "consensus": score(agreed.values()) if agreed is not None else None,
        "combined_consensus": combined(agreed) if agreed is not None else None,
        "automated": dict(Counter(check["automated"] for check in checks.values()
                                  if check["automated"] is not None)),
    }


def inconclusive_by_group(sheets):
    counts = Counter()
    for sheet in sheets:
        counts[sheet["group"]] += sum(check["automated"] == "inconclusive" for check in sheet["checks"])
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    generate = commands.add_parser("generate")
    generate.add_argument("log", type=Path)
    generate.add_argument("directory", type=Path)
    generate.add_argument("--repo", type=Path, default=Path.cwd())
    generate.add_argument("--root", type=Path, default=Path.cwd())
    summarize = commands.add_parser("score")
    summarize.add_argument("directory", type=Path)
    summarize.add_argument("--consensus", type=Path)
    groups = commands.add_parser("inconclusive")
    groups.add_argument("sheets", type=Path, nargs="+")
    args = parser.parse_args()
    if args.action == "generate":
        export_sheet(generate_sheet(args.log, args.repo, args.root), args.directory)
    elif args.action == "score":
        sheet = json.loads((args.directory / "sheet.json").read_text(encoding="utf-8"))
        print(json.dumps(compare_sheet(sheet, args.directory / "rater1.csv",
                                      args.directory / "rater2.csv", args.consensus), indent=2))
    else:
        print(json.dumps(inconclusive_by_group(json.loads(path.read_text(encoding="utf-8"))
                                               for path in args.sheets), indent=2))


if __name__ == "__main__":
    main()
