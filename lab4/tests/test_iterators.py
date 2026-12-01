import unittest

from lab4.graph import (AdjacentVertexIterator, ConstAdjacentVertexIterator, ConstEdgeIterator,
                        ConstVertexIterator, DirectedGraph, EdgeIterator, ForeignIteratorError,
                        GraphIteratorError, IteratorInvalidatedError, VertexIterator, VertexNotFoundError)


def sample() -> DirectedGraph:
    # a -> b, a -> c, b -> c, c -> a, c -> c (петля), d -> a ; e — изолированная
    return DirectedGraph.build("abcde", [("a", "b"), ("a", "c"), ("b", "c"), ("c", "a"), ("c", "c"),
                                         ("d", "a")])


EDGES = [("a", "b"), ("a", "c"), ("b", "c"), ("c", "a"), ("c", "c"), ("d", "a")]


class TraversalTests(unittest.TestCase):
    def test_vertices_all_modifications(self):
        g = sample()
        self.assertEqual(list(g.vertices()), list("abcde"))
        self.assertEqual(list(g.const_vertices()), list("abcde"))
        self.assertEqual(list(g.vertices_reversed()), list("edcba"))
        self.assertEqual(list(g.const_vertices_reversed()), list("edcba"))
        self.assertEqual(list(g), list("abcde"))
        self.assertEqual(list(reversed(g)), list("edcba"))

    def test_edges_all_modifications(self):
        g = sample()
        self.assertEqual(list(g.edges()), EDGES)
        self.assertEqual(list(g.const_edges()), EDGES)
        self.assertEqual(list(g.edges_reversed()), EDGES[::-1])
        self.assertEqual(list(g.const_edges_reversed()), EDGES[::-1])

    def test_edges_skip_vertices_without_out_edges(self):
        g = DirectedGraph.build("xyzw", [("y", "x"), ("w", "x")])
        self.assertEqual(list(g.const_edges()), [("y", "x"), ("w", "x")])
        self.assertEqual(list(g.const_edges_reversed()), [("w", "x"), ("y", "x")])
        self.assertEqual(list(DirectedGraph.build("ab").const_edges()), [])
        self.assertEqual(list(DirectedGraph.build("ab").const_edges_reversed()), [])

    def test_incident_edges(self):
        g = sample()
        expected_c = [("c", "a"), ("c", "c"), ("a", "c"), ("b", "c")]  # петля один раз
        self.assertEqual(list(g.incident_edges("c")), expected_c)
        self.assertEqual(list(g.const_incident_edges("c")), expected_c)
        self.assertEqual(list(g.incident_edges_reversed("c")), expected_c[::-1])
        self.assertEqual(list(g.const_incident_edges_reversed("c")), expected_c[::-1])
        self.assertEqual(list(g.const_incident_edges("d")), [("d", "a")])  # только исходящие
        self.assertEqual(list(g.const_incident_edges("b")), [("b", "c"), ("a", "b")])
        self.assertEqual(list(g.const_incident_edges("e")), [])
        self.assertEqual(list(g.const_incident_edges_reversed("e")), [])

    def test_incident_only_incoming_and_only_loop(self):
        g = DirectedGraph.build("xyz", [("y", "x"), ("z", "x"), ("z", "z")])
        self.assertEqual(list(g.const_incident_edges("x")), [("y", "x"), ("z", "x")])
        self.assertEqual(list(g.const_incident_edges_reversed("x")), [("z", "x"), ("y", "x")])
        loop = DirectedGraph.build("v", [("v", "v")])
        self.assertEqual(list(loop.const_incident_edges("v")), [("v", "v")])
        self.assertEqual(list(loop.const_incident_edges_reversed("v")), [("v", "v")])
        # входящие с петлёй в середине списка
        g2 = DirectedGraph.build("pq", [("p", "q"), ("q", "q"), ("q", "p")])
        g2.add_vertex("r")
        g2.add_edge("r", "q")
        self.assertEqual(list(g2.const_incident_edges("q")), [("q", "q"), ("q", "p"), ("p", "q"), ("r", "q")])
        self.assertEqual(list(g2.const_incident_edges_reversed("q")),
                         [("r", "q"), ("p", "q"), ("q", "p"), ("q", "q")])

    def test_adjacent_vertices(self):
        g = sample()
        self.assertEqual(list(g.adjacent_vertices("a")), ["b", "c"])
        self.assertEqual(list(g.const_adjacent_vertices("c")), ["a", "c"])
        self.assertEqual(list(g.adjacent_vertices_reversed("a")), ["c", "b"])
        self.assertEqual(list(g.const_adjacent_vertices_reversed("a")), ["c", "b"])
        self.assertEqual(list(g.const_adjacent_vertices("e")), [])

    def test_missing_vertex(self):
        g = sample()
        for factory in (g.incident_edges, g.const_incident_edges_reversed, g.adjacent_vertices,
                        g.const_adjacent_vertices_reversed):
            with self.assertRaises(VertexNotFoundError):
                factory("z")

    def test_iterator_types(self):
        g = sample()
        self.assertIsInstance(g.vertices(), VertexIterator)
        self.assertNotIsInstance(g.const_vertices(), VertexIterator)
        self.assertIsInstance(g.const_vertices(), ConstVertexIterator)
        self.assertIsInstance(g.edges(), EdgeIterator)
        self.assertIsInstance(g.incident_edges("a"), EdgeIterator)
        self.assertNotIsInstance(g.const_edges(), EdgeIterator)
        self.assertIsInstance(g.const_edges(), ConstEdgeIterator)
        self.assertIsInstance(g.adjacent_vertices("a"), AdjacentVertexIterator)
        self.assertIsInstance(g.const_adjacent_vertices("a"), ConstAdjacentVertexIterator)
        self.assertFalse(hasattr(g.const_vertices(), "remove"))
        self.assertIs(g.vertices().graph, g)

    def test_works_with_generic_algorithms(self):
        g = sample()
        self.assertEqual(sorted(g.const_vertices(), reverse=True), list("edcba"))
        self.assertEqual(sum(1 for _ in g.const_edges()), g.edge_count())
        self.assertEqual(list(filter(lambda e: e[0] == e[1], g.const_edges())), [("c", "c")])
        self.assertEqual(max(map(g.degree, g)), 5)


