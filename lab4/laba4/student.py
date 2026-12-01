"""Пользовательский класс для демонстрации сортировки собственных объектов."""

from __future__ import annotations

from functools import total_ordering
from typing import Any


@total_ordering
class Student:
    """Студент: имя, номер группы и средний балл.

    «Естественный» порядок (оператор ``<``) — по среднему баллу, при равенстве — по имени.
    Остальные операторы (``<=``, ``>``, ``>=``) достраивает декоратор ``total_ordering``.
    """

    def __init__(self, name: str, group: int, average: float) -> None:
        if not name or not name.strip():
            raise ValueError("Имя студента не может быть пустым")
        if not 0 <= average <= 10:
            raise ValueError("Средний балл должен быть от 0 до 10")
        self.name = name.strip()
        self.group = group
        self.average = float(average)

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, Student):
            return NotImplemented
        return (self.name, self.group, self.average) == (other.name, other.group, other.average)

    def __lt__(self, other: Any) -> bool:
        if not isinstance(other, Student):
            return NotImplemented
        return (self.average, self.name) < (other.average, other.name)

    def __hash__(self) -> int:
        return hash((self.name, self.group, self.average))

    def __repr__(self) -> str:
        return f"Student({self.name!r}, {self.group}, {self.average})"

    def __str__(self) -> str:
        return f"{self.name} (гр. {self.group}, балл {self.average:.1f})"
