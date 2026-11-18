"""Тесты для модуля синтаксического анализа (парсер)."""

import os
import tempfile
import unittest
from datetime import datetime

from log_analyzer.exceptions import LogFileNotFoundError
from log_analyzer.parser import LogParser, parse_log_file


class TestLogParser(unittest.TestCase):
    """Набор тестов для проверки работы LogParser."""

    def setUp(self) -> None:
        self.parser = LogParser()

    def test_parse_valid_standard_line(self) -> None:
        line = "2026-10-15 10:00:01 [INFO] Server started on port 8080"
        entry = self.parser.parse_line(line, line_number=1)

        self.assertIsNotNone(entry)
        self.assertEqual(entry.line_number, 1)
        self.assertEqual(entry.level, "INFO")
        self.assertEqual(entry.message, "Server started on port 8080")
        self.assertEqual(entry.timestamp, datetime(2026, 10, 15, 10, 0, 1))
        self.assertFalse(entry.is_error())
        self.assertFalse(entry.is_warning())

    def test_parse_error_and_warning_lines(self) -> None:
        err_line = "2026-10-15 10:02:11 [ERROR] Database timeout"
        warn_line = "2026-10-15 10:01:23 [WARNING] High memory usage"

        err_entry = self.parser.parse_line(err_line)
        warn_entry = self.parser.parse_line(warn_line)

        self.assertIsNotNone(err_entry)
        self.assertTrue(err_entry.is_error())
        self.assertFalse(err_entry.is_warning())

        self.assertIsNotNone(warn_entry)
        self.assertTrue(warn_entry.is_warning())
        self.assertFalse(warn_entry.is_error())

    def test_parse_alt_format(self) -> None:
        line = "[ERROR]: 2026-10-15 12:30:00 - Critical disk error"
        entry = self.parser.parse_line(line)

        self.assertIsNotNone(entry)
        self.assertEqual(entry.level, "ERROR")
        self.assertEqual(entry.message, "Critical disk error")
        self.assertEqual(entry.timestamp, datetime(2026, 10, 15, 12, 30, 0))

    def test_parse_empty_and_corrupted_lines(self) -> None:
        self.assertIsNone(self.parser.parse_line(""))
        self.assertIsNone(self.parser.parse_line("   \n\t"))
        self.assertIsNone(self.parser.parse_line("NOT_A_LOG_LINE_AT_ALL"))
        self.assertIsNone(self.parser.parse_line("2026-99-99 invalid date format"))

    def test_parse_file_and_stream(self) -> None:
        content = (
            "2026-10-15 10:00:01 [INFO] Line 1\n"
            "INVALID CORRUPTED LINE\n"
            "2026-10-15 10:00:02 [ERROR] Line 2\n"
        )
        with tempfile.NamedTemporaryFile("w+", encoding="utf-8", delete=False) as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        try:
            entries = self.parser.parse_file(tmp_path)
            self.assertEqual(len(entries), 2)
            self.assertEqual(entries[0].message, "Line 1")
            self.assertEqual(entries[0].line_number, 1)
            self.assertEqual(entries[1].message, "Line 2")
            self.assertEqual(entries[1].line_number, 3)

            # Проверка функции обратной совместимости
            compat_entries = parse_log_file(tmp_path)
            self.assertEqual(len(compat_entries), 2)
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    def test_parse_empty_file(self) -> None:
        with tempfile.NamedTemporaryFile("w+", encoding="utf-8", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            entries = self.parser.parse_file(tmp_path)
            self.assertEqual(len(entries), 0)
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    def test_file_not_found(self) -> None:
        with self.assertRaises(LogFileNotFoundError):
            self.parser.parse_file("non_existing_log_file_12345.log")


if __name__ == "__main__":
    unittest.main()
