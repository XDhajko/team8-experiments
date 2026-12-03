"""WP6: prompts never name a methodology, and use the file conventions the WP8 fidelity checks read."""
import re
from pathlib import Path

import pytest

P = Path(__file__).resolve().parents[1] / "prompts"
FILES = ["base.md", "condition_bduf.md", "condition_agile.md", "condition_lean.md", "phase0_bduf.md", "phase0_lean.md"]
BANNED = re.compile(r"\b(BDUF|big design|agile|lean|scrum|XP|extreme programming|emergent|coplien|waterfall|kanban|TDD|test[- ]driven|up[- ]?front)\b", re.I)


@pytest.mark.parametrize("name", FILES)
def test_no_methodology_names(name):
    text = (P / name).read_text()
    assert not BANNED.search(text), BANNED.search(text).group(0)


def test_conventions_match_fidelity_checks():
    t = {n: (P / n).read_text() for n in FILES}
    assert "docs/design.md" in t["phase0_bduf.md"] and "docs/design.md" in t["condition_bduf.md"]  # filename contains "design"
    for n in ("phase0_bduf.md", "phase0_lean.md"):
        assert "`ID | Decision | Reason | Category`" in t[n]
    assert "`ID | Decision | Trigger event`" in t["phase0_lean.md"]
    assert "docs/decisions/" in t["condition_lean.md"] and "deferred decision's ID" in t["condition_lean.md"]
    assert '"No refactoring needed because"' in t["condition_agile.md"]