class BidirectionalTests(unittest.TestCase):
    def test_forward_then_backward(self):
        it = sample().const_vertices()
        self.assertFalse(it.has_previous())
        self.assertEqual([it.next(), it.next(), it.next()], ["a", "b", "c"])
        self.assertEqual(it.previous(), "c")  # как ListIterator: тот же элемент
        self.assertEqual(it.previous(), "b")
        self.assertEqual(it.next(), "b")
        self.assertIs(iter(it), it)

    def test_bounds_raise_stop_iteration(self):
        it = DirectedGraph.build([1]).const_vertices()
        with self.assertRaises(StopIteration):
            it.previous()
        self.assertEqual(next(it), 1)
        self.assertFalse(it.has_next())
        with self.assertRaises(StopIteration):
            next(it)
        self.assertEqual(it.previous(), 1)
        self.assertTrue(it.has_next())

    def test_to_end_and_to_begin(self):
        it = sample().const_edges()
        it.to_end()
        backward = []
        while it.has_previous():
            backward.append(it.previous())
        self.assertEqual(backward, EDGES[::-1])
        it.to_end()
        it.to_begin()
        self.assertEqual(list(it), EDGES)

    def test_reverse_iterator_goes_back_to_front(self):
        it = sample().const_vertices_reversed()
        self.assertEqual([it.next(), it.next()], ["e", "d"])
        self.assertEqual(it.previous(), "d")
        it.to_end()
        self.assertEqual(it.previous(), "a")

    def test_incident_bidirectional(self):
        g = sample()
        it = g.const_incident_edges("c")
        forward = list(it)
        backward = []
        while it.has_previous():
            backward.append(it.previous())
        self.assertEqual(backward, forward[::-1])

    def test_all_edges_backward_across_vertices(self):
        it = sample().const_edges()
        forward = list(it)
        backward = [it.previous() for _ in range(len(forward))]
        self.assertEqual(backward, forward[::-1])


