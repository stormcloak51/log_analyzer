"""Пакет log_analyzer — консольный инструмент для анализа лог-файлов.

Предоставляет модули для парсинга, фильтрации, вычисления статистики
и экспорта отчетов в различных форматах.
"""

from log_analyzer.exceptions import (
    FilterValidationError,
    LogAnalyzerError,
    LogFileNotFoundError,
    LogFileReadError,
    LogParseError,
    ReportExportError,
)
from log_analyzer.filters import LogFilter
from log_analyzer.models import LogEntry, LogStats
from log_analyzer.parser import LogParser, parse_log_file
from log_analyzer.reporter import ReportGenerator, export_report, print_report
from log_analyzer.stats import StatsCalculator, calculate_stats

__all__ = [
    "LogEntry",
    "LogStats",
    "LogParser",
    "parse_log_file",
    "LogFilter",
    "StatsCalculator",
    "calculate_stats",
    "ReportGenerator",
    "print_report",
    "export_report",
    "LogAnalyzerError",
    "LogFileNotFoundError",
    "LogFileReadError",
    "LogParseError",
    "FilterValidationError",
    "ReportExportError",
]
