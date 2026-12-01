"""Консольное меню: демонстрация сортировок (задание 1) и графа (задание 2).

Функции ввода/вывода передаются в конструктор, поэтому меню можно
полностью протестировать, подставив «сценарий» ввода вместо клавиатуры.
"""

from __future__ import annotations

import array
import random
from typing import Any, Callable, Dict, List, Optional, Tuple

from .graph import DirectedGraph, GraphError
from .sorting import BozoSortLimitError, bozo_sort, is_sorted, merge_sort
from .student import Student

InputFunc = Callable[[str], str]
OutputFunc = Callable[..., None]

#: Bozo sort очень медленный — в меню ограничиваем размер данных.
BOZO_MAX_ITEMS = 8

DEMO_STUDENTS = [
    Student("Иванов", 421701, 7.8),
    Student("Петрова", 421702, 9.1),
    Student("Сидоров", 421701, 6.4),
    Student("Козлова", 421703, 9.1),
    Student("Андреев", 421702, 7.8),
    Student("Борисова", 421701, 8.5),
]

DEMO_VERTICES = ["A", "B", "C", "D", "E"]
DEMO_EDGES = [("A", "B"), ("A", "C"), ("B", "C"), ("C", "A"), ("C", "D"), ("D", "D"), ("E", "A")]


class _BackToMenu(Exception):
    """Пользователь отменил ввод (пустая строка там, где нужен ответ)."""


