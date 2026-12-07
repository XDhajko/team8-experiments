"""WP0 self-check: every contract parses, and the schemas accept valid examples and reject bad ones."""
import json
from pathlib import Path

import jsonschema
import pytest

C = Path(__file__).resolve().parents[1] / "contracts"


def schema(name):
    s = json.loads((C / name).read_text())
    jsonschema.Draft202012Validator.check_schema(s)
    return s


CR = {
    "id": "A02", "experiment": "A", "scenario": "both", "type": "extend",
    "title": "Stock availability on product page", "touches": ["sklad", "katalog"],
    "debt_items": [], "text": "Customers want to see whether a product is in stock.",
    "interface": 'GET /products/{id} adds field "available": integer >= 0.',
    "contract": None, "requires_services": [],
    "hidden_tests": "hidden/tests/a/test_A02.py", "reference": "hidden/reference/a/A02.patch",
}

ROW = {
    "run_id": "A-volatile-lean-r3", "experiment": "A", "group": "lean", "scenario": "volatile",
    "rep": 3, "codebase": "a_skeleton", "condition": "lean", "phase0": "phase0_lean", "seed": 3,
    "steps": ["A01", "A02", "A03", "A04", "A05v", "A06v", "A07v", "A08v", "A09v", "A10"],
}


def test_cr_schema_accepts_example():
    jsonschema.validate(CR, schema("cr_schema.json"))


@pytest.mark.parametrize("field,value", [("id", "A05"), ("type", "refactor"), ("touches", ["orders"])])
def test_cr_schema_rejects_bad(field, value):
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({**CR, field: value}, schema("cr_schema.json"))


def test_matrix_schema_accepts_example_and_rejects_rep_13():
    s = schema("run_matrix_schema.json")
    jsonschema.validate([ROW], s)
    jsonschema.validate([{**ROW, "rep": 12}], s)  # D-035 extension reps 7-12
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate([{**ROW, "rep": 13}], s)


def test_log_schema_and_manifest_parse():
    schema("log_schema.json")
    m = json.loads((C / "codebase_manifest.json").read_text())
    domains = {"katalog", "objednavky", "platby", "sklad", "uctovnictvo"}
    td = {k: v for k, v in m["table_domains"].items() if k != "description"}
    assert set(td) == domains
    tables = [t for ts in td.values() for t in ts]
    assert len(tables) == len(set(tables)), "a table has two owners"
    kw = {k: v for k, v in m["later_tables"].items() if k != "description"}
    assert set(kw) == domains
    # every release-0 table resolves to its own domain under the later-tables rule too
    for dom, ts in td.items():
        for t in ts:
            hits = {d for d, words in kw.items() if any(w in t for w in words)}
            assert hits == {dom}, (t, hits)


def test_log_schema_accepts_baseline_line():
    line = {
        "identity": {"run_id": "A-volatile-agile-r1", "experiment": "A", "group": "agile", "scenario": "volatile",
                     "rep": 1, "step_index": 0, "cr_id": None, "step_kind": "baseline", "image_digest": "sha256:x",
                     "commit_before": "a", "commit_after": "a", "harness_version": "h"},
        "request_settings": None, "usage": None, "outcome": None, "diff": None,
        "structure": {"cross_domain_function_share": 0.25, "sql_function_count": 12, "boundary_violation_rate": None,
                      "cross_sql_rate": None, "unparsed_sql": 0, "cc_mean": 2.1, "cc_max": 7, "loc": 600,
                      "unmapped_tables": []},
        "b": None,
        "timing": {"started_at": "2026-12-06T08:00:00Z", "ended_at": "2026-12-06T08:00:01Z", "wall_seconds": 1},
        "transcript_path": None,
    }
    s = schema("log_schema.json")
    jsonschema.validate(line, s)
    line["structure"].pop("sql_function_count")
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(line, s)
