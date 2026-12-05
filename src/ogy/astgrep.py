"""Code places by ast-grep, in every language it reads: what a `code:<path>#<fragment>` citation names.

A fragment is a symbol (`name`, or `Class.member` through any depth of classes: a module-level definition, assignment or type
alias) or an ast-grep pattern (`_verb($C, "work", $$$)`). A dotted run of identifiers is a symbol, anything else a pattern. Both are
looked up here and nowhere else, so another reader (a Rust crate in a rewrite) replaces this one module: the suffix table, the
per-language definition table and the three functions `find`, `definitions` and `context`.

A place is the text of one node, hashed by the caller. The text of a decorated Python definition is whole lines from its first
decorator, dedented: the span the earlier reader (`py_symbols`) hashed, so no stored hash moved when the reader changed.

Built here: decision software/ontology/decision/code-citation-pattern, answered ast-grep-pattern.
"""

import re
import textwrap
from dataclasses import dataclass
from typing import TYPE_CHECKING
lazy from collections.abc import Callable

from ast_grep_py import SgNode, SgRoot

if TYPE_CHECKING:
    from collections.abc import Iterator

LANGUAGES = {
    ".py": "python",
    ".pyi": "python",
    ".ts": "typescript",
    ".mts": "typescript",
    ".tsx": "tsx",
    ".js": "javascript",
    ".mjs": "javascript",
    ".jsx": "javascript",
    ".rs": "rust",
    ".go": "go",
    ".java": "java",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cs": "csharp",
    ".rb": "ruby",
    ".kt": "kotlin",
    ".swift": "swift",
}
_SYMBOL = re.compile(r"[^\W\d]\w*(\.[^\W\d]\w*)*")
_LINES = re.compile(r"\r\n|\r|\n")
NEAR = 2  # lines kept before and after a place for its context


class PatternError(ValueError):
    """A fragment that is no ast-grep pattern for the language."""


@dataclass(frozen=True)
class Place:
    """One place: its qualified name (a symbol; empty for a pattern match), 0-based inclusive lines, text and what encloses it."""

    name: str
    start: int
    end: int
    text: str
    enclosing: str


@dataclass(frozen=True)
class Tongue:
    """How a language names its definitions: the nodes whose children are definitions (`bodies`), the nodes that wrap a definition
    (`wrappers`: kind -> field), the nodes that hold members (`holders`: kind -> body field) and `names` of one definition."""

    bodies: frozenset[str]
    wrappers: dict[str, str]
    holders: dict[str, str]
    names: Callable[[SgNode], list[str]]
    functions: frozenset[str]


def is_symbol(fragment: str) -> bool:
    return _SYMBOL.fullmatch(fragment) is not None


def language_of(path: str) -> str | None:
    """The ast-grep language of a file by its suffix, None when ogy has none for it."""
    return next((name for suffix, name in LANGUAGES.items() if path.endswith(suffix)), None)


def _idents(node: SgNode | None) -> list[str]:
    return [] if node is None else [item.text() for item in node.find_all(kind="identifier")]


_PY_TARGETS = frozenset({"pattern_list", "tuple_pattern", "list_pattern", "list_splat_pattern", "parenthesized_expression"})


def _targets(node: SgNode | None) -> list[str]:
    """The names an assignment target binds: a name, or the names in a tuple or list of targets (`a, (b, *c) = ...`). An attribute or
    a subscript (`logger.propagate = False`, `TABLE["a"] = 1`) binds no name."""
    if node is None:
        return []
    if node.kind() == "identifier":
        return [node.text()]
    return [name for child in node.children() for name in _targets(child)] if node.kind() in _PY_TARGETS else []


def _py_names(node: SgNode) -> list[str]:
    kind = node.kind()
    if kind in {"function_definition", "class_definition"}:
        return [name.text()] if (name := node.field("name")) else []
    if kind == "type_alias_statement":
        return _idents(node.children()[1]) if len(node.children()) > 1 else []
    inner = node.children()[0] if kind == "expression_statement" and node.children() else None
    names: list[str] = []
    while inner is not None and inner.kind() == "assignment":
        names += _targets(inner.field("left"))
        inner = inner.field("right")
    return names


def _named(node: SgNode) -> list[str]:
    name = node.field("name")
    return [name.text()] if name else []


def _declared(node: SgNode) -> list[str]:
    """A TypeScript or JavaScript `const a = ...` declares each declarator's name."""
    if node.kind() in {"lexical_declaration", "variable_declaration"}:
        return [name.text() for item in node.children() if item.kind() == "variable_declarator" and (name := item.field("name"))]
    return _named(node)


def _rust_names(node: SgNode) -> list[str]:
    if node.kind() == "impl_item":
        return [name.text()] if (name := node.field("type")) else []
    return _named(node)


