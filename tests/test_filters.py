"""Тесты для модуля фильтрации записей логов."""

import unittest
from datetime import datetime

from log_analyzer.exceptions import FilterValidationError
from log_analyzer.filters import LogFilter
from log_analyzer.models import LogEntry


class TestLogFilter(unittest.TestCase):
    """Набор тестов для проверки LogFilter."""

    def setUp(self) -> None:
        self.entries = [
            LogEntry(
                timestamp=datetime(2026, 10, 15, 10, 0, 0),
                level="INFO",
                message="User login admin",
                raw_line="",
                line_number=1,
            ),
            LogEntry(
                timestamp=datetime(2026, 10, 15, 10, 30, 0),
                level="WARNING",
                message="High CPU usage",
                raw_line="",
                line_number=2,
            ),
            LogEntry(
                timestamp=datetime(2026, 10, 15, 11, 0, 0),
                level="ERROR",
                message="Database connection failed",
                raw_line="",
                line_number=3,
            ),
            LogEntry(
                timestamp=datetime(2026, 10, 15, 11, 30, 0),
                level="INFO",
                message="User logout admin",
                raw_line="",
                line_number=4,
            ),
        ]

    def test_filter_by_level(self) -> None:
        log_filter = LogFilter(levels=["ERROR"])
        res = log_filter.filter_list(self.entries)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0].level, "ERROR")

        multi_filter = LogFilter(levels=["INFO", "WARNING"])
        multi_res = multi_filter.filter_list(self.entries)
        self.assertEqual(len(multi_res), 3)

    def test_filter_by_keyword(self) -> None:
        log_filter = LogFilter(keyword="admin")
        res = log_filter.filter_list(self.entries)
        self.assertEqual(len(res), 2)
        self.assertEqual(res[0].line_number, 1)
        self.assertEqual(res[1].line_number, 4)

    def test_filter_by_date_range(self) -> None:
        start = datetime(2026, 10, 15, 10, 15, 0)
        end = datetime(2026, 10, 15, 11, 15, 0)
        log_filter = LogFilter(start_date=start, end_date=end)
        res = log_filter.filter_list(self.entries)
        self.assertEqual(len(res), 2)
        self.assertEqual(res[0].line_number, 2)
        self.assertEqual(res[1].line_number, 3)

    def test_invalid_date_range(self) -> None:
        start = datetime(2026, 10, 15, 12, 0, 0)
        end = datetime(2026, 10, 15, 10, 0, 0)
        with self.assertRaises(FilterValidationError):
            LogFilter(start_date=start, end_date=end)


if __name__ == "__main__":
    unittest.main()
