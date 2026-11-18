"""Тесты для модуля вычисления статистики."""

import unittest
from datetime import datetime

from log_analyzer.models import LogEntry
from log_analyzer.stats import StatsCalculator, calculate_stats


class TestStatsCalculator(unittest.TestCase):
    """Набор тестов для проверки StatsCalculator."""

    def setUp(self) -> None:
        self.calc = StatsCalculator(top_limit=3)
        self.sample_entries = [
            LogEntry(
                timestamp=datetime(2026, 10, 15, 10, 0, 0),
                level="INFO",
                message="Service started",
                raw_line="",
                line_number=1,
            ),
            LogEntry(
                timestamp=datetime(2026, 10, 15, 10, 1, 0),
                level="WARNING",
                message="Memory high",
                raw_line="",
                line_number=2,
            ),
            LogEntry(
                timestamp=datetime(2026, 10, 15, 10, 2, 0),
                level="ERROR",
                message="DB timeout",
                raw_line="",
                line_number=3,
            ),
            LogEntry(
                timestamp=datetime(2026, 10, 15, 10, 3, 0),
                level="ERROR",
                message="DB timeout",
                raw_line="",
                line_number=4,
            ),
            LogEntry(
                timestamp=datetime(2026, 10, 15, 10, 4, 0),
                level="CRITICAL",
                message="Disk crash",
                raw_line="",
                line_number=5,
            ),
        ]

    def test_calculate_with_log_entries(self) -> None:
        stats = self.calc.calculate(self.sample_entries)

        self.assertEqual(stats.total_lines, 5)
        self.assertEqual(stats.parsed_lines, 5)
        self.assertEqual(stats.failed_lines, 0)
        self.assertEqual(stats.levels["INFO"], 1)
        self.assertEqual(stats.levels["WARNING"], 1)
        self.assertEqual(stats.levels["ERROR"], 2)
        self.assertEqual(stats.levels["CRITICAL"], 1)

        # Проценты
        self.assertAlmostEqual(stats.level_percentages["INFO"], 20.0)
        self.assertAlmostEqual(stats.level_percentages["ERROR"], 40.0)

        # Ошибки
        self.assertEqual(len(stats.errors), 3)  # 2 ERROR + 1 CRITICAL
        self.assertEqual(stats.top_errors[0], ("DB timeout", 2))

        # Временной диапазон
        self.assertEqual(stats.first_timestamp, "2026-10-15 10:00:00")
        self.assertEqual(stats.last_timestamp, "2026-10-15 10:04:00")

    def test_backward_compatibility_dict_access(self) -> None:
        stats = calculate_stats(self.sample_entries)

        # Доступ по ключам как у словаря
        self.assertEqual(stats["total_lines"], 5)
        self.assertIn("levels", stats)
        self.assertEqual(stats["levels"]["INFO"], 1)
        self.assertEqual(len(stats["errors"]), 3)

    def test_calculate_with_raw_dicts(self) -> None:
        raw_data = [
            {"level": "INFO", "message": "Ok", "timestamp": "2026-10-15 10:00:00"},
            {"level": "ERROR", "message": "Failed", "timestamp": "2026-10-15 10:05:00"},
        ]
        stats = self.calc.calculate(raw_data)
        self.assertEqual(stats.total_lines, 2)
        self.assertEqual(stats.levels["ERROR"], 1)
        self.assertEqual(stats.errors, ["Failed"])

    def test_calculate_empty_entries(self) -> None:
        stats = self.calc.calculate([])
        self.assertEqual(stats.total_lines, 0)
        self.assertEqual(stats.parsed_lines, 0)
        self.assertEqual(stats.levels, {})
        self.assertEqual(stats.level_percentages, {})
        self.assertEqual(stats.errors, [])
        self.assertIsNone(stats.first_timestamp)


if __name__ == "__main__":
    unittest.main()
