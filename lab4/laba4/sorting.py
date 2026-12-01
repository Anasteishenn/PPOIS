"""Задание 1. Обобщённые функции сортировки (вариант 10: Merge sort и Bozo sort).

Обе функции работают с любой изменяемой последовательностью (``list``,
``array.array``, ``bytearray``, собственные классы, реализующие
``MutableSequence``) и с элементами любого типа, для которых определён
оператор ``<`` (или для ключей которых он определён, если передан ``key``).

Сигнатура повторяет встроенные ``list.sort`` / ``sorted``:
``key`` — функция-ключ, ``reverse`` — сортировка по убыванию.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Iterable, MutableSequence
from typing import Any, List, Optional, Tuple, TypeVar

T = TypeVar("T")

#: Функция-ключ: превращает элемент в значение, по которому идёт сравнение.
KeyFunc = Callable[[T], Any]
#: Функция сравнения «меньше»: возвращает True, если первый аргумент должен стоять раньше.
LessFunc = Callable[[Any, Any], bool]
#: Обработчик события «поменяли местами элементы i и j» (используется в bozo_sort).
SwapCallback = Callable[[int, int], None]

#: Ограничение на число перестановок в bozo_sort по умолчанию.
DEFAULT_BOZO_MAX_SWAPS = 1_000_000


class SortError(Exception):
    """Базовое исключение модуля сортировки."""


class BozoSortLimitError(SortError):
    """Bozo sort не успел отсортировать данные за отведённое число перестановок."""

    def __init__(self, max_swaps: int) -> None:
        super().__init__(f"Bozo sort не уложился в {max_swaps} перестановок")
        self.max_swaps = max_swaps


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------

def _make_less(reverse: bool) -> LessFunc:
    """Возвращает функцию сравнения ключей с учётом направления сортировки."""
    if reverse:
        return lambda a, b: b < a
    return lambda a, b: a < b


def _check_sequence(data: Any) -> None:
    """Сортировать «на месте» можно только изменяемую последовательность."""
    if not isinstance(data, MutableSequence):
        raise TypeError(
            f"Ожидалась изменяемая последовательность (list, array.array, ...), "
            f"получено {type(data).__name__}. Для неизменяемых коллекций используйте merge_sorted()."
        )


def _decorate(data: Iterable[T], key: Optional[KeyFunc]) -> List[Tuple[Any, T]]:
    """Приём decorate-sort-undecorate: ключ вычисляется ровно один раз на элемент."""
    if key is None:
        return [(item, item) for item in data]
    if not callable(key):
        raise TypeError("Параметр key должен быть вызываемым объектом")
    return [(key(item), item) for item in data]


def _write_back(data: MutableSequence[T], pairs: List[Tuple[Any, T]]) -> None:
    """Записывает отсортированные значения обратно в исходный контейнер."""
    for index, (_, value) in enumerate(pairs):
        data[index] = value


def is_sorted(data: Iterable[T], *, key: Optional[KeyFunc] = None, reverse: bool = False) -> bool:
    """Проверяет, упорядочена ли последовательность (по неубыванию или по невозрастанию)."""
    less = _make_less(reverse)
    keys = [k for k, _ in _decorate(data, key)]
    return all(not less(keys[i + 1], keys[i]) for i in range(len(keys) - 1))


# ---------------------------------------------------------------------------
# Merge sort
# ---------------------------------------------------------------------------

def _merge_sort_range(items: List[Tuple[Any, T]], buffer: List[Tuple[Any, T]],
                      lo: int, hi: int, less: LessFunc) -> None:
    """Рекурсивно сортирует items[lo:hi], используя buffer как временную память."""
    if hi - lo < 2:
        return
    mid = (lo + hi) // 2
    _merge_sort_range(items, buffer, lo, mid, less)
    _merge_sort_range(items, buffer, mid, hi, less)

    # Половины уже стоят в нужном порядке — сливать не нужно.
    if not less(items[mid][0], items[mid - 1][0]):
        return

    buffer[lo:hi] = items[lo:hi]
    i, j, k = lo, mid, lo
    while i < mid and j < hi:
        # Берём из правой половины только если там СТРОГО меньше — это и даёт устойчивость.
        if less(buffer[j][0], buffer[i][0]):
            items[k] = buffer[j]
            j += 1
        else:
            items[k] = buffer[i]
            i += 1
        k += 1
    while i < mid:
        items[k] = buffer[i]
        i += 1
        k += 1
    # Хвост правой половины уже лежит на своём месте (k == j).


def merge_sort(data: MutableSequence[T], *, key: Optional[KeyFunc] = None,
               reverse: bool = False) -> MutableSequence[T]:
    """Сортировка слиянием «на месте» (устойчивая, O(n log n)).

    :param data: изменяемая последовательность (list, array.array, ...)
    :param key: функция-ключ, как у ``sorted``
    :param reverse: True — по убыванию
    :return: тот же объект ``data`` (удобно для цепочек вызовов)
    :raises TypeError: если data нельзя изменять или key не функция
    """
    _check_sequence(data)
    pairs = _decorate(data, key)
    _merge_sort_range(pairs, pairs[:], 0, len(pairs), _make_less(reverse))
    _write_back(data, pairs)
    return data


def merge_sorted(iterable: Iterable[T], *, key: Optional[KeyFunc] = None,
                 reverse: bool = False) -> List[T]:
    """Аналог ``sorted``: возвращает НОВЫЙ отсортированный список из любой коллекции
    (кортеж, множество, генератор, ...), исходные данные не меняются."""
    result = list(iterable)
    merge_sort(result, key=key, reverse=reverse)
    return result


# ---------------------------------------------------------------------------
# Bozo sort
# ---------------------------------------------------------------------------

def bozo_sort(data: MutableSequence[T], *, key: Optional[KeyFunc] = None, reverse: bool = False,
              rng: Optional[random.Random] = None,
              max_swaps: int = DEFAULT_BOZO_MAX_SWAPS,
              on_swap: Optional[SwapCallback] = None) -> MutableSequence[T]:
    """Bozo sort: пока последовательность не отсортирована, меняет местами
    два СЛУЧАЙНЫХ элемента. Среднее время — O(n·n!), сортировка неустойчивая.

    :param rng: генератор случайных чисел (для воспроизводимых тестов)
    :param max_swaps: защита от «вечной» работы; при превышении — BozoSortLimitError
    :param on_swap: функциональный объект, вызываемый после каждой перестановки (i, j)
    :raises BozoSortLimitError: если не уложились в max_swaps
    """
    _check_sequence(data)
    if max_swaps < 0:
        raise ValueError("max_swaps не может быть отрицательным")
    generator = rng if rng is not None else random.Random()
    less = _make_less(reverse)
    pairs = _decorate(data, key)
    n = len(pairs)

    def in_order() -> bool:
        return all(not less(pairs[i + 1][0], pairs[i][0]) for i in range(n - 1))

    swaps = 0
    while not in_order():
        if swaps >= max_swaps:
            raise BozoSortLimitError(max_swaps)
        i = generator.randrange(n)
        j = generator.randrange(n)
        pairs[i], pairs[j] = pairs[j], pairs[i]
        swaps += 1
        if on_swap is not None:
            on_swap(i, j)
    _write_back(data, pairs)
    return data


def bozo_sorted(iterable: Iterable[T], **kwargs: Any) -> List[T]:
    """Возвращает новый список, отсортированный bozo sort (параметры как у bozo_sort)."""
    result = list(iterable)
    bozo_sort(result, **kwargs)
    return result
