"""Тесты для командной строки (CLI) и точки входа."""

import subprocess
import sys
import tempfile
import unittest
from datetime import datetime

from log_analyzer.exceptions import FilterValidationError
from main import create_cli_parser, parse_date_arg


class TestCLI(unittest.TestCase):
    """Набор тестов для проверки аргументов командной строки."""

    def setUp(self) -> None:
        self.parser = create_cli_parser()

    def test_parse_date_arg_formats(self) -> None:
        d1 = parse_date_arg("2026-10-15")
        self.assertEqual(d1, datetime(2026, 10, 15, 0, 0, 0))

        d2 = parse_date_arg("2026-10-15 14:30")
        self.assertEqual(d2, datetime(2026, 10, 15, 14, 30, 0))

        d3 = parse_date_arg("2026-10-15 14:30:45")
        self.assertEqual(d3, datetime(2026, 10, 15, 14, 30, 45))

        self.assertIsNone(parse_date_arg(None))
        self.assertIsNone(parse_date_arg(""))

        with self.assertRaises(FilterValidationError):
            parse_date_arg("invalid-date-string")

    def test_cli_argument_parsing(self) -> None:
        args = self.parser.parse_args([
            "data/sample.log",
            "-o", "output.json",
            "-f", "json",
            "-l", "ERROR,WARNING",
            "-k", "database",
            "-v",
        ])
        self.assertEqual(args.logfile, "data/sample.log")
        self.assertEqual(args.output, "output.json")
        self.assertEqual(args.format, "json")
        self.assertEqual(args.level, "ERROR,WARNING")
        self.assertEqual(args.keyword, "database")
        self.assertTrue(args.verbose)

    def test_subprocess_execution(self) -> None:
        result = subprocess.run(
            [sys.executable, "main.py", "data/sample.log"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("ОТЧЕТ ПО АНАЛИЗУ ЛОГА", result.stdout)


if __name__ == "__main__":
    unittest.main()
