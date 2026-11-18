"""Тесты для модуля формирования и экспорта отчетов."""

import json
import os
import tempfile
import unittest

from log_analyzer.exceptions import ReportExportError
from log_analyzer.models import LogStats
from log_analyzer.reporter import ReportGenerator, export_report, print_report


class TestReportGenerator(unittest.TestCase):
    """Набор тестов для проверки генератора отчетов."""

    def setUp(self) -> None:
        self.generator = ReportGenerator()
        self.stats = LogStats(
            total_lines=10,
            parsed_lines=10,
            failed_lines=0,
            levels={"INFO": 6, "WARNING": 2, "ERROR": 2},
            level_percentages={"INFO": 60.0, "WARNING": 20.0, "ERROR": 20.0},
            errors=["DB timeout", "Disk full"],
            top_errors=[("DB timeout", 1), ("Disk full", 1)],
            top_warnings=[("High memory", 2)],
            first_timestamp="2026-10-15 10:00:00",
            last_timestamp="2026-10-15 10:30:00",
        )

    def test_terminal_report(self) -> None:
        text = self.generator.to_terminal(self.stats)
        self.assertIn("ОТЧЕТ ПО АНАЛИЗУ ЛОГА", text)
        self.assertIn("Всего обработано записей:  10", text)
        self.assertIn("INFO", text)
        self.assertIn("DB timeout", text)
        self.assertIn("High memory", text)

    def test_json_report(self) -> None:
        json_str = self.generator.to_json(self.stats)
        data = json.loads(json_str)
        self.assertEqual(data["total_lines"], 10)
        self.assertEqual(data["levels"]["INFO"], 6)
        self.assertEqual(data["errors_count"], 2)
        self.assertEqual(data["time_range"]["start"], "2026-10-15 10:00:00")

    def test_csv_report(self) -> None:
        csv_str = self.generator.to_csv(self.stats)
        self.assertIn("Категория,Параметр,Значение", csv_str)
        self.assertIn("Всего строк,10", csv_str)
        self.assertIn("Уровень,INFO,6 (60.0%)", csv_str)

    def test_markdown_report(self) -> None:
        md_str = self.generator.to_markdown(self.stats)
        self.assertIn("# Отчет по анализу лог-файла", md_str)
        self.assertIn("| **INFO** | 6 | 60.0% |", md_str)
        self.assertIn("| 1 | DB timeout | 1 |", md_str)

    def test_export_to_files(self) -> None:
        formats = ["txt", "json", "csv", "md"]
        with tempfile.TemporaryDirectory() as tmpdir:
            for fmt in formats:
                out_path = os.path.join(tmpdir, f"report.{fmt}")
                self.generator.export(self.stats, out_path, format_type=fmt)
                self.assertTrue(os.path.exists(out_path))
                self.assertGreater(os.path.getsize(out_path), 0)

    def test_invalid_export_format(self) -> None:
        with self.assertRaises(ReportExportError):
            self.generator.export(self.stats, "out.xyz", format_type="xyz")


if __name__ == "__main__":
    unittest.main()