_PY = Tongue(
    frozenset({"module", "block"}),
    {"decorated_definition": "definition"},
    {"class_definition": "body"},
    _py_names,
    frozenset({"function_definition"}),
)
_TS = Tongue(
    frozenset({"program", "class_body"}),
    {"export_statement": "declaration"},
    {"class_declaration": "body", "abstract_class_declaration": "body"},
    _declared,
    frozenset({"function_declaration", "method_definition", "generator_function_declaration"}),
)
_RUST = Tongue(
    frozenset({"source_file", "declaration_list"}),
    {},
    {"impl_item": "body", "trait_item": "body", "mod_item": "body"},
    _rust_names,
    frozenset({"function_item"}),
)
TONGUES = {"python": _PY, "typescript": _TS, "tsx": _TS, "javascript": _TS, "rust": _RUST}


def _root(source: str, language: str) -> SgNode:
    return SgRoot(source, language).root()


def _last(node: SgNode) -> tuple[int, int]:
    """Where a node's last token ends, (line, column): a comment closing its body is part of the tree-sitter node and no token of it."""
    kids = node.children()
    while kids and kids[-1].kind() == "comment":
        kids = kids[:-1]
    if not kids:
        where = node.range().end
        return where.line, where.column
    return _last(kids[-1])


def _text(node: SgNode, source_lines: list[str], tongue: Tongue) -> str:
    """The text of a place, up to its last token. A decorated Python definition is whole lines from its first decorator to its last
    token's line, dedented: what the earlier reader (`py_symbols`) hashed."""
    first, (line, column) = node.range().start, _last(node)
    if node.kind() == "decorated_definition" and tongue is _PY:
        return textwrap.dedent("\n".join(source_lines[first.line : line + 1]))
    if (line, column) == (node.range().end.line, node.range().end.column):
        return node.text()
    body = [*source_lines[first.line : line], source_lines[line][:column]]
    body[0] = body[0][first.column :] if line > first.line else body[0][first.column : column]
    return "\n".join(body)


def _enclosing(node: SgNode, tongue: Tongue) -> str:
    """The name of the nearest function or class around a node."""
    for parent in node.ancestors():
        holder = parent.kind() in tongue.functions or parent.kind() in tongue.holders
        if holder and (names := tongue.names(parent)):
            return names[0]
    return ""


def _place(node: SgNode, name: str, lines: list[str], tongue: Tongue | None) -> Place:
    where = node.range()
    return Place(
        name,
        where.start.line,
        where.end.line,
        _text(node, lines, tongue) if tongue else node.text(),
        _enclosing(node, tongue) if tongue else "",
    )


def _members(body: SgNode, tongue: Tongue, prefix: str) -> Iterator[tuple[str, SgNode]]:
    """Each definition directly in a body (a module or class body), qualified by `prefix`, with its holder's own members after it."""
    for child in body.children():
        node = child
        while node.kind() in tongue.wrappers and (inner := node.field(tongue.wrappers[node.kind()])):
            node = inner
        for name in tongue.names(node):
            yield f"{prefix}{name}", child
            inside = node.field(tongue.holders[node.kind()]) if node.kind() in tongue.holders else None
            if inside is not None:
                yield from _members(inside, tongue, f"{prefix}{name}.")


def definitions(source: str, language: str) -> list[Place]:
    """Every place a symbol can name in a source: module-level definitions and members through any depth of classes. [] for a
    language ogy has no definition table for."""
    tongue = TONGUES.get(language)
    if tongue is None:
        return []
    lines = _LINES.split(source)
    return [_place(node, name, lines, tongue) for name, node in _members(_root(source, language), tongue, "")]


def find(source: str, language: str, fragment: str) -> list[Place]:
    """The places a fragment names in a source: none, one, or several (an error to the caller). A symbol is looked up by its
    definition (the first of a repeated name, as before), any other fragment is an ast-grep pattern. Raises PatternError."""
    if is_symbol(fragment):
        if language not in TONGUES:
            msg = f"no symbols are read in {language}: name the place with an ast-grep pattern"
            raise PatternError(msg)
        first = next((place for place in definitions(source, language) if place.name == fragment), None)
        return [] if first is None else [first]  # a name defined twice (`x: int` then `x = 3`, a property and its setter) is one symbol
    tongue, lines = TONGUES.get(language), _LINES.split(source)
    try:
        return [_place(node, "", lines, tongue) for node in _root(source, language).find_all(pattern=fragment)]
    except (ValueError, TypeError) as error:
        raise PatternError(str(error)) from error


def near(source: str, place: Place) -> tuple[str, str]:
    """The `NEAR` non-blank lines before and after a place, trimmed: the prefix and the suffix of its quote."""
    lines = [line.strip() for line in _LINES.split(source)]
    before = [line for line in lines[: place.start] if line][-NEAR:]
    after = [line for line in lines[place.end + 1 :] if line][:NEAR]
    return "\n".join(before), "\n".join(after)
