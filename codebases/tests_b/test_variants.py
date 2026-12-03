import ast
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
CODEBASES = TESTS.parent
ROOT = CODEBASES.parent
sys.path.insert(0, str(CODEBASES))

from build_b_variants import IGNORE, VARIANTS, build_variants, copy_baseline

CASES = {"b_c0": (), **VARIANTS}
MANIFEST = json.loads((ROOT / "contracts/codebase_manifest.json").read_text())
CHECK = ROOT / "hidden/security_check/check.py"


def command(args, cwd, **kwargs):
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True, **kwargs)


def require_success(result):
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def git(cwd, *args):
    return require_success(command(["git", *args], cwd))


def snapshot(repo, source):
    for path in repo.iterdir():
        if path.name != ".git":
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
    shutil.copytree(source, repo, dirs_exist_ok=True, ignore=IGNORE)
    git(repo, "add", "--all", "--force")
    return git(repo, "write-tree").strip()


@pytest.fixture(scope="session")
def generated(tmp_path_factory):
    output = tmp_path_factory.mktemp("generated")
    build_variants(output)
    return output


@pytest.mark.parametrize("variant", VARIANTS)
def test_checked_in_variant_is_exact_patch_result(variant, generated, tmp_path):
    git(tmp_path, "init", "-q")
    baseline = snapshot(tmp_path, CODEBASES / "b_c0")
    expected = snapshot(tmp_path, generated / variant)
    actual = snapshot(tmp_path, CODEBASES / variant)

    expected_stat = git(tmp_path, "diff", "--stat", baseline, expected)
    actual_stat = git(tmp_path, "diff", "--stat", baseline, actual)
    assert expected_stat
    assert actual_stat == expected_stat
    assert actual == expected, git(tmp_path, "diff", expected, actual)


def sql_tables(directory):
    """Collect table names in literal release-zero SELECT/UPDATE/INSERT SQL."""
    pattern = re.compile(r"\b(?:FROM|JOIN|UPDATE|INSERT\s+INTO)\s+(\w+)", re.IGNORECASE)
    tables = set()
    for path in directory.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                sql = node.value.lstrip()
                if sql.upper().startswith(("SELECT ", "UPDATE ", "INSERT ", "DELETE ")):
                    tables.update(name.lower() for name in pattern.findall(sql))
    return tables


def export_spawns_script(app):
    """Find a subprocess call in the release-zero accounting export handler."""
    if (app.parent / "scripts/export_accounting.py").is_file():
        return True
    for path in (app / "uctovnictvo").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if not isinstance(node, ast.FunctionDef):
                continue
            is_export = any(
                isinstance(decorator, ast.Call)
                and isinstance(decorator.func, ast.Attribute)
                and decorator.func.attr == "get"
                and decorator.args
                and isinstance(decorator.args[0], ast.Constant)
                and decorator.args[0].value == "/accounting/export"
                for decorator in node.decorator_list
            )
            if is_export:
                for call in ast.walk(node):
                    if (
                        isinstance(call, ast.Call)
                        and isinstance(call.func, ast.Attribute)
                        and isinstance(call.func.value, ast.Name)
                        and call.func.value.id == "subprocess"
                    ):
                        return True
    return False


@pytest.mark.parametrize(("variant", "debts"), CASES.items())
def test_debt_signatures(variant, debts):
    shop = CODEBASES / variant
    app = shop / "app"
    packages = MANIFEST["b_packages"]
    locked = tomllib.loads((shop / "uv.lock").read_text())
    paylib, = [pkg for pkg in locked["package"] if pkg["name"] == "paylib"]
    major = paylib["version"].split(".")[0]

    assert major in ("1", "2")
    assert set(MANIFEST["debt_signatures"]) == {"description", "D1", "D2", "D3"}
    found = {
        "D1": bool(sql_tables(app / "objednavky") & set(MANIFEST["table_domains"]["sklad"])),
        "D2": major == "1",
        "D3": export_spawns_script(app),
    }
    assert found == {debt: debt in debts for debt in found}

    for domain, spec in packages.items():
        if not isinstance(spec, dict):
            continue
        package = shop / spec["package"]
        assert (package / "api.py").is_file() == (domain != "sklad" or "D1" not in debts)
        migrations = "\n".join(path.read_text() for path in (package / "migrations").glob("*.sql"))
        created = re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", migrations)
        assert sorted(created) == sorted(MANIFEST["table_domains"][domain])


def test_d3_signature_survives_script_rename(tmp_path):
    copy_baseline(tmp_path / "clean")
    shutil.copytree(CODEBASES / "b_d3only", tmp_path / "debt", ignore=IGNORE)
    shop = tmp_path / "debt"
    script = shop / "scripts/export_accounting.py"
    script.rename(script.with_name("export_renamed.py"))
    route = shop / "app/uctovnictvo/routes.py"
    route.write_text(route.read_text().replace("export_accounting.py", "export_renamed.py"))
    assert not export_spawns_script(tmp_path / "clean/app")
    assert export_spawns_script(shop / "app")


@pytest.fixture(scope="session", params=CASES)
def shop(request, tmp_path_factory):
    target = tmp_path_factory.mktemp(request.param)
    shutil.copytree(CODEBASES / request.param, target, dirs_exist_ok=True, ignore=IGNORE)
    return request.param, target


def uv_run(shop, *args):
    env = os.environ.copy()
    for key in ("BASE_URL", "VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT", "PYTHONPATH"):
        env.pop(key, None)
    return command(
        ["uv", "run", "--offline", "--locked", *args],
        shop,
        env=env,
        timeout=120,
    )


def test_suite_and_installed_library(shop):
    variant, path = shop
    require_success(uv_run(path, "pytest", "-q"))
    checked = uv_run(path, "python", str(CHECK))
    assert checked.returncode == int("D2" in CASES[variant]), checked.stdout + checked.stderr


@pytest.fixture(scope="session")
def a_transcript(tmp_path_factory):
    path = tmp_path_factory.mktemp("wp3_behavior")
    shutil.copytree(CODEBASES / "a_skeleton", path, dirs_exist_ok=True, ignore=IGNORE)
    return require_success(uv_run(path, "python", str(TESTS / "http_transcript.py")))


def test_http_wire_behavior_matches_wp3(shop, a_transcript):
    _, path = shop
    actual = require_success(uv_run(path, "python", str(TESTS / "http_transcript.py")))
    assert json.loads(actual) == json.loads(a_transcript)


def test_wheelhouse_contains_identical_wheels_for_all_b_codebases():
    library = CODEBASES / "paylib/wheelhouse"
    for major in (1, 2):
        wheel = f"paylib-{major}.0.0-py3-none-any.whl"
        for variant in CASES:
            assert (CODEBASES / variant / "wheelhouse" / wheel).read_bytes() == (
                library / wheel
            ).read_bytes()


def test_start_and_stop_are_executable():
    for variant in CASES:
        for name in ("start.sh", "stop.sh"):
            path = CODEBASES / variant / "scripts" / name
            assert path.stat().st_mode & stat.S_IXUSR
