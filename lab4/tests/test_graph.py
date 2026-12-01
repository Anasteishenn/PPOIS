import copy
import unittest

from lab4.graph import (DirectedGraph, EdgeAlreadyExistsError, EdgeNotFoundError, GraphError,
                        VertexAlreadyExistsError, VertexNotFoundError)


def sample() -> DirectedGraph:
    # a -> b, a -> c, b -> c, c -> a, c -> c (петля), d -> a
    return DirectedGraph.build("abcd", [("a", "b"), ("a", "c"), ("b", "c"), ("c", "a"), ("c", "c"),
                                        ("d", "a")])


class ConstructionTests(unittest.TestCase):
    def test_default_constructor_is_empty(self):
        g = DirectedGraph()
        self.assertTrue(g.is_empty())
        self.assertTrue(g.empty())
        self.assertEqual((len(g), g.vertex_count(), g.edge_count()), (0, 0, 0))
        self.assertFalse(g)
        self.assertEqual(str(g), "DirectedGraph(V=[], E=[])")
        self.assertEqual(g.to_adjacency_string(), "(пустой граф)")

    def test_build_adds_missing_vertices(self):
        g = DirectedGraph.build([1], [(1, 2), (3, 1)])
        self.assertEqual(list(g), [1, 2, 3])
        self.assertEqual(g.edge_count(), 2)

    def test_copy_constructor_is_deep(self):
        g = DirectedGraph.build([[1], [2]], [([1], [2])])
        c = DirectedGraph(g)
        self.assertEqual(c, g)
        self.assertIsNot(list(c)[0], list(g)[0])  # значения тоже скопированы
        c.add_vertex([3])
        self.assertFalse(g.has_vertex([3]))
        self.assertEqual(g.copy(), g)
        self.assertEqual(copy.copy(g), g)
        self.assertEqual(copy.deepcopy(g), g)

    def test_copy_constructor_type_check(self):
        with self.assertRaises(TypeError):
            DirectedGraph([1, 2])  # type: ignore[arg-type]

    def test_assign_from(self):
        g, other = sample(), DirectedGraph.build([1, 2], [(1, 2)])
        self.assertIs(other.assign_from(g), other)
        self.assertEqual(other, g)
        other.remove_vertex("a")
        self.assertTrue(g.has_vertex("a"))
        self.assertIs(g.assign_from(g), g)  # самоприсваивание
        self.assertEqual(g, sample())
        with self.assertRaises(TypeError):
            g.assign_from("abc")  # type: ignore[arg-type]

    def test_clear_and_context_manager(self):
        g = sample()
        g.clear()
        self.assertTrue(g.is_empty())
        self.assertEqual(g.edge_count(), 0)
        g.add_vertex("x")  # после очистки граф снова пригоден
        self.assertEqual(list(g), ["x"])
        with sample() as h:
            self.assertEqual(len(h), 4)
        self.assertTrue(h.is_empty())


class QueryTests(unittest.TestCase):
    def test_presence(self):
        g = sample()
        self.assertTrue(g.has_vertex("a"))
        self.assertIn("d", g)
        self.assertNotIn("z", g)
        self.assertTrue(g.has_edge("a", "b"))
        self.assertFalse(g.has_edge("b", "a"))  # граф ориентированный
        self.assertTrue(g.has_edge("c", "c"))
        self.assertFalse(g.has_edge("a", "z"))
        self.assertFalse(g.has_edge("z", "a"))

    def test_counts(self):
        g = sample()
        self.assertEqual(g.vertex_count(), 4)
        self.assertEqual(len(g), 4)
        self.assertEqual(g.edge_count(), 6)

    def test_degrees(self):
        g = sample()
        self.assertEqual((g.out_degree("a"), g.in_degree("a"), g.degree("a")), (2, 2, 4))
        self.assertEqual((g.out_degree("c"), g.in_degree("c"), g.degree("c")), (2, 3, 5))
        self.assertEqual(g.degree("d"), 1)
        with self.assertRaises(VertexNotFoundError):
            g.degree("z")
        with self.assertRaises(VertexNotFoundError):
            g.out_degree("z")
        with self.assertRaises(VertexNotFoundError):
            g.in_degree("z")

    def test_edge_degree(self):
        g = sample()
        self.assertEqual(g.edge_degree("a", "b"), 4)  # a->c, c->a, d->a, b->c
        self.assertEqual(g.edge_degree("c", "c"), 3)  # a->c, b->c, c->a
        self.assertEqual(g.edge_degree("d", "a"), 3)
        with self.assertRaises(EdgeNotFoundError):
            g.edge_degree("b", "a")

    def test_find_edge_uses_both_lists(self):
        g = DirectedGraph.build("xyz", [("x", "y"), ("x", "z"), ("y", "z")])
        # у x два исходящих, у z два входящих: оба пути поиска
        self.assertTrue(g.has_edge("x", "z"))
        g.add_edge("z", "y")
        self.assertTrue(g.has_edge("x", "y"))
        self.assertFalse(g.has_edge("z", "x"))
        self.assertFalse(g.has_edge("y", "x"))


