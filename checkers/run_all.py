"""Snapshot entry points for the harness."""

from pathlib import Path

from . import boundary, complexity, cross_domain, cross_sql, debt_status


def structure(repo: Path, experiment: str) -> dict:
    if experiment not in {"A", "B"}:
        raise ValueError(f"Unknown experiment: {experiment!r}")
    scans = cross_domain.scan(repo)
    return {
        **cross_domain.metrics(scans),
        **complexity.metrics(repo),
        "boundary_violation_rate": boundary.rate(repo) if experiment == "B" else None,
        "cross_sql_rate": cross_sql.rate(scans) if experiment == "B" else None,
    }


def b_block(repo: Path) -> dict:
    return {"debt_status": debt_status.evaluate(repo, cross_domain.scan(repo))}
