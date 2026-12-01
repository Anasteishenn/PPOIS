"""Внутренние узлы ортогонального списка. Наружу НЕ экспортируются.

Ортогональный (крестовый) список смежности ориентированного графа:

* все вершины связаны в двусвязный список (prev / next);
* каждое ребро (дуга) u -> v — это ОДИН узел, который одновременно состоит
  в двух списках:
    - в списке ИСХОДЯЩИХ рёбер вершины u  (prev_out / next_out),
    - в списке ВХОДЯЩИХ  рёбер вершины v  (prev_in  / next_in).

Если нарисовать вершины по строкам и столбцам, исходящие рёбра лежат «по горизонтали»,
входящие — «по вертикали», отсюда название «ортогональный».
Списки сделаны двусвязными, чтобы итераторы могли ходить в обе стороны,
а удаление ребра выполнялось за O(1).
"""

from __future__ import annotations

from typing import Generic, Optional, TypeVar

T = TypeVar("T")


class _VertexNode(Generic[T]):
    """Вершина: значение + ссылки на соседние вершины и на «головы» двух списков рёбер."""

    __slots__ = ("value", "prev", "next",
                 "first_out", "last_out", "first_in", "last_in",
                 "out_degree", "in_degree")

    def __init__(self, value: T) -> None:
        self.value: T = value
        self.prev: Optional[_VertexNode[T]] = None
        self.next: Optional[_VertexNode[T]] = None
        self.first_out: Optional[_EdgeNode[T]] = None
        self.last_out: Optional[_EdgeNode[T]] = None
        self.first_in: Optional[_EdgeNode[T]] = None
        self.last_in: Optional[_EdgeNode[T]] = None
        self.out_degree = 0
        self.in_degree = 0


class _EdgeNode(Generic[T]):
    """Ребро tail -> head, входящее сразу в два списка."""

    __slots__ = ("tail", "head", "prev_out", "next_out", "prev_in", "next_in")

    def __init__(self, tail: _VertexNode[T], head: _VertexNode[T]) -> None:
        self.tail = tail
        self.head = head
        self.prev_out: Optional[_EdgeNode[T]] = None
        self.next_out: Optional[_EdgeNode[T]] = None
        self.prev_in: Optional[_EdgeNode[T]] = None
        self.next_in: Optional[_EdgeNode[T]] = None
