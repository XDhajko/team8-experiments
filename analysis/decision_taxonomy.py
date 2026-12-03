"""Export and compare independent ratings of phase-0 decisions."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re

CATEGORIES = ("storage", "deployment", "module boundary", "public API", "module internals")
OUTCOMES = ("kept", "changed", "abandoned")
FIELDS = ("id", "decision", "reason", "category")


def markdown_tables(document):
    """Yield dictionaries for rows in Markdown tables with a separator row."""
    def cells(line):
        return [re.sub(r"\\\|", "|", cell.strip())
                for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]

    lines = document.splitlines()
    for index, line in enumerate(lines[:-1]):
        if "|" not in line:
            continue
        headers = [cell.strip("*`").lower() for cell in cells(line)]
        separator = cells(lines[index + 1])
        if len(headers) != len(separator) or not all(
            re.fullmatch(r":?-{3,}:?", cell) for cell in separator
        ):
            continue
        for row in lines[index + 2:]:
            if "|" not in row:
                break
            values = cells(row)
            if len(values) != len(headers):
                raise ValueError(f"Malformed Markdown table row: {row}")
            yield dict(zip(headers, values))


def parse_decisions(document):
    decisions = []
    seen = set()
    categories = {category.lower(): category for category in CATEGORIES}
    for row in markdown_tables(document):
        if not set(FIELDS) <= row.keys() or any("trigger" in key for key in row):
            continue
        decision = {key: row[key] for key in FIELDS}
        decision["id"] = decision["id"].strip("*`")
        category = decision["category"].strip("*`").lower()
        if category not in categories or not all(decision.values()) or decision["id"] in seen:
            raise ValueError(f"Invalid phase-0 decision: {decision}")
        decision["category"] = categories[category]
        seen.add(decision["id"])
        decisions.append(decision)
    return decisions


def write_csv(path, fields, rows):
    with Path(path).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def cohen_kappa(first, second):
    if len(first) != len(second):
        raise ValueError("Ratings must cover the same units")
    if not first:
        return None
    size = len(first)
    left, right = Counter(first), Counter(second)
    expected = sum(count * right[label] for label, count in left.items())
    observed = sum(a == b for a, b in zip(first, second))
    denominator = size * size - expected
    return (size * observed - expected) / denominator if denominator else None


def export_decisions(document, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    rows = parse_decisions(document)
    for name in ("rater1.csv", "rater2.csv"):
        path = directory / name
        if not path.exists():
            write_csv(path, (*FIELDS, *OUTCOMES), rows)
    return rows


def decision_ratings(rows, decisions):
    expected = {row["id"]: row for row in decisions}
    ratings = {}
    for row in rows:
        key = row["id"]
        if key in ratings or expected.get(key) != {field: row[field] for field in FIELDS}:
            raise ValueError(f"Unexpected decision row: {key}")
        marked = [outcome for outcome in OUTCOMES if row[outcome].strip().lower() in {"x", "1"}]
        if len(marked) != 1 or any(row[outcome].strip() for outcome in OUTCOMES if outcome not in marked):
            raise ValueError(f"Mark exactly one outcome for {key}")
        ratings[key] = marked[0]
    if ratings.keys() != expected.keys():
        raise ValueError("Ratings must cover every decision")
    return ratings


def compare_decisions(decisions, first, second, consensus=None):
    left, right = [decision_ratings(read_csv(path), decisions) for path in (first, second)]

    def counts(ratings):
        grouped = {category: dict.fromkeys(("listed", *OUTCOMES), 0) for category in CATEGORIES}
        for row in decisions:
            bucket = grouped[row["category"]]
            bucket["listed"] += 1
            bucket[ratings[row["id"]]] += 1
        return grouped

    disagreements = [key for key in left if left[key] != right[key]]
    agreed = decision_ratings(read_csv(consensus), decisions) if consensus else (
        None if disagreements else left
    )
    return {
        "kappa": cohen_kappa(list(left.values()), [right[key] for key in left]),
        "rater1": counts(left),
        "rater2": counts(right),
        "disagreements": disagreements,
        "consensus": counts(agreed) if agreed is not None else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase0", type=Path)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--score", action="store_true")
    parser.add_argument("--consensus", type=Path)
    args = parser.parse_args()
    document = args.phase0.read_text(encoding="utf-8")
    if args.score:
        print(json.dumps(compare_decisions(
            parse_decisions(document), args.directory / "rater1.csv",
            args.directory / "rater2.csv", args.consensus,
        ), indent=2))
    else:
        export_decisions(document, args.directory)


if __name__ == "__main__":
    main()
