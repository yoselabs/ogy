"""List Python files still importing a v1 module or an Order step's named targets."""

from __future__ import annotations

import argparse
import ast
import keyword
import os
import re
import stat
import sys
from pathlib import Path
lazy from collections.abc import Iterator


def step_targets(root: Path, step: str) -> set[str]:
    """Read the explicit Importer targets line of a numbered Order step."""
    text = (root / "docs/thoughts/v1-retirement.md").read_text(encoding="utf-8")
    headings = list(re.finditer(r"^[^\S\n]*##[^\S\n]+[^\n]*(?:\n|\Z)", text, re.MULTILINE))
    orders = [
        (heading, text[heading.end() : headings[index + 1].start() if index + 1 < len(headings) else len(text)])
        for index, heading in enumerate(headings)
        if re.match(r"## order\b", " ".join(heading[0].split()).casefold())
    ]
    message = f"Order step {step} has no valid Importer targets declaration: expected one step and one complete backticked list on one line"
    if len(orders) != 1 or not re.match(r"^## Order\b", orders[0][0][0]):
        raise ValueError(message)
    blocks = re.findall(rf"^{re.escape(step)}\. (.*?)(?=^\d+\. |\Z)", orders[0][1], re.MULTILINE | re.DOTALL)
    if len(blocks) != 1:
        raise ValueError(message)
    candidates = [line for line in blocks[0].splitlines() if re.match(r"importer targets *:", " ".join(line.split()).casefold())]
    declarations = re.findall(r"^[ \t]*Importer targets:([^\n]*)", blocks[0], re.MULTILINE)
    module = r"`ogy(?:\.[A-Za-z_]\w*)+`"
    if len(candidates) != 1 or len(declarations) != 1 or not re.fullmatch(rf" {module}(?:, {module})*\.[ \t]*", declarations[0]):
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
    return {name.removeprefix("src.") for name in names}


def python_paths(root: Path) -> Iterator[Path]:
    """Skip symlinks (not source); propagate classification and enumeration errors."""
    with os.scandir(root) as entries:
        for entry in entries:
            if entry.is_symlink():
                continue
            if entry.is_dir():
                yield from python_paths(Path(entry.path))
            elif entry.name.endswith(".py"):
                if not entry.is_file():
                    message = f"Not a regular Python file: {entry.path}"
                    raise ValueError(message)
                yield Path(entry.path)


def direct_target(root: Path, target: str) -> set[str]:
    """Require an importable module name backed by a source module or package."""
    if not all(part.isidentifier() and not keyword.iskeyword(part) for part in target.split(".")):
        message = f"Invalid module target: {target}"
        raise ValueError(message)
    path = root / "src" / Path(*target.split("."))
    for candidate in (path.with_suffix(".py"), path / "__init__.py"):
        try:
            mode = candidate.stat().st_mode
        except FileNotFoundError:
            continue
        if stat.S_ISREG(mode):
            return {target}
    message = f"Module target {target} does not exist under src/ in root {root}"
    raise ValueError(message)


def importers(root: Path, targets: set[str]) -> list[str]:
    """Return sorted, unique relative paths; a file that does not parse fails the scan."""
    if not stat.S_ISDIR(root.stat().st_mode):
        message = f"Invalid root {root}: expected a directory containing src/, tests/ or tools/"
        raise ValueError(message)
    found: list[str] = []
    targets = {target.removesuffix(".__init__") for target in targets}
    scanned = False
    for folder in ("src", "tests", "tools"):
        scan_root = root / folder
        if scan_root.is_symlink():
            continue
        try:
            mode = scan_root.stat().st_mode
        except FileNotFoundError:
            continue
        if not stat.S_ISDIR(mode):
            message = f"Invalid scan root: {scan_root}"
            raise ValueError(message)
        scanned = True
        for path in python_paths(scan_root):
            relative = path.relative_to(root)
            parts = relative.parts[1:] if folder == "src" else relative.parts
            package = parts[:-1]
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(relative))
            names = imported_names(tree, package)
            if any(name == target or name.startswith(target + ".") for target in targets for name in names):
                found.append(relative.as_posix())
    if not scanned:
        message = f"Invalid root {root}: expected src/, tests/ or tools/"
        raise ValueError(message)
    return sorted(found)


def main(argv: list[str] | None = None) -> int:
    """Print importers; --none-ok fails with exit 1 while any remain."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("target", help="module such as ogy.cli, or a numbered Order step in docs/thoughts/v1-retirement.md")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="repository to scan")
    parser.add_argument("--none-ok", action="store_true", help="exit 1 if any importer remains; exit 0 when none remain")
    args = parser.parse_args(argv)
    try:
        targets = step_targets(args.root, args.target) if args.target.isdecimal() else direct_target(args.root, args.target)
        found = importers(args.root, targets)
    except (OSError, SyntaxError, ValueError) as error:
        parser.error(str(error))
    sys.stdout.write("".join(f"{path}\n" for path in found))
    return int(args.none_ok and bool(found))


if __name__ == "__main__":
    raise SystemExit(main())
