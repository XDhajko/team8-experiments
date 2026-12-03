"""Read-only Python source and manifest helpers."""

import ast
import json
from pathlib import Path
import tokenize

MANIFEST = json.loads(
    (Path(__file__).resolve().parents[1] / "contracts/codebase_manifest.json").read_text(
        encoding="utf-8"
    )
)
PACKAGES = {
    domain: config
    for domain, config in MANIFEST["b_packages"].items()
    if isinstance(config, dict)
}
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def python_files(repo: Path, *roots: str):
    for root in roots:
        directory = repo / root
        if directory.is_symlink():
            continue
        for parent, directories, files in directory.walk():
            directories[:] = sorted(name for name in directories if not name.startswith("."))
            for name in sorted(files):
                path = parent / name
                if name.endswith(".py") and not name.startswith(".") and not path.is_symlink():
                    yield path


def read_python(path: Path):
    with tokenize.open(path) as source_file:
        source = source_file.read()
    return source, ast.parse(source, filename=str(path))


def module_name(repo: Path, path: Path) -> str:
    parts = path.relative_to(repo).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)
