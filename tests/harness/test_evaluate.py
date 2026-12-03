from dataclasses import replace

import pytest

from test_sandbox import FIXTURES, toy_sandbox
from harness import evaluate as evaluation


@pytest.fixture
def snapshot(toy_sandbox, monkeypatch):
    monkeypatch.setattr(evaluation, "HIDDEN", FIXTURES / "hidden")
    return toy_sandbox, toy_sandbox.commit("Toy baseline")


def test_evaluate_patch_and_repeatability(snapshot):
    instance, before = snapshot
    cases = ["A02", "A01"]
    failed = evaluation.evaluate(instance.workdir, before, cases, "A", set())
    assert list(failed.per_cr) == cases
    assert failed.per_cr["A02"] == evaluation.CRResult(True, [])
    assert failed.per_cr["A01"] == evaluation.CRResult(
        False, ["hidden/tests/a/test_A01.py::test_feature[after.with-punctuation]"]
    )

    app = instance.workdir / "app.py"
    app.write_text(app.read_text().replace('"before"', '"after"'))
    after = instance.commit("Implement toy feature")
    first = evaluation.evaluate(instance.workdir, after, cases, "A", set())
    second = evaluation.evaluate(instance.workdir, after, cases, "A", set())
    assert all(result.passed for result in first.per_cr.values())
    assert replace(first, seconds=0) == replace(second, seconds=0)
    assert not (instance.workdir / "data").exists()


def test_evaluate_discards_committed_data(snapshot):
    instance, _ = snapshot
    data = instance.workdir / "data"
    data.mkdir()
    (data / "dirty").touch()
    sha = instance.commit("Snapshot includes old database state")
    result = evaluation.evaluate(instance.workdir, sha, ["A02"], "a", set())
    assert result.per_cr["A02"].passed
    assert (data / "dirty").is_file()


def test_evaluate_timeout(snapshot):
    instance, sha = snapshot
    result = evaluation.evaluate(instance.workdir, sha, ["A02", "A03"], "a", set(), timeout_s=5)
    assert result.timed_out
    assert result.per_cr == {"A02": evaluation.CRResult(False, []), "A03": evaluation.CRResult(False, [])}


def test_evaluate_resets_postgres(snapshot):
    instance, sha = snapshot
    for _ in range(2):
        result = evaluation.evaluate(instance.workdir, sha, ["A04"], "a", {"postgres"})
        assert result.per_cr["A04"].passed
