"""Measure SQL statements crossing Experiment B's package boundaries."""

from pathlib import Path

from ._source import PACKAGES
from .cross_domain import LiteralScan, Statement


def domain_statements(scans: dict[Path, LiteralScan]):
    for path, literals in scans.items():
        for domain, config in PACKAGES.items():
            if path.is_relative_to(config["package"]):
                for statement in literals.statements:
                    yield domain, statement
                break


def crosses_boundary(domain: str, statement: Statement) -> bool:
    return bool(statement.domains - {domain})


def rate(scans: dict[Path, LiteralScan]) -> float | None:
    total = cross_domain = 0
    for domain, statement in domain_statements(scans):
        total += 1
        cross_domain += crosses_boundary(domain, statement)
    return cross_domain / total if total else None
