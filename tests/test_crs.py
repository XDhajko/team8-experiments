"""Every CR file validates against the frozen schema, the set is complete, and feature CRs never hint at architecture."""
import json
import re
from pathlib import Path

import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "contracts/cr_schema.json").read_text())
FILES = sorted((ROOT / "crs").glob("*/*.yaml"))
EXPECTED = {f"A0{i}" for i in range(1, 5)} | {f"A0{i}{s}" for i in range(5, 10) for s in "vs"} | {"A10"} \
    | {f"B{i:02d}" for i in range(1, 11)} | {"R-D1", "R-D2", "R-D3"}
ARCH = re.compile(r"\b(modules?|services?|tables?|layers?|class(es)?|repositor(y|ies)|architecture|components?|packages?|microservices?|BDUF|agile|lean)\b", re.I)


def load(p):
    return yaml.safe_load(p.read_text())


def test_all_28_present():
    assert {load(p)["id"] for p in FILES} == EXPECTED


@pytest.mark.parametrize("p", FILES, ids=lambda p: p.stem)
def test_cr_valid(p):
    cr = load(p)
    jsonschema.validate(cr, SCHEMA)
    assert p.stem == cr["id"]
    assert (cr["contract"] is not None) == (cr["id"] in {"A07v", "A08v"})
    assert (cr["experiment"] == "B") == bool(cr["debt_items"]) or cr["id"] in {"B01", "B07"}
    if cr["type"] != "repayment":
        assert not ARCH.search(cr["text"]), ARCH.search(cr["text"]).group(0)
        assert 2 <= len(re.findall(r"[.!?](\s|$)", cr["text"])) <= 5
