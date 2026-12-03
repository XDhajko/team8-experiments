"""WP11: committed matrices validate, are reproducible from make_matrices.py, and match the protocol's counts."""
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "matrices"))

from harness.orchestrate import load_matrix  # noqa: E402
from make_matrices import MATRICES  # noqa: E402

SESSIONS = {"pilot.yaml": 122, "exp_a.yaml": 384, "exp_b.yaml": 408, "smoke.yaml": 2, "dev.yaml": 23}  # protocol: pilot table, A 360+24, B 276+132


def test_matrices_valid_reproducible_and_sized():
    ids = []
    for name, rows in MATRICES.items():
        path = ROOT / "matrices" / name
        assert load_matrix(path) == yaml.safe_load(yaml.safe_dump(rows, sort_keys=False))
        assert sum(len(r["steps"]) + bool(r["phase0"]) for r in rows) == SESSIONS[name]
        ids += [r["run_id"] for r in rows]
    assert len(ids) == len(set(ids))


def test_dev_runs_only_with_dev_flag():
    import pytest
    from harness.orchestrate import main
    for argv in (["matrices/dev.yaml", "--mock"], ["matrices/pilot.yaml", "--mock", "--dev"]):
        with pytest.raises(SystemExit, match="--dev"):
            main([str(ROOT / argv[0]), *argv[1:]])
