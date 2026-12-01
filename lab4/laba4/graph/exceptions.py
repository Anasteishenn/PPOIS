"""Исключения контейнера «ориентированный граф»."""


class GraphError(Exception):
    """Базовое исключение для всех ошибок графа."""


class VertexNotFoundError(GraphError, LookupError):
    """Вершины с таким значением нет в графе."""

    def __init__(self, value: object) -> None:
        super().__init__(f"Вершина {value!r} не найдена")
        self.value = value


class VertexAlreadyExistsError(GraphError, ValueError):
    """Попытка добавить вершину, которая уже есть."""

    def __init__(self, value: object) -> None:
        super().__init__(f"Вершина {value!r} уже существует")
        self.value = value


class EdgeNotFoundError(GraphError, LookupError):
    """Ребра (source -> target) нет в графе."""

    def __init__(self, source: object, target: object) -> None:
        super().__init__(f"Ребро {source!r} -> {target!r} не найдено")
        self.source = source
        self.target = target


class EdgeAlreadyExistsError(GraphError, ValueError):
    """Попытка добавить ребро, которое уже есть (кратные рёбра запрещены)."""

    def __init__(self, source: object, target: object) -> None:
        super().__init__(f"Ребро {source!r} -> {target!r} уже существует")
        self.source = source
        self.target = target


class GraphIteratorError(GraphError):
    """Некорректная операция с итератором."""


class IteratorInvalidatedError(GraphIteratorError):
    """Граф изменили «в обход» итератора — итератор больше нельзя использовать."""

    def __init__(self) -> None:
        super().__init__("Итератор недействителен: граф был изменён после его создания")


class ForeignIteratorError(GraphIteratorError):
    """Итератор принадлежит другому графу."""

    def __init__(self) -> None:
        super().__init__("Итератор принадлежит другому графу")
