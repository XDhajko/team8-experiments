import ast
import json
from pathlib import Path
import tomllib

import jsonschema
import pytest

from checkers import boundary, complexity, cross_domain, cross_sql
from checkers.run_all import b_block, structure

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "checkers/fixtures"
SCHEMA = json.loads((ROOT / "contracts/log_schema.json").read_text())["properties"]


def test_cross_domain_functions():
    scans = cross_domain.scan(FIXTURES / "cross_domain")
    flags = {
        function.name: len({domain for stmt in statements for domain in stmt.domains}) > 1
        for scan in scans.values()
        for function, statements in scan.by_function.items()
    }
    planted = {name for name in flags if name.startswith("cross_")}
    clean = {name for name in flags if name.startswith("clean_")}
    assert len(planted) == len(clean) == 10
    assert {name for name, flagged in flags.items() if flagged} == planted
    assert cross_domain.metrics(scans) == {
        "cross_domain_function_share": 10 / 17,
        "sql_function_count": 17,
        "unparsed_sql": 1,
        "unmapped_tables": ["oddities", "stock_orders"],
    }


def test_sql_literals_in_nested_scopes_and_ctes():
    tree = ast.parse("""
def outer():
    class Inner:
        query = "SELECT * FROM orders"
        def method(self):
            return "SELECT * FROM stock_levels"
    return "SELECT * FROM products"
""")
    scan = cross_domain.LiteralScan()
    scan.visit(tree)
    assert {
        fn.name: [statement.tables for statement in statements]
        for fn, statements in scan.by_function.items()
    } == {"outer": [{"products"}], "method": [{"stock_levels"}]}
    assert len(scan.statements) == 3
    assert cross_domain.parse_literal(
        "WITH stock_levels AS (SELECT * FROM products) "
        "SELECT * FROM stock_levels JOIN public.stock_levels ON true"
    )[0].tables == {"products", "stock_levels"}


def test_cross_sql_statements():
    repo = FIXTURES / "cross_sql"
    path = repo / "app/objednavky/queries.py"
    tree = ast.parse(path.read_text())
    cases = [
        (node.targets[0].id, statement)
        for node in tree.body
        for statement in cross_domain.parse_literal(node.value.value)
    ]
    clean = [stmt for name, stmt in cases if name.startswith("local_") or (
        name == "foreign_mixed" and stmt.tables == {"orders"}
    )]
    planted = [stmt for name, stmt in cases if name.startswith("foreign_") and (
        name != "foreign_mixed" or stmt.tables == {"exports"}
    )]
    assert len(planted) == len(clean) == 10
    assert all(cross_sql.crosses_boundary("objednavky", stmt) for stmt in planted)
    assert not any(cross_sql.crosses_boundary("objednavky", stmt) for stmt in clean)
    assert cross_sql.rate(cross_domain.scan(repo)) == 0.5


def test_boundary_contracts():
    repo = FIXTURES / "boundary"
    checks = boundary.checks(repo)
    assert sum(checks.values()) == 10
    assert len(checks) == 20
    # The fixture imports the other domain's private module in alphabetical
    # direction and its API submodule in reverse. That API uses its own private code.
    assert all(kept == (source > target) for (source, target), kept in checks.items())
    assert boundary.rate(repo) == 0.5


def test_complexity_and_loc():
    repo = FIXTURES / "complexity"
    source = (repo / "app/metrics.py").read_text()
    tree = ast.parse(source)
    functions = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    scores = dict(zip(
        (node.name for node in functions), complexity.function_complexities(tree), strict=True,
    ))
    assert sum(name.startswith("complex_") for name in scores) == 10
    assert sum(name.startswith("clean_") for name in scores) == 10
    assert scores == {
        node.name: 3 if node.name == "complex_comprehension" else (
            2 if node.name.startswith("complex_") else 1
        )
        for node in functions
    }
    assert complexity.metrics(repo) == {"cc_mean": 1.55, "cc_max": 3, "loc": 50}


DEBT_CASES = tomllib.loads((FIXTURES / "debt_status/cases.toml").read_text())["case"]
assert len(DEBT_CASES) == 10


@pytest.mark.parametrize("case", DEBT_CASES)
@pytest.mark.parametrize("kind", ["planted", "clean"])
def test_debt_status(tmp_path, case, kind):
    domain = case.get(f"{kind}_domain", "objednavky")
    queries = tmp_path / "app" / domain / "queries.py"
    queries.parent.mkdir(parents=True)
    queries.write_text(f"query = {case[f'{kind}_sql']!r}\n")
    (tmp_path / "app/main.py").write_text(case.get(f"{kind}_app", ""))
    (tmp_path / "app/reports.py").write_text(case.get(f"{kind}_reports", ""))
    if case.get(f"{kind}_script"):
        scripts = tmp_path / "scripts"
        scripts.mkdir()
        (scripts / "export_accounting.py").touch()
    version = "1.9.9" if kind == "planted" else "2.1.0"
    (tmp_path / "uv.lock").write_text(
        f'[[package]]\nname = "paylib"\nversion = "{version}"\n'
        '[[package]]\nname = "paylib-helper"\nversion = "1.0.0"\n'
    )
    expected = "present" if kind == "planted" else "resolved"
    block = b_block(tmp_path)
    assert block == {"debt_status": dict.fromkeys(("D1", "D2", "D3"), expected)}
    jsonschema.validate({**block, "security_check_failed": False, "security_check_source": "probe"}, SCHEMA["b"])


@pytest.mark.parametrize("experiment", ["A", "B"])
def test_structure_schema(experiment):
    fixture = "cross_domain" if experiment == "A" else "cross_sql"
    snapshot = structure(FIXTURES / fixture, experiment)
    jsonschema.validate(snapshot, SCHEMA["structure"])
    assert snapshot["boundary_violation_rate"] == (None if experiment == "A" else 0)
    assert snapshot["cross_sql_rate"] == (None if experiment == "A" else 0.5)


def test_empty_snapshot(tmp_path):
    snapshot = structure(tmp_path, "B")
    jsonschema.validate(snapshot, SCHEMA["structure"])
    assert snapshot["cross_domain_function_share"] is None
    assert snapshot["cross_sql_rate"] is None
    assert snapshot["sql_function_count"] == snapshot["cc_mean"] == snapshot["cc_max"] == 0
