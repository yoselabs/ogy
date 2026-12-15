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


def markdown_heading(line: str) -> tuple[int, str] | None:
    """Recognise an ATX heading and normalise its title whitespace."""
    stripped = line.lstrip(" ")
    if len(line) - len(stripped) > 3:
        return None
    marker, separator, title = stripped.replace("\t", " ").partition(" ")
    if separator and 1 <= len(marker) <= 6 and set(marker) == {"#"}:
        return len(marker), " ".join(title.split())
    return None


def unfenced_text(text: str) -> str:
    text = re.sub(r"<!--.*?(?:-->|\Z)", "\n", text, flags=re.DOTALL)
    lines = []
    fence = ""
    for line in text.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = ""
        elif marker:
            fence = marker[1]
        elif not line.startswith(("    ", "\t")):
            lines.append(line)
        else:
            lines.append("")
        if marker or fence:
            lines.append("")
    return "\n".join(lines)


def table_cells(line: str) -> list[str]:
    """Split a complete table row at unescaped pipes, preserving escape pairs."""
    if not line.startswith("|") or not line.rstrip().endswith("|"):
        return []
    cells: list[str] = []
    cell = ""
    escaped = False
    for char in line.rstrip()[1:]:
        if char == "|" and not escaped:
            cells.append(cell.strip())
            cell = ""
        else:
            cell += char
        escaped = char == "\\" and not escaped
    return cells if not cell else []


def order_steps(lines: list[str]) -> dict[str, list[str]]:
    """Split numbered list items, refusing duplicate numbers and unsupported list markers."""
    steps: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in lines:
        words = line.split()
        marker = words[0] if words else ""
        if marker.endswith(".") and marker[:-1].isdecimal():
            number = str(int(marker[:-1]))
            if number in steps or len(words) < 2:
                message = f"Duplicate or empty Order step: {marker}"
                raise ValueError(message)
            current = []
            steps[number] = current
        elif marker in {"-", "+", "*"} or (marker and marker[0].isdecimal()) or markdown_heading(line):
            message = f"Unknown Order step shape: {line.strip()}"
            raise ValueError(message)
        if current is not None:
            current.append(line)
    return steps


def step_targets(root: Path, step: str) -> set[str]:
    """Read the explicit Importer targets line of a numbered Order step."""
    text = (root / "docs/thoughts/v1-retirement.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    orders: list[list[str]] = []
    current: list[str] | None = None
    for line in lines:
        heading = markdown_heading(line)
        if heading and heading[0] <= 2:
            current = None
            if heading[0] == 2 and heading[1].partition(" ")[0].casefold() == "order":
                current = []
                orders.append(current)
        elif current is not None:
            current.append(line)
    message = f"Order step {step} has no valid Importer targets declaration: expected one step and one complete backticked list on one line"
    if len(orders) != 1:
        raise ValueError(message)
    try:
        block = "\n".join(order_steps(orders[0])[step])
    except (KeyError, ValueError) as error:
        raise ValueError(message) from error
    candidates = [line for line in block.splitlines() if re.match(r"importer targets *:", " ".join(line.split()).casefold())]
    declarations = re.findall(r"^[ \t]*Importer targets:([^\n]*)", block, re.MULTILINE)
    module = r"`ogy(?:\.[A-Za-z_]\w*)+`"
    if len(candidates) != 1 or len(declarations) != 1 or not re.fullmatch(rf" {module}(?:, {module})*\.[ \t]*", declarations[0]):
        raise ValueError(message)
    tail = block.split("Importer targets:", 1)[1]
    if tail.strip() != declarations[0].strip():
        raise ValueError(message)
    targets = {name.strip("`") for name in declarations[0].strip().removesuffix(".").split(", ")}
    for target in sorted(targets):
        direct_target(root, target)
    return targets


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


def file_imports(root: Path, path: Path) -> set[str]:
    """The modules one Python file imports, resolved against its package: a `src/` file's package drops the `src` folder."""
    relative = path.relative_to(root)
    parts = relative.parts[1:] if relative.parts[0] == "src" else relative.parts
    return imported_names(ast.parse(path.read_text(encoding="utf-8"), filename=str(relative)), parts[:-1])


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
            names = file_imports(root, path)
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
