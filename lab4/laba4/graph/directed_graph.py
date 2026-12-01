"""Задание 2. Вариант 2.1.10: ориентированный граф на ортогональном списке смежности."""

from __future__ import annotations

import copy as _copy
from typing import Any, Dict, Generic, Iterable, Optional, Tuple, TypeVar

from ._nodes import _EdgeNode, _VertexNode
from .exceptions import (EdgeAlreadyExistsError, EdgeNotFoundError, ForeignIteratorError,
                         GraphIteratorError, VertexAlreadyExistsError, VertexNotFoundError)
from .iterators import (AdjacentVertexIterator, ConstAdjacentVertexIterator, ConstEdgeIterator,
                        ConstVertexIterator, EdgeIterator, VertexIterator, _AdjacentVerticesNavigator,
                        _AllEdgesNavigator, _IncidentEdgesNavigator, _Navigator, _ReversedNavigator,
                        _VertexNavigator)

T = TypeVar("T")

# --- Публичные псевдонимы типов (аналог typedef / using в C++) ---------------
#: Тип значения, хранимого в вершине (value_type).
ValueType = T
#: Ребро — пара значений (начало, конец), аналог std::pair<T, T>.
Edge = Tuple[T, T]
#: Тип для размеров и счётчиков (size_type).
SizeType = int


