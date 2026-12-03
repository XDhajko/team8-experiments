"""Cyclomatic complexity and Python source lines in the snapshot."""

import ast
import io
from pathlib import Path
from statistics import mean
import tokenize

from radon.visitors import ComplexityVisitor

from ._source import FUNCTIONS, python_files, read_python


def function_complexities(tree: ast.AST) -> list[int]:
    # Running Radon on each definition also covers nested functions and methods
    # inside classes defined in a function.
    return [
        ComplexityVisitor.from_ast(node).functions[0].complexity
        for node in ast.walk(tree) if isinstance(node, FUNCTIONS)
    ]


def code_lines(source: str, tree: ast.AST) -> int:
    lines = source.splitlines()

    def position(line, byte_column):
        # AST columns count UTF-8 bytes, while tokenize columns count characters.
        text = lines[line - 1].encode()[:byte_column].decode()
        return line, len(text)

    docstrings = {}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, *FUNCTIONS)):
            continue
        if ast.get_docstring(node) is None:
            continue
        expression = node.body[0]
        start = position(expression.lineno, expression.col_offset)
        end = position(expression.end_lineno, expression.end_col_offset)
        for line in range(expression.lineno, expression.end_lineno + 1):
            docstrings[line] = start, end
    ignored = {
        tokenize.COMMENT, tokenize.NEWLINE, tokenize.NL, tokenize.INDENT,
        tokenize.DEDENT, tokenize.ENDMARKER,
    }
    counted = set()
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type in ignored:
            continue
        span = docstrings.get(token.start[0])
        if span is not None and span[0] <= token.start and token.end <= span[1]:
            continue
        counted.update(
            line for line in range(token.start[0], token.end[0] + 1)
            if lines[line - 1].strip()
        )
    return len(counted)


def metrics(repo: Path) -> dict:
    complexities = []
    loc = 0
    for path in python_files(repo, "."):
        source, tree = read_python(path)
        complexities.extend(function_complexities(tree))
        loc += code_lines(source, tree)
    return {
        "cc_mean": mean(complexities) if complexities else 0,
        "cc_max": max(complexities, default=0),
        "loc": loc,
    }
