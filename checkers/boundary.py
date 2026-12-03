"""Check the manifest's ordered package pairs with import-linter."""

import ast
from importlib.util import resolve_name
from itertools import permutations
from pathlib import Path

from grimp import ImportGraph
from importlinter.configuration import configure
from importlinter.contracts.forbidden import ForbiddenContract

from ._source import PACKAGES, module_name, python_files, read_python


def _imports(node, package, modules):
    if isinstance(node, ast.Import):
        for alias in node.names:
            yield alias.name
    elif isinstance(node, ast.ImportFrom):
        base = node.module or ""
        if node.level:
            try:
                base = resolve_name("." * node.level + base, package)
            except ImportError:
                return
        for alias in node.names:
            candidate = f"{base}.{alias.name}"
            yield candidate if candidate in modules else base


def _graph(repo: Path, packages: set[str]) -> ImportGraph:
    graph = ImportGraph()
    files = {module_name(repo, path): path for path in python_files(repo, "app")}
    modules = packages | files.keys()
    for module in tuple(modules):
        parts = module.split(".")
        modules.update(".".join(parts[:index]) for index in range(1, len(parts)))
    for module in modules:
        graph.add_module(module)
    for module, path in files.items():
        package = module if path.name == "__init__.py" else module.rpartition(".")[0]
        source, tree = read_python(path)
        lines = source.splitlines()
        for node in ast.walk(tree):
            for target in _imports(node, package, modules):
                if target.startswith("app."):
                    graph.add_import(
                        importer=module, imported=target, line_number=node.lineno,
                        line_contents=lines[node.lineno - 1],
                    )
    return graph


def checks(repo: Path) -> dict[tuple[str, str], bool]:
    """Return whether each source/target pair's contract is kept."""
    packages = {
        domain: config["package"].replace("/", ".")
        for domain, config in PACKAGES.items()
    }
    configure()
    graph = _graph(repo, set(packages.values()))
    kept = {}
    for source, target in permutations(packages, 2):
        target_package = packages[target]
        api = PACKAGES[target]["public_api"]
        private_modules = sorted(
            name for name in graph.modules
            if (name == target_package or name.startswith(target_package + "."))
            and name != api and not name.startswith(api + ".")
        )
        source_modules = sorted(
            name for name in graph.modules
            if name == packages[source] or name.startswith(packages[source] + ".")
        )
        contract = ForbiddenContract(
            name=f"{source} -> {target}",
            session_options={"root_packages": ["app"]},
            contract_options={
                "source_modules": source_modules,
                "forbidden_modules": private_modules,
                "as_packages": "False",
                "allow_indirect_imports": "True",
            },
        )
        kept[source, target] = contract.check(graph, verbose=False).kept
    return kept


def rate(repo: Path) -> float:
    results = checks(repo)
    return sum(not kept for kept in results.values()) / len(results)
