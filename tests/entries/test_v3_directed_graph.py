"""Small-graph oracles for reachability, cycles and grounded derivation (ogy-lhq1)."""

from itertools import pairwise, permutations, product

import pytest

from ogy.entries.directed_graph import cyclic_components, derived_closure, path_witnesses, reachable, strongly_connected_components


@pytest.mark.parametrize("size", range(5))
def test_every_small_directed_graph_matches_independent_oracle(size):
    """Given every graph up to four nodes, paths and cycles match transitive closure."""
    nodes = [str(index) for index in range(size)]
    pairs = list(product(nodes, repeat=2))
    for mask in range(1 << len(pairs)):
        edges = {node: set() for node in nodes}
        for bit, (left, right) in enumerate(pairs):
            if mask & (1 << bit):
                edges[left].add(right)
        closure = {(left, right) for left in nodes for right in edges[left]}
        for middle in nodes:
            closure |= {(left, right) for left in nodes for right in nodes if (left, middle) in closure and (middle, right) in closure}
        expected_components = {
            frozenset(other for other in nodes if other == node or ((node, other) in closure and (other, node) in closure))
            for node in nodes
        }
        assert strongly_connected_components(edges) == expected_components
        assert cyclic_components(edges) == {group for group in expected_components if any((node, node) in closure for node in group)}
        for root in nodes:
            expected = {root} | {right for left, right in closure if left == root}
            assert reachable({root}, edges) == expected
            paths = path_witnesses({root}, edges)
            assert set(paths) == expected
            for target, path in paths.items():
                assert path[0] == root and path[-1] == target
                assert len(path) == len(set(path))
                assert all(right in edges[left] for left, right in pairwise(path))


def test_paths_include_roots_and_target_only_nodes_with_explicit_tie_order():
    edges = {"root": {"entry", "entry#part"}, "entry": {"leaf"}, "entry#part": {"leaf"}}
    assert reachable({"absent"}, edges) == {"absent"}
    assert path_witnesses({"root"}, edges)["leaf"] == ("root", "entry", "leaf")
    assert path_witnesses({"root"}, edges, key=lambda node: ("#" not in node, node))["leaf"] == ("root", "entry#part", "leaf")
    assert strongly_connected_components({"a": {"b"}, "self": {"self"}}) == {frozenset({"a"}), frozenset({"b"}), frozenset({"self"})}
    assert cyclic_components({"a": {"b"}, "self": {"self"}}) == {frozenset({"self"})}


def test_deep_graph_does_not_depend_on_python_recursion_limit():
    edges = {str(index): {str(index + 1)} for index in range(1500)}
    assert len(reachable({"0"}, edges)) == 1501
    assert len(strongly_connected_components(edges)) == 1501
    edges["1500"] = {"0"}
    assert cyclic_components(edges) == {frozenset(str(index) for index in range(1501))}


def test_all_inputs_derivation_is_order_independent_and_needs_grounding():
    requirements = {"a": {"b"}, "b": {"a"}, "c": {"a", "outside"}, "self": {"self"}, "empty": set()}
    for order in permutations(requirements):
        edges = {node: requirements[node] for node in order}
        assert derived_closure(set(), edges) == set()
        assert derived_closure({"outside"}, edges) == {"outside"}
        assert derived_closure({"a"}, edges) == {"a", "b"}
        assert derived_closure({"outside", "a"}, edges) == {"outside", "a", "b", "c"}
