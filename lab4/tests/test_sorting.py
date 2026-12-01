import array
import random
import unittest
from collections import UserList

from lab4.sorting import (BozoSortLimitError, SortError, bozo_sort, bozo_sorted, is_sorted, merge_sort,
                          merge_sorted)
from lab4.student import Student


class MergeSortTests(unittest.TestCase):
    def test_empty_and_single(self):
        self.assertEqual(merge_sort([]), [])
        self.assertEqual(merge_sort([42]), [42])

    def test_ints(self):
        data = [5, -2, 9, 0, 3, 3, -7]
        self.assertEqual(merge_sort(data), sorted([5, -2, 9, 0, 3, 3, -7]))

    def test_returns_same_object(self):
        data = [3, 1, 2]
        self.assertIs(merge_sort(data), data)

    def test_reverse(self):
        self.assertEqual(merge_sort([1, 3, 2], reverse=True), [3, 2, 1])

    def test_floats_and_strings(self):
        self.assertEqual(merge_sort([2.5, -1.0, 0.1]), [-1.0, 0.1, 2.5])
        self.assertEqual(merge_sort(["pear", "apple", "fig"]), ["apple", "fig", "pear"])

    def test_key(self):
        self.assertEqual(merge_sort(["ccc", "a", "bb"], key=len), ["a", "bb", "ccc"])

    def test_random_matches_builtin(self):
        rng = random.Random(1)
        for size in range(0, 60):
            data = [rng.randint(-20, 20) for _ in range(size)]
            self.assertEqual(merge_sort(list(data)), sorted(data))
            self.assertEqual(merge_sort(list(data), reverse=True), sorted(data, reverse=True))

    def test_stability(self):
        pairs = [(1, "a"), (0, "b"), (1, "c"), (0, "d"), (1, "e")]
        self.assertEqual(merge_sort(list(pairs), key=lambda p: p[0]), sorted(pairs, key=lambda p: p[0]))
        self.assertEqual(merge_sort(list(pairs), key=lambda p: p[0], reverse=True),
                         sorted(pairs, key=lambda p: p[0], reverse=True))

    def test_array_and_other_mutable_sequences(self):
        arr = array.array("i", [4, 1, 3])
        self.assertEqual(merge_sort(arr), array.array("i", [1, 3, 4]))
        self.assertEqual(merge_sort(bytearray(b"cab")), bytearray(b"abc"))
        self.assertEqual(list(merge_sort(UserList([3, 2, 1]))), [1, 2, 3])

    def test_immutable_rejected(self):
        with self.assertRaises(TypeError):
            merge_sort((3, 2, 1))  # type: ignore[arg-type]

    def test_bad_key(self):
        with self.assertRaises(TypeError):
            merge_sort([1, 2], key=5)  # type: ignore[arg-type]

    def test_merge_sorted_any_iterable(self):
        source = (3, 1, 2)
        self.assertEqual(merge_sorted(source), [1, 2, 3])
        self.assertEqual(source, (3, 1, 2))
        self.assertEqual(merge_sorted({5, 4}, reverse=True), [5, 4])
        self.assertEqual(merge_sorted(x * x for x in (3, -1)), [1, 9])

    def test_students(self):
        students = [Student("B", 1, 8), Student("A", 2, 8), Student("C", 1, 5)]
        self.assertEqual([s.name for s in merge_sort(list(students))], ["C", "A", "B"])
        self.assertEqual([s.name for s in merge_sort(list(students), key=lambda s: s.name)], ["A", "B", "C"])
        self.assertEqual([s.name for s in merge_sort(list(students), key=lambda s: (s.group, s.name))],
                         ["B", "C", "A"])


class BozoSortTests(unittest.TestCase):
    def test_sorts(self):
        rng = random.Random(7)
        for size in range(0, 7):
            data = [rng.randint(0, 9) for _ in range(size)]
            self.assertEqual(bozo_sort(list(data), rng=random.Random(size)), sorted(data))

    def test_reverse_key_and_array(self):
        self.assertEqual(bozo_sort([1, 3, 2], reverse=True, rng=random.Random(0)), [3, 2, 1])
        self.assertEqual(bozo_sort(["bb", "a", "ccc"], key=len, rng=random.Random(0)), ["a", "bb", "ccc"])
        self.assertEqual(bozo_sort(array.array("d", [2.0, 1.0])), array.array("d", [1.0, 2.0]))

    def test_on_swap_callback(self):
        swaps = []
        bozo_sort([3, 2, 1], rng=random.Random(3), on_swap=lambda i, j: swaps.append((i, j)))
        self.assertTrue(swaps)
        sorted_swaps = []
        bozo_sort([1, 2, 3], on_swap=lambda i, j: sorted_swaps.append(1))
        self.assertEqual(sorted_swaps, [])

    def test_limit(self):
        data = [5, 4, 3, 2, 1, 0]
        with self.assertRaises(BozoSortLimitError) as ctx:
            bozo_sort(data, rng=random.Random(0), max_swaps=3)
        self.assertEqual(ctx.exception.max_swaps, 3)
        self.assertIsInstance(ctx.exception, SortError)
        self.assertEqual(data, [5, 4, 3, 2, 1, 0])  # при ошибке исходные данные не тронуты

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            bozo_sort([2, 1], max_swaps=-1)
        with self.assertRaises(TypeError):
            bozo_sort("cba")  # type: ignore[arg-type]

    def test_bozo_sorted(self):
        self.assertEqual(bozo_sorted((2, 1, 3), rng=random.Random(1)), [1, 2, 3])

    def test_students(self):
        students = [Student("B", 1, 8), Student("A", 2, 9), Student("C", 1, 5)]
        result = bozo_sort(students, rng=random.Random(2))
        self.assertEqual([s.name for s in result], ["C", "B", "A"])


class IsSortedTests(unittest.TestCase):
    def test_is_sorted(self):
        self.assertTrue(is_sorted([]))
        self.assertTrue(is_sorted([1, 1, 2]))
        self.assertFalse(is_sorted([2, 1]))
        self.assertTrue(is_sorted([3, 2, 2], reverse=True))
        self.assertTrue(is_sorted(["a", "bb"], key=len))


class StudentTests(unittest.TestCase):
    def test_comparison_and_text(self):
        a, b = Student("Анна", 1, 7.5), Student("Борис", 2, 8)
        self.assertLess(a, b)
        self.assertGreaterEqual(b, a)
        self.assertEqual(a, Student(" Анна ", 1, 7.5))
        self.assertNotEqual(a, "Анна")
        self.assertEqual(hash(a), hash(Student("Анна", 1, 7.5)))
        self.assertEqual(str(a), "Анна (гр. 1, балл 7.5)")
        self.assertEqual(repr(a), "Student('Анна', 1, 7.5)")
        with self.assertRaises(TypeError):
            _ = a < 5

    def test_validation(self):
        with self.assertRaises(ValueError):
            Student("  ", 1, 5)
        with self.assertRaises(ValueError):
            Student("X", 1, 11)


if __name__ == "__main__":
    unittest.main()