class ModificationTests(unittest.TestCase):
    def test_add_errors(self):
        g = sample()
        with self.assertRaises(VertexAlreadyExistsError):
            g.add_vertex("a")
        with self.assertRaises(EdgeAlreadyExistsError):
            g.add_edge("a", "b")
        with self.assertRaises(VertexNotFoundError):
            g.add_edge("a", "z")
        try:
            g.add_vertex("a")
        except GraphError as error:  # все ошибки — наследники GraphError
            self.assertIn("a", str(error))

    def test_remove_edge(self):
        g = sample()
        g.remove_edge("a", "c")
        self.assertFalse(g.has_edge("a", "c"))
        self.assertEqual(g.edge_count(), 5)
        self.assertEqual(g.in_degree("c"), 2)
        with self.assertRaises(EdgeNotFoundError) as ctx:
            g.remove_edge("a", "c")
        self.assertEqual((ctx.exception.source, ctx.exception.target), ("a", "c"))
        with self.assertRaises(VertexNotFoundError):
            g.remove_edge("z", "a")

    def test_remove_edges_in_any_position(self):
        g = DirectedGraph.build("abc", [("a", "b"), ("a", "c"), ("b", "c"), ("c", "c")])
        g.remove_edge("a", "b")  # первое в строке
        g.remove_edge("c", "c")  # последнее в столбце c
        g.add_edge("a", "b")
        self.assertEqual(list(g.const_edges()), [("a", "c"), ("a", "b"), ("b", "c")])
        g.remove_edge("a", "c")
        self.assertEqual(list(g.const_incident_edges("c")), [("b", "c")])

    def test_remove_vertex(self):
        g = sample()
        g.remove_vertex("c")
        self.assertEqual(list(g), ["a", "b", "d"])
        self.assertEqual(list(g.const_edges()), [("a", "b"), ("d", "a")])
        g.remove_vertex("a")
        g.remove_vertex("d")
        g.remove_vertex("b")
        self.assertTrue(g.is_empty())
        with self.assertRaises(VertexNotFoundError) as ctx:
            g.remove_vertex("b")
        self.assertEqual(ctx.exception.value, "b")

    def test_generic_with_custom_type(self):
        class Point:
            def __init__(self, x, y):
                self.x, self.y = x, y

            def __eq__(self, other):
                return isinstance(other, Point) and (self.x, self.y) == (other.x, other.y)

            def __str__(self):
                return f"({self.x};{self.y})"

        g: DirectedGraph[Point] = DirectedGraph()
        g.add_vertex(Point(0, 0))
        g.add_vertex(Point(1, 1))
        g.add_edge(Point(0, 0), Point(1, 1))
        self.assertTrue(g.has_edge(Point(0, 0), Point(1, 1)))
        self.assertEqual(str(g), "DirectedGraph(V=[(0;0), (1;1)], E=[(0;0) -> (1;1)])")


class ComparisonTests(unittest.TestCase):
    def test_equality_ignores_insertion_order(self):
        a = DirectedGraph.build([1, 2, 3], [(1, 2), (2, 3)])
        b = DirectedGraph.build([3, 2, 1], [(2, 3), (1, 2)])
        self.assertTrue(a == b)
        self.assertFalse(a != b)
        self.assertTrue(a <= b and a >= b)
        self.assertFalse(a < b or a > b)

    def test_subgraph_order(self):
        big = sample()
        small = sample()
        small.remove_edge("a", "b")
        self.assertTrue(small < big)
        self.assertTrue(small <= big)
        self.assertTrue(big > small)
        self.assertTrue(big >= small)
        self.assertTrue(small != big)
        self.assertFalse(big < small)
        fewer_vertices = DirectedGraph.build("ab", [("a", "b")])
        self.assertTrue(fewer_vertices < big)

    def test_incomparable_graphs(self):
        a = DirectedGraph.build([1, 2], [(1, 2)])
        b = DirectedGraph.build([1, 2], [(2, 1)])
        self.assertFalse(a < b or a > b or a <= b or a >= b or a == b)
        self.assertTrue(a != b)

    def test_compare_with_other_types(self):
        g = sample()
        self.assertFalse(g == 5)
        self.assertTrue(g != "graph")
        for op in (lambda: g < 1, lambda: g <= 1, lambda: g > 1, lambda: g >= 1):
            with self.assertRaises(TypeError):
                op()
        with self.assertRaises(TypeError):
            g.is_subgraph_of([])  # type: ignore[arg-type]

    def test_unhashable(self):
        with self.assertRaises(TypeError):
            hash(DirectedGraph())


class TextTests(unittest.TestCase):
    def test_str_repr_adjacency(self):
        g = DirectedGraph.build([1, 2], [(1, 2), (2, 2)])
        self.assertEqual(str(g), "DirectedGraph(V=[1, 2], E=[1 -> 2, 2 -> 2])")
        self.assertEqual(repr(g), "DirectedGraph.build([1, 2], [(1, 2), (2, 2)])")
        self.assertEqual(eval(repr(g), {"DirectedGraph": DirectedGraph}), g)
        self.assertEqual(g.to_adjacency_string(), "1 -> [2]\n2 -> [2]")


if __name__ == "__main__":
    unittest.main()
