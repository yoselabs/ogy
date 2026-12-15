"""List Python files still importing a v1 module or an Order step's named targets."""

from __future__ import annotations

import argparse
import ast
import os
import re
import sys
from pathlib import Path


def step_targets(root: Path, step: str) -> set[str]:
    """Read the explicit Importer targets line of a numbered Order step."""
    text = (root / "docs/thoughts/v1-retirement.md").read_text(encoding="utf-8")
    order = re.search(r"^## Order\b[^\n]*\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    blocks = re.findall(rf"^{re.escape(step)}\. (.*?)(?=^\d+\. |\Z)", order[1], re.MULTILINE | re.DOTALL) if order else []
    message = f"Order step {step} has no valid Importer targets declaration: expected one step and one complete backticked list on one line"
    if len(blocks) != 1:
        raise ValueError(message)
    declarations = re.findall(r"^[ \t]*Importer targets:([^\n]*)", blocks[0], re.MULTILINE)
    module = r"`ogy(?:\.[A-Za-z_]\w*)+`"
    if len(declarations) != 1 or not re.fullmatch(rf" {module}(?:, {module})*\.[ \t]*", declarations[0]):
        raise ValueError(message)
    tail = blocks[0].split("Importer targets:", 1)[1]
    if tail.strip() != declarations[0].strip():
        raise ValueError(message)
    return {name.strip("`") for name in declarations[0].strip().removesuffix(".").split(", ")}


def imported_names(tree: ast.AST, package: tuple[str, ...]) -> set[str]:
    """Resolve import nodes, including Python 3.15 lazy nodes, without executing code."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            prefix = package[: len(package) - node.level + 1] if node.level else ()
            base = ".".join((*prefix, *((node.module or "").split(".") if node.module else ())))
            names.add(base)
            names.update(f"{base}.{alias.name}" for alias in node.names if alias.name != "*")
    return names


def scan_error(error: OSError) -> None:
    """Refuse an incomplete traversal instead of silently skipping a directory."""
    raise error


def importers(root: Path, targets: set[str]) -> list[str]:
    """Return sorted, unique relative paths; a file that does not parse fails the scan."""
    if not root.is_dir() or not any((root / folder).is_dir() for folder in ("src", "tests", "tools")):
        message = f"Invalid root {root}: expected a directory containing src/, tests/ or tools/"
        raise ValueError(message)
    found: list[str] = []
    for folder in ("src", "tests", "tools"):
        scan_root = root / folder
        try:
            scan_root.stat()
        except FileNotFoundError:
            continue
        paths = (
            Path(directory) / name
            for directory, _, files in os.walk(scan_root, onerror=scan_error)
            for name in files
            if name.endswith(".py")
        )
        for path in paths:
            relative = path.relative_to(root)
            parts = relative.parts[1:] if folder == "src" else relative.parts
            package = parts[:-1]
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(relative))
            names = imported_names(tree, package)
            if any(name == target or name.startswith(target + ".") for target in targets for name in names):
                found.append(relative.as_posix())
    return sorted(found)


def main(argv: list[str] | None = None) -> int:
    """Print importers; --none-ok fails with exit 1 while any remain."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("target", help="module such as ogy.cli, or a numbered Order step in docs/thoughts/v1-retirement.md")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="repository to scan")
    parser.add_argument("--none-ok", action="store_true", help="exit 1 if any importer remains; exit 0 when none remain")
    args = parser.parse_args(argv)
    try:
        targets = step_targets(args.root, args.target) if args.target.isdecimal() else {args.target}
        found = importers(args.root, targets)
    except (OSError, SyntaxError, ValueError) as error:
        parser.error(str(error))
    sys.stdout.write("".join(f"{path}\n" for path in found))
    return int(args.none_ok and bool(found))


if __name__ == "__main__":
    raise SystemExit(main())
