import random
import unittest
from unittest import mock

from lab4 import cli
from lab4.cli import ConsoleApp


def run_app(*answers: str) -> str:
    """Запускает меню со «сценарием» ответов и возвращает весь вывод одной строкой."""
    script = iter(answers)
    output: list = []

    def fake_input(prompt: str) -> str:
        output.append(prompt)
        try:
            return next(script)
        except StopIteration:
            raise EOFError from None

    app = ConsoleApp(fake_input, lambda *args: output.append(" ".join(map(str, args))), random.Random(0))
    app.run()
    return "\n".join(output)


class MainMenuTests(unittest.TestCase):
    def test_exit(self):
        out = run_app("0")
        self.assertIn("До свидания", out)

    def test_eof_and_bad_choice(self):
        out = run_app("abc", "7")
        self.assertIn("Нет такого пункта", out)
        self.assertIn("До свидания", out)

    def test_main_function(self):
        with mock.patch("builtins.input", side_effect=["0"]), mock.patch("builtins.print") as printer:
            cli.main()
        self.assertTrue(printer.called)


class SortingMenuTests(unittest.TestCase):
    def test_merge_ints(self):
        out = run_app("1", "1", "5 3 9 1", "1", "н", "0", "0")
        self.assertIn("Merge sort: [1, 3, 5, 9]", out)
        self.assertIn("is_sorted: True", out)

    def test_bozo_floats_reverse(self):
        out = run_app("1", "2", "1.5 3 2", "2", "д", "0", "0")
        self.assertIn("Bozo sort: [3.0, 2.0, 1.5]", out)
        self.assertIn("Случайных перестановок:", out)

    def test_strings_and_array(self):
        out = run_app("1", "3", "груша яблоко арбуз", "1", "н", "4", "4 -1 2", "1", "н", "0", "0")
        self.assertIn("['арбуз', 'груша', 'яблоко']", out)
        self.assertIn("array('i', [-1, 2, 4])", out)

    def test_students_all_keys(self):
        out = run_app("1", "5", "1", "1", "н", "5", "2", "2", "н", "5", "3", "1", "д", "0", "0")
        self.assertIn("Сидоров (гр. 421701, балл 6.4)", out)
        self.assertEqual(out.count("is_sorted: True"), 3)

    def test_random_compare(self):
        out = run_app("1", "6", "500", "0", "0")
        self.assertIn("Совпадает с sorted(): True", out)

    def test_bozo_too_many_items(self):
        out = run_app("1", "1", "9 8 7 6 5 4 3 2 1", "2", "н", "0", "0")
        self.assertIn("слишком медленный", out)

    def test_bozo_limit(self):
        with mock.patch.object(cli, "bozo_sort", side_effect=cli.BozoSortLimitError(5)) as fake:
            out = run_app("1", "1", "3 2 1", "2", "н", "0", "0")
        self.assertTrue(fake.called)
        self.assertIn("не уложился в 5", out)

    def test_bad_input(self):
        out = run_app("1", "1", "1 x", "1", "", "1", "3 1", "abc", "5", "1", "н", "0", "0")
        self.assertIn("Ошибка: Не удалось разобрать", out)
        self.assertIn("Отменено", out)
        self.assertIn("Нужно целое число", out)
        self.assertIn("в диапазоне", out)
        self.assertIn("Merge sort: [1, 3]", out)


class GraphMenuTests(unittest.TestCase):
    def test_show_and_queries(self):
        out = run_app("2", "1", "6", "A", "6", "Z", "7", "A", "B", "7", "B", "A", "8",
                      "9", "C", "10", "A", "B", "0", "0")
        self.assertIn("DirectedGraph(V=[A, B, C, D, E]", out)
        self.assertIn("C -> [A, D]", out)
        self.assertIn("Есть", out)
        self.assertIn("Нет", out)
        self.assertIn("Вершин: 5, рёбер: 7", out)
        self.assertIn("Исход: 2, заход: 2, степень: 4", out)
        self.assertIn("Степень ребра A -> B:", out)

    def test_add_remove(self):
        out = run_app("2", "2", "F", "3", "F", "A", "5", "F", "A", "4", "F", "2", "A", "5", "A", "Z",
                      "0", "0")
        self.assertIn("Вершина F добавлена", out)
        self.assertIn("Ребро F -> A добавлено", out)
        self.assertIn("Ребро F -> A удалено", out)
        self.assertIn("Ошибка: Вершина 'A' уже существует", out)
        self.assertIn("Ошибка: Вершина 'Z' не найдена", out)

    def test_traversals(self):
        out = run_app("2", "11", "12", "13", "C", "14", "A", "15", "0", "0")
        self.assertIn("Назад:  E D C B A", out)
        self.assertIn("Вперёд: A->B A->C B->C C->A C->D D->D E->A", out)
        self.assertIn("Вперёд: C->A C->D A->C B->C", out)
        self.assertIn("Вперёд: B C", out)
        self.assertIn("previous() -> E D C B A", out)

    def test_remove_by_iterator(self):
        out = run_app("2", "16", "2", "17", "1", "16", "99", "0", "0")
        self.assertIn("Удалена вершина B", out)
        self.assertIn("Удалено ребро A->C", out)
        self.assertIn("Нет элемента с таким номером", out)

    def test_compare_clear_demo_new(self):
        out = run_app("2", "18", "19", "18", "1", "20", "21", "2", "2", "5", "2", "x", "2", "", "21", "1",
                      "0", "0")
        self.assertIn("copy == g -> True", out)
        self.assertIn("copy < g -> True", out)
        self.assertIn("Граф очищен", out)
        self.assertIn("(пустой граф)", out)
        self.assertIn("Создан пустой граф", out)
        self.assertIn("Вершина 5 добавлена", out)
        self.assertIn("Ошибка: invalid literal", out)
        self.assertIn("Отменено", out)


if __name__ == "__main__":
    unittest.main()
