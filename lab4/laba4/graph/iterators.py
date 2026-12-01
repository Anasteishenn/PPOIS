"""Двунаправленные итераторы ориентированного графа.

Устройство (две независимые части):

1. **Навигатор** (``_Navigator``) знает, КАК ходить по конкретному списку внутри
   ортогональной структуры: где первый/последний элемент, кто следующий/предыдущий,
   и какое значение отдать пользователю. Навигаторов пять:
   вершины, все рёбра, рёбра инцидентные вершине, смежные вершины и «перевёрнутый»
   навигатор, который просто меняет местами first<->last и succ<->pred.
   Именно так получаются reverse-итераторы — без дублирования кода.

2. **Курсор** (``_BidirectionalIterator``) — сам итератор. Он стоит МЕЖДУ элементами
   (как ``ListIterator`` в Java): ``next()`` возвращает элемент справа и сдвигается
   вправо, ``previous()`` — элемент слева и сдвигается влево. Поддерживает протокол
   Python ``__iter__``/``__next__``, поэтому работает в ``for``, ``list()``, ``map()`` и т.д.

Константные итераторы (``Const...``) умеют только читать. Обычные (без ``Const``)
дополнительно умеют ``remove()`` — удалить последний возвращённый элемент.

Если граф изменили не через этот итератор, итератор становится недействительным
и при следующем обращении бросает ``IteratorInvalidatedError`` (аналог
инвалидации итераторов в STL, только с проверкой).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Generic, Optional, Tuple, TypeVar

from ._nodes import _EdgeNode, _VertexNode
from .exceptions import GraphIteratorError, IteratorInvalidatedError

if TYPE_CHECKING:  # pragma: no cover - только для подсказок типов
    from .directed_graph import DirectedGraph

T = TypeVar("T")
V = TypeVar("V")

#: Позиция внутри списка, по которому ходит итератор (узел или (узел, фаза)).
Position = Any


# ---------------------------------------------------------------------------
# Навигаторы
# ---------------------------------------------------------------------------

class _Navigator:
    """Абстрактный способ обхода. Позиция None означает «за краем списка»."""

    def first(self) -> Optional[Position]:
        raise NotImplementedError

    def last(self) -> Optional[Position]:
        raise NotImplementedError

    def succ(self, pos: Position) -> Optional[Position]:
        raise NotImplementedError

    def pred(self, pos: Position) -> Optional[Position]:
        raise NotImplementedError

    def value(self, pos: Position) -> Any:
        raise NotImplementedError

    def node(self, pos: Position) -> Any:
        """Внутренний узел, соответствующий позиции (нужен для удаления)."""
        return pos


class _ReversedNavigator(_Navigator):
    """Обёртка, переворачивающая направление обхода любого навигатора."""

    def __init__(self, inner: _Navigator) -> None:
        self._inner = inner

    def first(self) -> Optional[Position]:
        return self._inner.last()

    def last(self) -> Optional[Position]:
        return self._inner.first()

    def succ(self, pos: Position) -> Optional[Position]:
        return self._inner.pred(pos)

    def pred(self, pos: Position) -> Optional[Position]:
        return self._inner.succ(pos)

    def value(self, pos: Position) -> Any:
        return self._inner.value(pos)

    def node(self, pos: Position) -> Any:
        return self._inner.node(pos)


class _VertexNavigator(_Navigator):
    """Обход двусвязного списка вершин графа."""

    def __init__(self, graph: DirectedGraph[Any]) -> None:
        self._graph = graph

    def first(self) -> Optional[_VertexNode[Any]]:
        return self._graph._head

    def last(self) -> Optional[_VertexNode[Any]]:
        return self._graph._tail

    def succ(self, pos: _VertexNode[Any]) -> Optional[_VertexNode[Any]]:
        return pos.next

    def pred(self, pos: _VertexNode[Any]) -> Optional[_VertexNode[Any]]:
        return pos.prev

    def value(self, pos: _VertexNode[Any]) -> Any:
        return pos.value


class _AllEdgesNavigator(_Navigator):
    """Обход ВСЕХ рёбер: вершины по порядку, у каждой — список исходящих рёбер.

    Каждое ребро ровно одно у своей вершины-начала, поэтому ничего не повторяется.
    """

    def __init__(self, graph: DirectedGraph[Any]) -> None:
        self._graph = graph

    @staticmethod
    def _first_out_from(vertex: Optional[_VertexNode[Any]]) -> Optional[_EdgeNode[Any]]:
        while vertex is not None:
            if vertex.first_out is not None:
                return vertex.first_out
            vertex = vertex.next
        return None

    @staticmethod
    def _last_out_from(vertex: Optional[_VertexNode[Any]]) -> Optional[_EdgeNode[Any]]:
        while vertex is not None:
            if vertex.last_out is not None:
                return vertex.last_out
            vertex = vertex.prev
        return None

    def first(self) -> Optional[_EdgeNode[Any]]:
        return self._first_out_from(self._graph._head)

    def last(self) -> Optional[_EdgeNode[Any]]:
        return self._last_out_from(self._graph._tail)

    def succ(self, pos: _EdgeNode[Any]) -> Optional[_EdgeNode[Any]]:
        if pos.next_out is not None:
            return pos.next_out
        return self._first_out_from(pos.tail.next)

    def pred(self, pos: _EdgeNode[Any]) -> Optional[_EdgeNode[Any]]:
        if pos.prev_out is not None:
            return pos.prev_out
        return self._last_out_from(pos.tail.prev)

    def value(self, pos: _EdgeNode[Any]) -> Tuple[Any, Any]:
        return pos.tail.value, pos.head.value


class _IncidentEdgesNavigator(_Navigator):
    """Рёбра, инцидентные вершине: сначала исходящие («out»), затем входящие («in»).

    Петля v -> v лежит в обоих списках, поэтому во входящих она пропускается,
    чтобы не выдавать одно ребро дважды. Позиция — пара (ребро, фаза).
    """

    _OUT = "out"
    _IN = "in"

    def __init__(self, vertex: _VertexNode[Any]) -> None:
        self._vertex = vertex

    @staticmethod
    def _skip_loops_forward(edge: Optional[_EdgeNode[Any]]) -> Optional[_EdgeNode[Any]]:
        while edge is not None and edge.tail is edge.head:
            edge = edge.next_in
        return edge

    @staticmethod
    def _skip_loops_backward(edge: Optional[_EdgeNode[Any]]) -> Optional[_EdgeNode[Any]]:
        while edge is not None and edge.tail is edge.head:
            edge = edge.prev_in
        return edge

    def _first_in(self) -> Optional[Position]:
        edge = self._skip_loops_forward(self._vertex.first_in)
        return None if edge is None else (edge, self._IN)

    def _last_out(self) -> Optional[Position]:
        edge = self._vertex.last_out
        return None if edge is None else (edge, self._OUT)

    def first(self) -> Optional[Position]:
        if self._vertex.first_out is not None:
            return self._vertex.first_out, self._OUT
        return self._first_in()

    def last(self) -> Optional[Position]:
        edge = self._skip_loops_backward(self._vertex.last_in)
        if edge is not None:
            return edge, self._IN
        return self._last_out()

    def succ(self, pos: Position) -> Optional[Position]:
        edge, phase = pos
        if phase == self._OUT:
            if edge.next_out is not None:
                return edge.next_out, self._OUT
            return self._first_in()
        nxt = self._skip_loops_forward(edge.next_in)
        return None if nxt is None else (nxt, self._IN)

    def pred(self, pos: Position) -> Optional[Position]:
        edge, phase = pos
        if phase == self._IN:
            prv = self._skip_loops_backward(edge.prev_in)
            if prv is not None:
                return prv, self._IN
            return self._last_out()
        return None if edge.prev_out is None else (edge.prev_out, self._OUT)

    def value(self, pos: Position) -> Tuple[Any, Any]:
        edge = pos[0]
        return edge.tail.value, edge.head.value

    def node(self, pos: Position) -> _EdgeNode[Any]:
        return pos[0]


class _AdjacentVerticesNavigator(_Navigator):
    """Вершины, смежные вершине v, — концы исходящих из v рёбер (v -> w)."""

    def __init__(self, vertex: _VertexNode[Any]) -> None:
        self._vertex = vertex

    def first(self) -> Optional[_EdgeNode[Any]]:
        return self._vertex.first_out

    def last(self) -> Optional[_EdgeNode[Any]]:
        return self._vertex.last_out

    def succ(self, pos: _EdgeNode[Any]) -> Optional[_EdgeNode[Any]]:
        return pos.next_out

    def pred(self, pos: _EdgeNode[Any]) -> Optional[_EdgeNode[Any]]:
        return pos.prev_out

    def value(self, pos: _EdgeNode[Any]) -> Any:
        return pos.head.value


# ---------------------------------------------------------------------------
# Курсор (общая часть всех итераторов)
# ---------------------------------------------------------------------------

class _BidirectionalIterator(Generic[V]):
    """Двунаправленный итератор-курсор. Стоит между элементами.

    ``[ a | b c ]``: ``previous()`` вернёт ``a``, ``next()`` вернёт ``b``.
    """

    def __init__(self, graph: DirectedGraph[Any], navigator: _Navigator) -> None:
        self._graph = graph
        self._nav = navigator
        self._version = graph._version
        self._next_pos: Optional[Position] = navigator.first()
        self._prev_pos: Optional[Position] = None
        self._last_pos: Optional[Position] = None  # последний возвращённый элемент

    # --- служебное ---------------------------------------------------------
    def _check_valid(self) -> None:
        if self._version != self._graph._version:
            raise IteratorInvalidatedError()

    @property
    def graph(self) -> DirectedGraph[Any]:
        """Граф, которому принадлежит итератор."""
        return self._graph

    # --- протокол итератора Python ----------------------------------------
    def __iter__(self) -> _BidirectionalIterator[V]:
        return self

    def __next__(self) -> V:
        self._check_valid()
        if self._next_pos is None:
            raise StopIteration
        pos = self._next_pos
        self._prev_pos = pos
        self._next_pos = self._nav.succ(pos)
        self._last_pos = pos
        return self._nav.value(pos)

    # --- двунаправленность -------------------------------------------------
    def has_next(self) -> bool:
        """Есть ли элемент справа от курсора."""
        self._check_valid()
        return self._next_pos is not None

    def has_previous(self) -> bool:
        """Есть ли элемент слева от курсора."""
        self._check_valid()
        return self._prev_pos is not None

    def next(self) -> V:
        """Вернуть следующий элемент и сдвинуться вперёд (StopIteration в конце)."""
        return self.__next__()

    def previous(self) -> V:
        """Вернуть предыдущий элемент и сдвинуться назад (StopIteration в начале)."""
        self._check_valid()
        if self._prev_pos is None:
            raise StopIteration
        pos = self._prev_pos
        self._next_pos = pos
        self._prev_pos = self._nav.pred(pos)
        self._last_pos = pos
        return self._nav.value(pos)

    def to_begin(self) -> None:
        """Поставить курсор перед первым элементом."""
        self._check_valid()
        self._prev_pos, self._next_pos, self._last_pos = None, self._nav.first(), None

    def to_end(self) -> None:
        """Поставить курсор после последнего элемента (удобно для обхода назад)."""
        self._check_valid()
        self._prev_pos, self._next_pos, self._last_pos = self._nav.last(), None, None

    # --- удаление (используется только неконстантными наследниками) --------
    def _remove_last(self, remover: Callable[[Any], None]) -> None:
        self._check_valid()
        if self._last_pos is None:
            raise GraphIteratorError(
                "Нечего удалять: сначала вызовите next()/previous() (и не более одного remove() подряд)")
        pos = self._last_pos
        # Соседей вычисляем ДО удаления, пока узел ещё связан со списком.
        if pos == self._prev_pos:
            self._prev_pos = self._nav.pred(pos)
        else:
            self._next_pos = self._nav.succ(pos)
        remover(self._nav.node(pos))
        self._last_pos = None
        self._version = self._graph._version  # этот итератор остаётся рабочим


# ---------------------------------------------------------------------------
# Публичные классы итераторов
# ---------------------------------------------------------------------------

class ConstVertexIterator(_BidirectionalIterator[T]):
    """Константный итератор по вершинам (выдаёт значения вершин, только чтение)."""


class VertexIterator(ConstVertexIterator[T]):
    """Итератор по вершинам с возможностью удаления."""

    def remove(self) -> None:
        """Удалить вершину, которую последней вернул next()/previous() (вместе с её рёбрами)."""
        self._remove_last(self._graph._remove_vertex_node)


class ConstEdgeIterator(_BidirectionalIterator[Tuple[T, T]]):
    """Константный итератор по рёбрам. Ребро выдаётся кортежем (начало, конец)."""


class EdgeIterator(ConstEdgeIterator[T]):
    """Итератор по рёбрам с возможностью удаления."""

    def remove(self) -> None:
        """Удалить ребро, которое последним вернул next()/previous()."""
        self._remove_last(self._graph._remove_edge_node)


class ConstAdjacentVertexIterator(_BidirectionalIterator[T]):
    """Константный итератор по вершинам, смежным данной (концы исходящих рёбер)."""


class AdjacentVertexIterator(ConstAdjacentVertexIterator[T]):
    """Итератор по смежным вершинам; remove() убирает СМЕЖНОСТЬ, т.е. ребро v -> w."""

    def remove(self) -> None:
        """Удалить ребро к последней возвращённой смежной вершине (сама вершина остаётся)."""
        self._remove_last(self._graph._remove_edge_node)
