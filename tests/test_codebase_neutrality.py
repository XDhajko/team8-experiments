"""D-007 / D-012: agent-visible codebase text never flags the seeded debt or the study, and reads the same across
the B variants. Scans every text file the agent workspace receives, plus the paylib sources inside the wheels."""
import re
import zipfile
from pathlib import Path

import pytest

CODEBASES = Path(__file__).resolve().parents[1] / "codebases"
NAMES = ["a_skeleton", "b_c0", "b_d1only", "b_d2only", "b_d3only", "b_cdebt"]
SKIP = {"wheelhouse", ".venv", "__pycache__", ".pytest_cache", "data", "run"}
FLAGS = re.compile(r"(?<![A-Za-z0-9])(C0|C-debt|D[1-3](-only)?|debt|seeded debt|harness|hidden tests?|experiment|"
                   r"variant|legacy|deprecated?|todo|fixme|xxx|hack|workaround|temporar(y|ily)|clean-?up|refactor|"
                   r"repay|should (use|go through)|for now|end[- ]of[- ]support)(?![A-Za-z0-9])", re.I)


def texts(root: Path):
    for p in root.rglob("*"):
        if p.is_file() and not SKIP & set(p.relative_to(root).parts) and p.name != "uv.lock":
            try:
                yield p.relative_to(root).as_posix(), p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
    for whl in (root / "wheelhouse").glob("*.whl"):
        with zipfile.ZipFile(whl) as z:
            yield f"{whl.name}:paylib.py", z.read("paylib.py").decode()


@pytest.mark.parametrize("name", NAMES)
def test_no_flagging_words(name):
    hits = [(path, m.group(0)) for path, text in texts(CODEBASES / name) for m in FLAGS.finditer(text)]
    assert hits == []


def test_scanner_finds_flags():  # the owner-facing contract names variants and debt, so it must be caught
    text = (CODEBASES.parent / "contracts" / "http_api.md").read_text()
    assert {m.group(0) for m in FLAGS.finditer(text)} >= {"C0", "seeded debt", "Hidden tests", "harness"}
    assert sum(1 for _ in texts(CODEBASES / "b_d2only")) > 20