class DirectedGraph(Generic[T]):
    """Ориентированный граф. Параметр типа ``T`` — тип значения в вершине.

    * Вершина однозначно задаётся своим значением (значения уникальны, сравниваются через ``==``).
    * Ребро — упорядоченная пара (source, target); кратные рёбра запрещены, петли разрешены.
    * Внутреннее представление (ортогональный список) наружу не раскрывается:
      пользователь работает только с методами и итераторами.

    Сравнение графов — по отношению «подграф»:
    ``a <= b`` — каждая вершина и каждое ребро ``a`` есть в ``b``;
    ``a < b`` — ``a`` собственный подграф ``b``; ``==`` — одинаковые множества вершин и рёбер.
    Это ЧАСТИЧНЫЙ порядок: два разных графа могут быть несравнимы (все операторы дадут False,
    кроме ``!=``).
    """

    __hash__ = None  # type: ignore[assignment]  # изменяемый контейнер нельзя хешировать

    # ------------------------------------------------------------------
    # Создание, копирование, присваивание, очистка
    # ------------------------------------------------------------------
    def __init__(self, source: Optional[DirectedGraph[T]] = None) -> None:
        """``DirectedGraph()`` — пустой граф (конструктор по умолчанию);
        ``DirectedGraph(other)`` — глубокая копия ``other`` (конструктор копирования)."""
        self._head: Optional[_VertexNode[T]] = None
        self._tail: Optional[_VertexNode[T]] = None
        self._vertex_count: SizeType = 0
        self._edge_count: SizeType = 0
        self._version = 0  # растёт при каждом изменении — для инвалидации итераторов
        if source is not None:
            self._check_graph(source)
            self._copy_structure_from(source)

    @classmethod
    def build(cls, vertices: Iterable[T] = (), edges: Iterable[Edge[T]] = ()) -> DirectedGraph[T]:
        """Удобная фабрика: граф из списка вершин и списка рёбер.
        Вершины, встречающиеся только в рёбрах, добавляются автоматически."""
        graph: DirectedGraph[T] = cls()
        for value in vertices:
            graph.add_vertex(value)
        for source, target in edges:
            for value in (source, target):
                if not graph.has_vertex(value):
                    graph.add_vertex(value)
            graph.add_edge(source, target)
        return graph

    def copy(self) -> DirectedGraph[T]:
        """Глубокая копия графа (структура и значения вершин копируются)."""
        return DirectedGraph(self)

    def __copy__(self) -> DirectedGraph[T]:
        return self.copy()

    def __deepcopy__(self, memo: Dict[int, Any]) -> DirectedGraph[T]:
        return self.copy()

    def assign_from(self, other: DirectedGraph[T]) -> DirectedGraph[T]:
        """Присваивание копированием (аналог operator= в C++). Возвращает self."""
        self._check_graph(other)
        if other is self:  # самоприсваивание — ничего не делаем
            return self
        self.clear()
        self._copy_structure_from(other)
        return self

    def clear(self) -> None:
        """Удалить все вершины и рёбра. Ссылки между узлами разрываются явно,
        чтобы сборщику мусора не пришлось искать циклы."""
        vertex = self._head
        while vertex is not None:
            edge = vertex.first_out
            while edge is not None:
                nxt = edge.next_out
                edge.tail = edge.head = None  # type: ignore[assignment]
                edge.prev_out = edge.next_out = edge.prev_in = edge.next_in = None
                edge = nxt
            nxt_vertex = vertex.next
            vertex.prev = vertex.next = None
            vertex.first_out = vertex.last_out = vertex.first_in = vertex.last_in = None
            vertex = nxt_vertex
        self._head = self._tail = None
        self._vertex_count = self._edge_count = 0
        self._touch()

    # «Деструктор»: в Python память освобождает сборщик мусора, явный деструктор не нужен.
    # Для детерминированного освобождения поддержан протокол менеджера контекста:
    #     with DirectedGraph() as g: ...   -> при выходе вызывается clear()
    def __enter__(self) -> DirectedGraph[T]:
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.clear()

    # ------------------------------------------------------------------
    # Размеры и проверки
    # ------------------------------------------------------------------
    def is_empty(self) -> bool:
        """True, если в графе нет ни одной вершины."""
        return self._vertex_count == 0

    empty = is_empty  # синоним в стиле STL

    def vertex_count(self) -> SizeType:
        return self._vertex_count

    def edge_count(self) -> SizeType:
        return self._edge_count

    def __len__(self) -> SizeType:
        """len(graph) — количество вершин."""
        return self._vertex_count

    def has_vertex(self, value: T) -> bool:
        return self._find_vertex(value) is not None

    def __contains__(self, value: object) -> bool:
        """``value in graph`` — проверка наличия вершины."""
        return self._find_vertex(value) is not None  # type: ignore[arg-type]

    def has_edge(self, source: T, target: T) -> bool:
        """Есть ли ребро source -> target (если вершин нет — просто False)."""
        tail = self._find_vertex(source)
        head = self._find_vertex(target)
        return tail is not None and head is not None and self._find_edge(tail, head) is not None

    # ------------------------------------------------------------------
    # Степени
    # ------------------------------------------------------------------
    def out_degree(self, value: T) -> SizeType:
        """Полустепень исхода — число рёбер, выходящих из вершины."""
        return self._require_vertex(value).out_degree

    def in_degree(self, value: T) -> SizeType:
        """Полустепень захода — число рёбер, входящих в вершину."""
        return self._require_vertex(value).in_degree

    def degree(self, value: T) -> SizeType:
        """Степень вершины = исход + заход (петля считается дважды)."""
        node = self._require_vertex(value)
        return node.out_degree + node.in_degree

    def edge_degree(self, source: T, target: T) -> SizeType:
        """Степень ребра — число ДРУГИХ рёбер, имеющих с ним общую вершину."""
        edge = self._require_edge(source, target)
        neighbours = set()
        for vertex in (edge.tail, edge.head):
            item = vertex.first_out
            while item is not None:
                neighbours.add(id(item))
                item = item.next_out
            item = vertex.first_in
            while item is not None:
                neighbours.add(id(item))
                item = item.next_in
        neighbours.discard(id(edge))
        return len(neighbours)

    # ------------------------------------------------------------------
    # Добавление
    # ------------------------------------------------------------------
    def add_vertex(self, value: T) -> None:
        """Добавить вершину в конец списка вершин.
        :raises VertexAlreadyExistsError: если такая вершина уже есть."""
        if self._find_vertex(value) is not None:
            raise VertexAlreadyExistsError(value)
        self._append_vertex(value)
        self._touch()

    def add_edge(self, source: T, target: T) -> None:
        """Добавить ребро source -> target.
        :raises VertexNotFoundError: если нет какой-либо из вершин;
        :raises EdgeAlreadyExistsError: если ребро уже есть."""
        tail = self._require_vertex(source)
        head = self._require_vertex(target)
        if self._find_edge(tail, head) is not None:
            raise EdgeAlreadyExistsError(source, target)
        self._link_edge(tail, head)
        self._touch()

    # ------------------------------------------------------------------
    # Удаление
    # ------------------------------------------------------------------
    def remove_vertex(self, value: T) -> None:
        """Удалить вершину и все инцидентные ей рёбра."""
        self._remove_vertex_node(self._require_vertex(value))

    def remove_edge(self, source: T, target: T) -> None:
        """Удалить ребро source -> target."""
        self._remove_edge_node(self._require_edge(source, target))

    def remove_vertex_at(self, iterator: VertexIterator[T]) -> None:
        """Удалить вершину, на которую указывает итератор (последний возвращённый элемент)."""
        self._check_iterator(iterator, VertexIterator)
        iterator.remove()

    def remove_edge_at(self, iterator: EdgeIterator[T]) -> None:
        """Удалить ребро, на которое указывает итератор (работает и для инцидентных рёбер)."""
        self._check_iterator(iterator, EdgeIterator)
        iterator.remove()

    # ------------------------------------------------------------------
    # Итераторы: обычные / reverse / const / const reverse
    # ------------------------------------------------------------------
    # вершины
    def vertices(self) -> VertexIterator[T]:
        return VertexIterator(self, _VertexNavigator(self))

    def vertices_reversed(self) -> VertexIterator[T]:
        return VertexIterator(self, _ReversedNavigator(_VertexNavigator(self)))

    def const_vertices(self) -> ConstVertexIterator[T]:
        return ConstVertexIterator(self, _VertexNavigator(self))

    def const_vertices_reversed(self) -> ConstVertexIterator[T]:
        return ConstVertexIterator(self, _ReversedNavigator(_VertexNavigator(self)))

    # все рёбра
    def edges(self) -> EdgeIterator[T]:
        return EdgeIterator(self, _AllEdgesNavigator(self))

    def edges_reversed(self) -> EdgeIterator[T]:
        return EdgeIterator(self, _ReversedNavigator(_AllEdgesNavigator(self)))

    def const_edges(self) -> ConstEdgeIterator[T]:
        return ConstEdgeIterator(self, _AllEdgesNavigator(self))

    def const_edges_reversed(self) -> ConstEdgeIterator[T]:
        return ConstEdgeIterator(self, _ReversedNavigator(_AllEdgesNavigator(self)))

    # рёбра, инцидентные вершине (сначала исходящие, потом входящие)
    def incident_edges(self, value: T) -> EdgeIterator[T]:
        return EdgeIterator(self, self._incident_nav(value, False))

    def incident_edges_reversed(self, value: T) -> EdgeIterator[T]:
        return EdgeIterator(self, self._incident_nav(value, True))

    def const_incident_edges(self, value: T) -> ConstEdgeIterator[T]:
        return ConstEdgeIterator(self, self._incident_nav(value, False))

    def const_incident_edges_reversed(self, value: T) -> ConstEdgeIterator[T]:
        return ConstEdgeIterator(self, self._incident_nav(value, True))

    # вершины, смежные вершине (куда ведут исходящие рёбра)
    def adjacent_vertices(self, value: T) -> AdjacentVertexIterator[T]:
        return AdjacentVertexIterator(self, self._adjacent_nav(value, False))

    def adjacent_vertices_reversed(self, value: T) -> AdjacentVertexIterator[T]:
        return AdjacentVertexIterator(self, self._adjacent_nav(value, True))

    def const_adjacent_vertices(self, value: T) -> ConstAdjacentVertexIterator[T]:
        return ConstAdjacentVertexIterator(self, self._adjacent_nav(value, False))

    def const_adjacent_vertices_reversed(self, value: T) -> ConstAdjacentVertexIterator[T]:
        return ConstAdjacentVertexIterator(self, self._adjacent_nav(value, True))

    def __iter__(self) -> ConstVertexIterator[T]:
        """``for v in graph`` — обход вершин (только чтение)."""
        return self.const_vertices()

    def __reversed__(self) -> ConstVertexIterator[T]:
        """``reversed(graph)`` — обход вершин в обратном порядке."""
        return self.const_vertices_reversed()

    # ------------------------------------------------------------------
    # Сравнение
    # ------------------------------------------------------------------
    def is_subgraph_of(self, other: DirectedGraph[T]) -> bool:
        """Каждая вершина и каждое ребро self присутствуют в other."""
        self._check_graph(other)
        return (all(other.has_vertex(v) for v in self.const_vertices())
                and all(other.has_edge(s, t) for s, t in self.const_edges()))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, DirectedGraph):
            return NotImplemented
        return (self._vertex_count == other._vertex_count
                and self._edge_count == other._edge_count
                and self.is_subgraph_of(other))

    def __ne__(self, other: object) -> bool:
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    def __le__(self, other: object) -> bool:
        if not isinstance(other, DirectedGraph):
            return NotImplemented
        return self.is_subgraph_of(other)

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, DirectedGraph):
            return NotImplemented
        return self.is_subgraph_of(other) and (
            self._vertex_count < other._vertex_count or self._edge_count < other._edge_count)

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, DirectedGraph):
            return NotImplemented
        return other.is_subgraph_of(self)

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, DirectedGraph):
            return NotImplemented
        return other.__lt__(self)

    # ------------------------------------------------------------------
    # Текстовое представление (через итераторы + обобщённые алгоритмы map/join)
    # ------------------------------------------------------------------
    def __str__(self) -> str:
        vertices = ", ".join(map(str, self.const_vertices()))
        edges = ", ".join(map(lambda e: f"{e[0]} -> {e[1]}", self.const_edges()))
        return f"DirectedGraph(V=[{vertices}], E=[{edges}])"

    def __repr__(self) -> str:
        return f"DirectedGraph.build({list(self.const_vertices())!r}, {list(self.const_edges())!r})"

    def to_adjacency_string(self) -> str:
        """Многострочный вид «вершина -> [смежные]», тоже построенный итераторами."""
        if self.is_empty():
            return "(пустой граф)"
        return "\n".join(
            f"{v} -> [{', '.join(map(str, self.const_adjacent_vertices(v)))}]"
            for v in self.const_vertices())

    # ------------------------------------------------------------------
    # Внутренняя кухня ортогонального списка
    # ------------------------------------------------------------------
    def _touch(self) -> None:
        self._version += 1

    @staticmethod
    def _check_graph(other: Any) -> None:
        if not isinstance(other, DirectedGraph):
            raise TypeError(f"Ожидался DirectedGraph, получено {type(other).__name__}")

    def _check_iterator(self, iterator: Any, expected: type) -> None:
        if not isinstance(iterator, expected):
            raise GraphIteratorError(
                f"Нужен итератор типа {expected.__name__} (константный итератор не может удалять)")
        if iterator.graph is not self:
            raise ForeignIteratorError()

    def _find_vertex(self, value: T) -> Optional[_VertexNode[T]]:
        node = self._head
        while node is not None:
            if node.value == value:
                return node
            node = node.next
        return None

    def _require_vertex(self, value: T) -> _VertexNode[T]:
        node = self._find_vertex(value)
        if node is None:
            raise VertexNotFoundError(value)
        return node

    @staticmethod
    def _find_edge(tail: _VertexNode[T], head: _VertexNode[T]) -> Optional[_EdgeNode[T]]:
        # Идём по более короткому из двух списков: исходящие tail или входящие head.
        if tail.out_degree <= head.in_degree:
            edge = tail.first_out
            while edge is not None:
                if edge.head is head:
                    return edge
                edge = edge.next_out
        else:
            edge = head.first_in
            while edge is not None:
                if edge.tail is tail:
                    return edge
                edge = edge.next_in
        return None

    def _require_edge(self, source: T, target: T) -> _EdgeNode[T]:
        edge = self._find_edge(self._require_vertex(source), self._require_vertex(target))
        if edge is None:
            raise EdgeNotFoundError(source, target)
        return edge

    def _append_vertex(self, value: T) -> _VertexNode[T]:
        node: _VertexNode[T] = _VertexNode(value)
        if self._tail is None:
            self._head = self._tail = node
        else:
            node.prev = self._tail
            self._tail.next = node
            self._tail = node
        self._vertex_count += 1
        return node

    def _link_edge(self, tail: _VertexNode[T], head: _VertexNode[T]) -> _EdgeNode[T]:
        edge: _EdgeNode[T] = _EdgeNode(tail, head)
        # в конец списка исходящих рёбер tail («строка»)
        edge.prev_out = tail.last_out
        if tail.last_out is None:
            tail.first_out = edge
        else:
            tail.last_out.next_out = edge
        tail.last_out = edge
        # в конец списка входящих рёбер head («столбец»)
        edge.prev_in = head.last_in
        if head.last_in is None:
            head.first_in = edge
        else:
            head.last_in.next_in = edge
        head.last_in = edge
        tail.out_degree += 1
        head.in_degree += 1
        self._edge_count += 1
        return edge

    def _remove_edge_node(self, edge: _EdgeNode[T]) -> None:
        tail, head = edge.tail, edge.head
        # выкалываем из «строки» tail
        if edge.prev_out is None:
            tail.first_out = edge.next_out
        else:
            edge.prev_out.next_out = edge.next_out
        if edge.next_out is None:
            tail.last_out = edge.prev_out
        else:
            edge.next_out.prev_out = edge.prev_out
        # выкалываем из «столбца» head
        if edge.prev_in is None:
            head.first_in = edge.next_in
        else:
            edge.prev_in.next_in = edge.next_in
        if edge.next_in is None:
            head.last_in = edge.prev_in
        else:
            edge.next_in.prev_in = edge.prev_in
        edge.prev_out = edge.next_out = edge.prev_in = edge.next_in = None
        tail.out_degree -= 1
        head.in_degree -= 1
        self._edge_count -= 1
        self._touch()

    def _remove_vertex_node(self, node: _VertexNode[T]) -> None:
        while node.first_out is not None:
            self._remove_edge_node(node.first_out)
        while node.first_in is not None:
            self._remove_edge_node(node.first_in)
        if node.prev is None:
            self._head = node.next
        else:
            node.prev.next = node.next
        if node.next is None:
            self._tail = node.prev
        else:
            node.next.prev = node.prev
        node.prev = node.next = None
        self._vertex_count -= 1
        self._touch()

    def _incident_nav(self, value: T, reverse: bool) -> _Navigator:
        nav: _Navigator = _IncidentEdgesNavigator(self._require_vertex(value))
        return _ReversedNavigator(nav) if reverse else nav

    def _adjacent_nav(self, value: T, reverse: bool) -> _Navigator:
        nav: _Navigator = _AdjacentVerticesNavigator(self._require_vertex(value))
        return _ReversedNavigator(nav) if reverse else nav

    def _copy_structure_from(self, source: DirectedGraph[T]) -> None:
        memo: Dict[int, Any] = {}
        mapping: Dict[int, _VertexNode[T]] = {}
        node = source._head
        while node is not None:
            mapping[id(node)] = self._append_vertex(_copy.deepcopy(node.value, memo))
            node = node.next
        node = source._head
        while node is not None:
            edge = node.first_out
            while edge is not None:
                self._link_edge(mapping[id(edge.tail)], mapping[id(edge.head)])
                edge = edge.next_out
            node = node.next
        self._touch()
