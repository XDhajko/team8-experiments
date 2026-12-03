"""Measure the domains referenced by SQL written directly in functions."""

import ast
from dataclasses import dataclass
from pathlib import Path
import re

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError
from sqlglot.optimizer.scope import traverse_scope

from ._source import MANIFEST, python_files, read_python

_BASE_DOMAINS = {
    table: domain
    for domain, tables in MANIFEST["table_domains"].items()
    if isinstance(tables, list)
    for table in tables
}
_LATER_KEYWORDS = {
    domain: keywords
    for domain, keywords in MANIFEST["later_tables"].items()
    if isinstance(keywords, list)
}
_SQL_START = re.compile(
    r"(?:\(\s*)*(?:SELECT|WITH|VALUES|INSERT|REPLACE|UPDATE|DELETE|MERGE|CREATE|ALTER|DROP|"
    r"TRUNCATE|PRAGMA|EXPLAIN|BEGIN|COMMIT|ROLLBACK|SAVEPOINT|RELEASE|"
    r"GRANT|REVOKE|SET|SHOW|VACUUM|ANALYZE|COPY|ATTACH|DETACH)\b",
    re.IGNORECASE,
)
_LEADING_COMMENTS = re.compile(r"^(?:\s|--[^\n]*|/\*[\s\S]*?\*/)*")
# psycopg placeholders are processed by the driver, before SQL reaches PostgreSQL.
_PG_PARAMETERS = re.compile(
    r"'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"|%\([^)]+\)[sbt]|%[sbt]"
)


def table_domain(table: str) -> str | None:
    table = table.lower()
    if table in _BASE_DOMAINS:
        return _BASE_DOMAINS[table]
    matches = [
        domain for domain, keywords in _LATER_KEYWORDS.items()
        if any(keyword in table for keyword in keywords)
    ]
    return matches[0] if len(matches) == 1 else None


@dataclass(frozen=True)
class Statement:
    tables: frozenset[str]

    @property
    def domains(self) -> set[str]:
        return {domain for table in self.tables if (domain := table_domain(table))}


def _statement(expression: exp.Expression) -> Statement:
    # A CTE name is a query-local reference. The definition supplies its tables.
    cte_references = {
        id(table)
        for scope in traverse_scope(expression)
        for table in scope.tables
        if not table.db and table.name in scope.cte_sources
    }
    # sqlglot's DML scope traversal can omit the top-level DELETE/UPDATE body.
    if not isinstance(expression, exp.Query):
        with_clause = expression.args.get("with_")
        cte_names = {
            cte.alias_or_name.lower() for cte in with_clause.expressions
        } if with_clause else set()
        target = expression.args.get("this")
        if isinstance(target, exp.Schema):
            target = target.this
        cte_references.update(
            id(table)
            for table in expression.find_all(exp.Table)
            if table is not target and not table.db and table.name.lower() in cte_names
        )
    return Statement(frozenset(
        table.name.lower()
        for table in expression.find_all(exp.Table)
        if isinstance(table.this, exp.Identifier)
        and table.arg_key != "indexed"
        and id(table) not in cte_references
    ))


def parse_literal(value: str) -> list[Statement] | None:
    """Return statements, [] for other strings, or None for unparsed SQL."""
    start = _LEADING_COMMENTS.match(value).end()
    if not _SQL_START.match(value, start):
        return []
    # SQLite accepts REPLACE as shorthand for INSERT OR REPLACE. The
    # latter form lets sqlglot expose the target as a table.
    sqlite_value = value[:start] + re.sub(
        r"^REPLACE(?=\s+INTO\b)", "INSERT OR REPLACE", value[start:],
        flags=re.IGNORECASE,
    )
    pg_value = _PG_PARAMETERS.sub(
        lambda match: "?" if match[0].startswith("%") else match[0],
        value,
    )
    for dialect, sql in (("sqlite", sqlite_value), ("postgres", pg_value)):
        try:
            expressions = [
                expression for expression in sqlglot.parse(sql, read=dialect)
                if expression is not None and not isinstance(expression, exp.Semicolon)
            ]
        except SqlglotError:
            continue
        if expressions and all(
            not isinstance(expression, (exp.Alias, exp.Column, exp.Identifier))
            for expression in expressions
        ):
            return [_statement(expression) for expression in expressions]
    return None


class LiteralScan(ast.NodeVisitor):
    def __init__(self):
        self.by_function: dict[ast.AST, list[Statement]] = {}
        self.statements: list[Statement] = []
        self.unparsed = 0
        self._function: ast.AST | None = None

    def visit_Constant(self, node):
        if not isinstance(node.value, str):
            return
        statements = parse_literal(node.value)
        if statements is None:
            self.unparsed += 1
            return
        self.statements.extend(statements)
        if self._function is not None:
            self.by_function[self._function].extend(statements)

    def visit_FunctionDef(self, node):
        self.visit(node.args)
        for decorator in node.decorator_list:
            self.visit(decorator)
        if node.returns is not None:
            self.visit(node.returns)
        self.by_function[node] = []
        self._visit_body(node.body, node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        for expression in (*node.bases, *node.keywords, *node.decorator_list):
            self.visit(expression)
        self._visit_body(node.body, None)

    def visit_Lambda(self, node):
        self.visit(node.args)
        self.by_function[node] = []
        self._visit_body([node.body], node)

    def _visit_body(self, body, owner):
        enclosing = self._function
        self._function = owner
        for node in body:
            self.visit(node)
        self._function = enclosing


def scan(repo: Path) -> dict[Path, LiteralScan]:
    scans = {}
    for path in python_files(repo, "app", "scripts"):
        _, tree = read_python(path)
        literals = LiteralScan()
        literals.visit(tree)
        scans[path.relative_to(repo)] = literals
    return scans


def metrics(scans: dict[Path, LiteralScan]) -> dict:
    count = cross_domain = unparsed = 0
    unmapped = set()
    for literals in scans.values():
        unparsed += literals.unparsed
        unmapped.update(
            table for statement in literals.statements
            for table in statement.tables if table_domain(table) is None
        )
        for statements in literals.by_function.values():
            domains = {domain for statement in statements for domain in statement.domains}
            count += bool(domains)
            cross_domain += len(domains) > 1
    return {
        "cross_domain_function_share": cross_domain / count if count else None,
        "sql_function_count": count,
        "unparsed_sql": unparsed,
        "unmapped_tables": sorted(unmapped),
    }
