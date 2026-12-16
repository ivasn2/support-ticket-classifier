import unittest

try:
    from .prioritization import calculate_priority
    from .priority_test_cases import PRIORITY_TEST_CASES
except ImportError:
    from prioritization import calculate_priority
    from priority_test_cases import PRIORITY_TEST_CASES


class PriorityRulesTest(unittest.TestCase):
    def test_all_category_sentiment_combinations(self):
        for category, sentiment, expected in PRIORITY_TEST_CASES:
            with self.subTest(category=category, sentiment=sentiment):
                self.assertEqual(expected, calculate_priority(category, sentiment))

    def test_unknown_sentiment_uses_category_default(self):
        self.assertEqual("Высокий", calculate_priority("Баг", "неизвестная тональность"))
        self.assertEqual("Средний", calculate_priority("Документация", "неизвестная тональность"))
        self.assertEqual("Низкий", calculate_priority("Новая функция", "неизвестная тональность"))

    def test_unknown_category_raises_value_error(self):
        with self.assertRaises(ValueError):
            calculate_priority("Другая категория", "Негативная")


if __name__ == "__main__":
    unittest.main(verbosity=2)