class RemovalTests(unittest.TestCase):
    def test_remove_vertex_by_iterator(self):
        g = sample()
        it = g.vertices()
        it.next()
        it.next()  # b
        g.remove_vertex_at(it)
        self.assertEqual(list(g), list("acde"))
        self.assertFalse(g.has_edge("a", "b"))
        self.assertEqual(it.next(), "c")  # итератор остался рабочим
        self.assertEqual(it.previous(), "c")
        self.assertEqual(it.previous(), "a")

    def test_remove_all_vertices_while_iterating(self):
        g = sample()
        it = g.vertices()
        for _ in it:
            it.remove()
        self.assertTrue(g.is_empty())
        self.assertEqual(g.edge_count(), 0)

    def test_remove_after_previous(self):
        g = sample()
        it = g.vertices()
        it.to_end()
        it.previous()  # e
        it.remove()
        self.assertEqual(it.previous(), "d")
        self.assertEqual(list(g), list("abcd"))

    def test_remove_vertices_by_condition_reverse(self):
        g = sample()
        it = g.vertices_reversed()
        for value in it:
            if value in "ace":
                it.remove()
        self.assertEqual(list(g), ["b", "d"])
        self.assertEqual(g.edge_count(), 0)

    def test_remove_edge_by_iterator(self):
        g = sample()
        it = g.edges()
        removed = []
        for edge in it:
            if edge[0] == "c" or edge == ("d", "a"):
                g.remove_edge_at(it)
                removed.append(edge)
        self.assertEqual(removed, [("c", "a"), ("c", "c"), ("d", "a")])
        self.assertEqual(list(g.const_edges()), [("a", "b"), ("a", "c"), ("b", "c")])

    def test_remove_edge_by_reverse_iterator(self):
        g = sample()
        it = g.edges_reversed()
        it.next()
        it.next()  # c -> c
        it.remove()
        self.assertEqual(it.next(), ("c", "a"))
        self.assertFalse(g.has_edge("c", "c"))

    def test_remove_incident_edges(self):
        g = sample()
        it = g.incident_edges("c")
        for _ in it:
            it.remove()
        self.assertEqual(g.degree("c"), 0)
        self.assertEqual(list(g.const_edges()), [("a", "b"), ("d", "a")])

    def test_remove_incident_edges_backward(self):
        g = sample()
        it = g.incident_edges_reversed("a")
        for _ in it:
            g.remove_edge_at(it)
        self.assertEqual(g.degree("a"), 0)

    def test_remove_via_adjacent_iterator_removes_edge(self):
        g = sample()
        it = g.adjacent_vertices("a")
        self.assertEqual(it.next(), "b")
        it.remove()
        self.assertTrue(g.has_vertex("b"))
        self.assertFalse(g.has_edge("a", "b"))
        self.assertEqual(list(it), ["c"])

    def test_remove_errors(self):
        g = sample()
        it = g.vertices()
        with self.assertRaises(GraphIteratorError):
            it.remove()  # ещё ничего не вернули
        it.next()
        it.remove()
        with self.assertRaises(GraphIteratorError):
            it.remove()  # дважды подряд нельзя
        with self.assertRaises(GraphIteratorError):
            g.remove_vertex_at(g.const_vertices())  # type: ignore[arg-type]
        with self.assertRaises(GraphIteratorError):
            g.remove_edge_at(g.vertices())  # type: ignore[arg-type]
        other = sample()
        foreign = other.vertices()
        foreign.next()
        with self.assertRaises(ForeignIteratorError):
            g.remove_vertex_at(foreign)
        foreign_edges = other.edges()
        foreign_edges.next()
        with self.assertRaises(ForeignIteratorError):
            g.remove_edge_at(foreign_edges)


class InvalidationTests(unittest.TestCase):
    def test_modification_invalidates_other_iterators(self):
        g = sample()
        it = g.const_vertices()
        it.next()
        g.add_vertex("z")
        for action in (it.next, it.previous, it.has_next, it.has_previous, it.to_begin, it.to_end):
            with self.assertRaises(IteratorInvalidatedError):
                action()

    def test_removal_through_one_iterator_invalidates_another(self):
        g = sample()
        first, second = g.edges(), g.const_edges()
        first.next()
        first.remove()
        with self.assertRaises(IteratorInvalidatedError):
            second.next()
        self.assertEqual(first.next(), ("a", "c"))

    def test_clear_and_assign_invalidate(self):
        g = sample()
        it = g.const_edges()
        g.clear()
        with self.assertRaises(IteratorInvalidatedError):
            list(it)
        it = g.const_vertices()
        g.assign_from(sample())
        with self.assertRaises(IteratorInvalidatedError):
            it.next()

    def test_iterating_without_changes_is_fine(self):
        g = sample()
        it = g.const_vertices()
        g.has_vertex("a")
        g.degree("a")
        str(g)
        self.assertEqual(list(it), list("abcde"))


if __name__ == "__main__":
    unittest.main()