class ConsoleApp:
    """Главное меню приложения."""

    def __init__(self, input_func: InputFunc = input, output_func: OutputFunc = print,
                 rng: Optional[random.Random] = None) -> None:
        self._input = input_func
        self._print = output_func
        self._rng = rng if rng is not None else random.Random()
        self._graph: DirectedGraph[Any] = DirectedGraph.build(DEMO_VERTICES, DEMO_EDGES)
        self._parse_vertex: Callable[[str], Any] = str
        self._vertex_type_name = "строки"

    # ------------------------------------------------------------------
    # Ввод
    # ------------------------------------------------------------------
    def _ask(self, prompt: str) -> str:
        return self._input(prompt).strip()

    def _ask_int(self, prompt: str, low: Optional[int] = None, high: Optional[int] = None) -> int:
        while True:
            text = self._ask(prompt)
            if text == "":
                raise _BackToMenu
            try:
                value = int(text)
            except ValueError:
                self._print("  Нужно целое число.")
                continue
            if (low is not None and value < low) or (high is not None and value > high):
                self._print(f"  Число должно быть в диапазоне [{low}; {high}].")
                continue
            return value

    def _ask_yes(self, prompt: str) -> bool:
        return self._ask(prompt + " (д/н): ").lower() in ("д", "да", "y", "yes")

    def _ask_vertex(self, prompt: str = "Вершина: ") -> Any:
        text = self._ask(prompt)
        if text == "":
            raise _BackToMenu
        return self._parse_vertex(text)

    def _choose(self, title: str, items: List[Tuple[str, Callable[[], None]]]) -> bool:
        """Показать меню, выполнить выбранный пункт. False — пользователь выбрал «0».
        Ошибки (исключения) перехватываются и выводятся, программа не падает."""
        self._print()
        self._print(f"=== {title} ===")
        for number, (caption, _) in enumerate(items, start=1):
            self._print(f"{number:>2}. {caption}")
        self._print(" 0. Назад / выход")
        choice = self._ask("> ")
        if choice == "0":
            return False
        if not choice.isdigit() or not 1 <= int(choice) <= len(items):
            self._print("Нет такого пункта меню.")
            return True
        try:
            items[int(choice) - 1][1]()
        except _BackToMenu:
            self._print("Отменено.")
        except (GraphError, ValueError, TypeError) as error:
            self._print(f"Ошибка: {error}")
        return True

    # ------------------------------------------------------------------
    # Запуск
    # ------------------------------------------------------------------
    def run(self) -> None:
        self._print("Лабораторная работа №4, вариант 10")
        self._print("Merge sort + Bozo sort; ориентированный граф (ортогональный список)")
        try:
            while self._choose("Главное меню", [
                ("Сортировка (Merge sort / Bozo sort)", self._sorting_menu),
                ("Граф (ориентированный, ортогональный список)", self._graph_menu),
            ]):
                pass
        except (EOFError, KeyboardInterrupt):
            self._print()
        self._print("До свидания!")

    # ------------------------------------------------------------------
    # Сортировка
    # ------------------------------------------------------------------
    def _sorting_menu(self) -> None:
        while self._choose("Сортировка", [
            ("Список целых чисел (ввод с клавиатуры)", lambda: self._sort_typed_list(int, "целые")),
            ("Список вещественных чисел (ввод)", lambda: self._sort_typed_list(float, "вещественные")),
            ("Список строк (ввод)", lambda: self._sort_typed_list(str, "строки")),
            ("Массив array.array('i') (ввод)", self._sort_array),
            ("Список студентов (пользовательский класс)", self._sort_students),
            ("Случайные числа: сравнение со встроенным sorted()", self._sort_random),
        ]):
            pass

    def _choose_algorithm(self) -> Tuple[str, Callable[..., Any]]:
        number = self._ask_int("Алгоритм: 1 — Merge sort, 2 — Bozo sort: ", 1, 2)
        return ("Merge sort", merge_sort) if number == 1 else ("Bozo sort", bozo_sort)

    def _run_sort(self, data: Any, key: Optional[Callable[[Any], Any]] = None) -> None:
        name, algorithm = self._choose_algorithm()
        reverse = self._ask_yes("По убыванию?")
        options: Dict[str, Any] = {"key": key, "reverse": reverse}
        swaps = [0]
        if algorithm is bozo_sort:
            if len(data) > BOZO_MAX_ITEMS:
                self._print(f"Bozo sort слишком медленный: не больше {BOZO_MAX_ITEMS} элементов.")
                return
            options["rng"] = self._rng
            # функциональный объект (лямбда) — считает перестановки
            options["on_swap"] = lambda i, j: swaps.__setitem__(0, swaps[0] + 1)
        try:
            algorithm(data, **options)
        except BozoSortLimitError as error:
            self._print(f"Ошибка: {error}")
            return
        self._print(f"{name}: {self._format(data)}")
        if algorithm is bozo_sort:
            self._print(f"Случайных перестановок: {swaps[0]}")
        self._print(f"Проверка is_sorted: {is_sorted(data, key=key, reverse=reverse)}")

    @staticmethod
    def _format(data: Any) -> str:
        if isinstance(data, list) and data and isinstance(data[0], Student):
            return "\n  " + "\n  ".join(map(str, data))
        return str(data)

    def _read_items(self, convert: Callable[[str], Any], type_name: str) -> List[Any]:
        text = self._ask(f"Введите {type_name} через пробел: ")
        if text == "":
            raise _BackToMenu
        try:
            return [convert(part) for part in text.split()]
        except ValueError:
            raise ValueError(f"Не удалось разобрать ввод как {type_name}") from None

    def _sort_typed_list(self, convert: Callable[[str], Any], type_name: str) -> None:
        self._run_sort(self._read_items(convert, type_name))

    def _sort_array(self) -> None:
        self._run_sort(array.array("i", self._read_items(int, "целые")))

    def _sort_students(self) -> None:
        students = list(DEMO_STUDENTS)
        self._print("Исходный список:" + self._format(students))
        mode = self._ask_int("Ключ: 1 — оператор < (балл, имя), 2 — имя, 3 — (группа, балл): ", 1, 3)
        keys: Dict[int, Optional[Callable[[Student], Any]]] = {
            1: None,
            2: lambda s: s.name,
            3: lambda s: (s.group, s.average),
        }
        self._run_sort(students, keys[mode])

    def _sort_random(self) -> None:
        size = self._ask_int("Сколько чисел (1..10000): ", 1, 10000)
        data = [self._rng.randint(-1000, 1000) for _ in range(size)]
        expected = sorted(data)
        merge_sort(data)
        self._print(f"Первые 20 после merge_sort: {data[:20]}")
        self._print(f"Совпадает с sorted(): {data == expected}")

    # ------------------------------------------------------------------
    # Граф
    # ------------------------------------------------------------------
    def _graph_menu(self) -> None:
        while self._choose(f"Граф (вершины: {self._vertex_type_name})", [
            ("Показать граф", self._show_graph),
            ("Добавить вершину", self._add_vertex),
            ("Добавить ребро", self._add_edge),
            ("Удалить вершину", lambda: self._graph.remove_vertex(self._ask_vertex())),
            ("Удалить ребро", self._remove_edge),
            ("Есть ли вершина?", self._check_vertex),
            ("Есть ли ребро?", self._check_edge),
            ("Количество вершин и рёбер", self._show_counts),
            ("Степень вершины", self._vertex_degree),
            ("Степень ребра", self._edge_degree),
            ("Обход вершин (прямой и обратный)", self._walk_vertices),
            ("Обход рёбер (прямой и обратный)", self._walk_edges),
            ("Рёбра, инцидентные вершине", self._walk_incident),
            ("Вершины, смежные вершине", self._walk_adjacent),
            ("Двунаправленный итератор: вперёд и назад", self._bidirectional_demo),
            ("Удалить вершину по итератору (по номеру)", self._remove_vertex_by_iterator),
            ("Удалить ребро по итератору (по номеру)", self._remove_edge_by_iterator),
            ("Копирование, присваивание и сравнение графов", self._compare_demo),
            ("Очистить граф", self._clear_graph),
            ("Загрузить демонстрационный граф", self._load_demo),
            ("Новый пустой граф (выбрать тип вершин)", self._new_graph),
        ]):
            pass

    def _show_graph(self) -> None:
        self._print(str(self._graph))
        self._print(self._graph.to_adjacency_string())

    def _add_vertex(self) -> None:
        value = self._ask_vertex()
        self._graph.add_vertex(value)
        self._print(f"Вершина {value} добавлена.")

    def _ask_edge(self) -> Tuple[Any, Any]:
        return self._ask_vertex("Начало ребра: "), self._ask_vertex("Конец ребра: ")

    def _add_edge(self) -> None:
        source, target = self._ask_edge()
        self._graph.add_edge(source, target)
        self._print(f"Ребро {source} -> {target} добавлено.")

    def _remove_edge(self) -> None:
        source, target = self._ask_edge()
        self._graph.remove_edge(source, target)
        self._print(f"Ребро {source} -> {target} удалено.")

    def _check_vertex(self) -> None:
        value = self._ask_vertex()
        self._print("Есть" if value in self._graph else "Нет")

    def _check_edge(self) -> None:
        self._print("Есть" if self._graph.has_edge(*self._ask_edge()) else "Нет")

    def _show_counts(self) -> None:
        self._print(f"Вершин: {self._graph.vertex_count()}, рёбер: {self._graph.edge_count()}, "
                    f"пустой: {self._graph.is_empty()}")

    def _vertex_degree(self) -> None:
        value = self._ask_vertex()
        self._print(f"Исход: {self._graph.out_degree(value)}, заход: {self._graph.in_degree(value)}, "
                    f"степень: {self._graph.degree(value)}")

    def _edge_degree(self) -> None:
        source, target = self._ask_edge()
        self._print(f"Степень ребра {source} -> {target}: {self._graph.edge_degree(source, target)}")

    @staticmethod
    def _edge_text(edge: Tuple[Any, Any]) -> str:
        return f"{edge[0]}->{edge[1]}"

    def _walk_vertices(self) -> None:
        self._print("Вперёд: " + " ".join(map(str, self._graph.const_vertices())))
        self._print("Назад:  " + " ".join(map(str, self._graph.const_vertices_reversed())))

    def _walk_edges(self) -> None:
        self._print("Вперёд: " + " ".join(map(self._edge_text, self._graph.const_edges())))
        self._print("Назад:  " + " ".join(map(self._edge_text, self._graph.const_edges_reversed())))

    def _walk_incident(self) -> None:
        value = self._ask_vertex()
        self._print("Вперёд: " + " ".join(map(self._edge_text, self._graph.const_incident_edges(value))))
        self._print("Назад:  " + " ".join(
            map(self._edge_text, self._graph.const_incident_edges_reversed(value))))

    def _walk_adjacent(self) -> None:
        value = self._ask_vertex()
        self._print("Вперёд: " + " ".join(map(str, self._graph.const_adjacent_vertices(value))))
        self._print("Назад:  " + " ".join(map(str, self._graph.const_adjacent_vertices_reversed(value))))

    def _bidirectional_demo(self) -> None:
        iterator = self._graph.const_vertices()
        forward = []
        while iterator.has_next():
            forward.append(str(iterator.next()))
        backward = []
        while iterator.has_previous():
            backward.append(str(iterator.previous()))
        self._print("Один и тот же итератор: next() -> " + " ".join(forward))
        self._print("                     previous() -> " + " ".join(backward))

    @staticmethod
    def _advance(iterator: Any, count: int) -> Any:
        """Сдвинуть итератор на count элементов вперёд и вернуть последний из них."""
        value = None
        for _ in range(count):
            if not iterator.has_next():
                raise ValueError("Нет элемента с таким номером")
            value = iterator.next()
        return value

    def _remove_vertex_by_iterator(self) -> None:
        self._walk_vertices()
        number = self._ask_int("Номер вершины (с 1): ", 1)
        iterator = self._graph.vertices()
        value = self._advance(iterator, number)
        self._graph.remove_vertex_at(iterator)
        self._print(f"Удалена вершина {value}.")

    def _remove_edge_by_iterator(self) -> None:
        self._walk_edges()
        number = self._ask_int("Номер ребра (с 1): ", 1)
        iterator = self._graph.edges()
        edge = self._advance(iterator, number)
        self._graph.remove_edge_at(iterator)
        self._print(f"Удалено ребро {self._edge_text(edge)}.")

    def _compare_demo(self) -> None:
        copy = DirectedGraph(self._graph)  # конструктор копирования
        self._print(f"copy = DirectedGraph(g):   copy == g -> {copy == self._graph}, "
                    f"copy != g -> {copy != self._graph}")
        first = next(iter(copy), None)
        if first is not None:
            copy.remove_vertex(first)
            self._print(f"Из копии удалена вершина {first}:")
            self._print(f"  copy < g -> {copy < self._graph}, copy <= g -> {copy <= self._graph}, "
                        f"g > copy -> {self._graph > copy}, g >= copy -> {self._graph >= copy}")
        other: DirectedGraph[Any] = DirectedGraph()
        other.assign_from(self._graph)  # присваивание копированием
        self._print(f"other.assign_from(g):   other == g -> {other == self._graph}")
        self._print(f"Исходный граф не изменился: {self._graph}")

    def _clear_graph(self) -> None:
        self._graph.clear()
        self._print("Граф очищен.")

    def _load_demo(self) -> None:
        self._graph = DirectedGraph.build(DEMO_VERTICES, DEMO_EDGES)
        self._parse_vertex, self._vertex_type_name = str, "строки"
        self._show_graph()

    def _new_graph(self) -> None:
        kind = self._ask_int("Тип вершин: 1 — строки, 2 — целые числа: ", 1, 2)
        if kind == 1:
            self._graph, self._parse_vertex, self._vertex_type_name = DirectedGraph[str](), str, "строки"
        else:
            self._graph, self._parse_vertex, self._vertex_type_name = DirectedGraph[int](), int, "целые числа"
        self._print("Создан пустой граф.")


def main() -> None:
    ConsoleApp(input, print).run()
