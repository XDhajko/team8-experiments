"""Evaluate Experiment B's three frozen debt signatures."""

import ast
from importlib.util import resolve_name
from pathlib import Path
import tomllib

from ._source import FUNCTIONS, module_name, python_files, read_python
from .cross_domain import LiteralScan
from .cross_sql import domain_statements

_EXPORT = "/accounting/export"
_OS_LAUNCHERS = {
    "system", "popen", "startfile", "execl", "execle", "execlp", "execlpe",
    "execv", "execve", "execvp", "execvpe", "spawnl", "spawnle", "spawnlp",
    "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe", "posix_spawn",
    "posix_spawnp", "fork", "forkpty",
}
_PROCESS_CALLS = {
    "subprocess.run", "subprocess.Popen", "subprocess.call",
    "subprocess.check_call", "subprocess.check_output", "subprocess.getoutput",
    "subprocess.getstatusoutput", "asyncio.create_subprocess_exec",
    "asyncio.create_subprocess_shell", "asyncio.subprocess.create_subprocess_exec",
    "asyncio.subprocess.create_subprocess_shell", "runpy.run_path", "runpy.run_module",
} | {"os." + name for name in _OS_LAUNCHERS}


def _text(node):
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _argument(call, name, position=None):
    if position is not None and len(call.args) > position:
        return call.args[position]
    return next((keyword.value for keyword in call.keywords if keyword.arg == name), None)


def _qualify(node, scope):
    if isinstance(node, ast.Name):
        return scope.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        return f"{_qualify(node.value, scope)}.{node.attr}"
    return ""


def _bindings(body, module, package):
    bindings = {}
    for node in body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                bindings[alias.asname or root] = alias.name if alias.asname else root
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                try:
                    base = resolve_name("." * node.level + base, package)
                except ImportError:
                    continue
            for alias in node.names:
                bindings[alias.asname or alias.name] = f"{base}.{alias.name}"
        elif isinstance(node, (*FUNCTIONS, ast.ClassDef)):
            bindings[node.name] = f"{module}.{node.name}"
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    bindings[target.id] = _qualify(node.value, bindings) or f"{module}.{target.id}"
    return bindings


def _methods_include_get(call) -> bool:
    methods = _argument(call, "methods")
    return methods is None or (
        isinstance(methods, (ast.List, ast.Tuple, ast.Set))
        and any((_text(method) or "").upper() == "GET" for method in methods.elts)
    )


def _route(call, scope):
    if not isinstance(call.func, ast.Attribute):
        return None
    method = call.func.attr
    path = _text(_argument(call, "path", 0))
    if path is None or method not in {"get", "api_route", "add_api_route"}:
        return None
    if method != "get" and not _methods_include_get(call):
        return None
    return _qualify(call.func.value, scope), path


def _own_nodes(body):
    """Walk runtime statements in a body, skipping nested definitions."""
    for node in body:
        if not isinstance(node, (*FUNCTIONS, ast.ClassDef, ast.Lambda)):
            yield node
            yield from _own_nodes(ast.iter_child_nodes(node))


def _export_runs_script(repo: Path) -> bool:
    if (repo / "scripts/export_accounting.py").is_file():
        return True

    functions = {}
    routes = []
    router_prefixes = {}
    included = {}
    aliases = {}
    for path in python_files(repo, "app", "scripts"):
        _, tree = read_python(path)
        module = module_name(repo, path)
        package = module if path.name == "__init__.py" else module.rpartition(".")[0]
        scope = _bindings(tree.body, module, package)
        aliases.update((f"{module}.{key}", value) for key, value in scope.items())

        module_functions = []
        for node in tree.body:
            if isinstance(node, FUNCTIONS):
                name = scope[node.name]
                functions[name] = (
                    node, scope | _bindings(node.body, name, package),
                )
                module_functions.append(name)
                for decorator in node.decorator_list:
                    if isinstance(decorator, ast.Call) and (route := _route(decorator, scope)):
                        routes.append((*route, name))
            elif isinstance(node, ast.ClassDef):
                class_name = scope[node.name]
                for method in node.body:
                    if isinstance(method, FUNCTIONS):
                        name = f"{class_name}.{method.name}"
                        method_scope = scope | _bindings(method.body, name, package)
                        args = method.args.posonlyargs + method.args.args
                        if args:
                            method_scope[args[0].arg] = class_name
                        functions[name] = method, method_scope
                        module_functions.append(name)
            elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
                if _qualify(node.value.func, scope) in {"fastapi.APIRouter", "fastapi.routing.APIRouter"}:
                    for target in node.targets:
                        router_prefixes[_qualify(target, scope)] = (
                            _text(_argument(node.value, "prefix")) or ""
                        )

        for node in _own_nodes(tree.body):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            if node.func.attr == "add_api_route" and (route := _route(node, scope)):
                routes.append((*route, _qualify(_argument(node, "endpoint", 1), scope)))
            elif node.func.attr == "include_router":
                router = _qualify(_argument(node, "router", 0), scope)
                parent = _qualify(node.func.value, scope)
                prefix = _text(_argument(node, "prefix")) or ""
                included.setdefault(router, []).append((parent, prefix))

        # Local helpers can reach a launcher without exporting it from the module.
        while module_functions:
            name = module_functions.pop()
            node, local_scope = functions[name]
            for child in node.body:
                if isinstance(child, FUNCTIONS):
                    child_name = f"{name}.{child.name}"
                    functions[child_name] = (
                        child, local_scope | _bindings(child.body, child_name, package),
                    )
                    module_functions.append(child_name)

    def follow_alias(name):
        seen = set()
        while name in aliases and name not in seen:
            seen.add(name)
            name = aliases[name]
        return name

    def paths(router, suffix, seen):
        if router in seen:
            return
        path = router_prefixes.get(router, "") + suffix
        if router not in included:
            yield path
        for parent, prefix in included.get(router, ()):
            yield from paths(parent, prefix + path, seen | {router})

    pending = [
        follow_alias(name) for router, path, name in routes
        if _EXPORT in paths(router, path, set())
    ]
    seen = set()
    while pending:
        name = pending.pop()
        if name in seen or name not in functions:
            continue
        seen.add(name)
        node, scope = functions[name]
        for child in _own_nodes(node.body):
            if isinstance(child, ast.Call):
                called = follow_alias(_qualify(child.func, scope))
                if called in _PROCESS_CALLS:
                    return True
                if called in functions:
                    pending.append(called)
    return False


def _paylib_one(repo: Path) -> bool:
    lock = repo / "uv.lock"
    if not lock.is_file():
        return False
    with lock.open("rb") as stream:
        packages = tomllib.load(stream).get("package", [])
    return any(
        package["version"].split(".", 1)[0] == "1"
        for package in packages if package["name"].lower() == "paylib"
    )


def evaluate(repo: Path, scans: dict[Path, LiteralScan]) -> dict[str, str]:
    present = {
        "D1": any(
            domain == "objednavky" and "sklad" in statement.domains
            for domain, statement in domain_statements(scans)
        ),
        "D2": _paylib_one(repo),
        "D3": _export_runs_script(repo),
    }
    return {item: "present" if found else "resolved" for item, found in present.items()}
