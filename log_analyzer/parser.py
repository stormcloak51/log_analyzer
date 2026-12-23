"""Модуль синтаксического анализа (парсинга) лог-файлов.

Осуществляет потоковое чтение и разбор строк лога с помощью регулярных выражений,
создание объектов LogEntry и обработку ошибок ввода-вывода.
"""

from __future__ import annotations

import logging
import os
import re
from collections.abc import Iterator
from datetime import datetime
from re import Pattern

from log_analyzer.exceptions import (
    LogFileNotFoundError,
    LogFileReadError,
)
from log_analyzer.models import LogEntry

logger = logging.getLogger(__name__)

# Регулярное выражение для разбора стандартного формата лога:
# YYYY-MM-DD HH:MM:SS [LEVEL] Message
DEFAULT_LOG_PATTERN = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:\.\d+)?)\s+"
    r"\[(?P<level>[A-Za-z]+)\]\s+"
    r"(?P<message>.*)$"
)

# Альтернативный формат: LEVEL: YYYY-MM-DD HH:MM:SS - Message
ALT_LOG_PATTERN = re.compile(
    r"^\[?(?P<level>[A-Za-z]+)\]?[:\s]+"
    r"(?P<timestamp>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:\.\d+)?)\s*[-:]?\s*"
    r"(?P<message>.*)$"
)


class LogParser:
    """Класс для разбора лог-файлов и текстовых потоков логов."""

    def __init__(self, pattern: Pattern[str] | None = None) -> None:
        """Инициализирует парсер логов.

        Args:
            pattern: Пользовательский скомпилированный regex шаблон (необязательно).
        """
        self.pattern = pattern or DEFAULT_LOG_PATTERN

    def parse_line(self, line: str, line_number: int = 0) -> LogEntry | None:
        """Разбирает одну строку лога.

        Args:
            line: Строка для анализа.
            line_number: Номер строки в файле.

        Returns:
            Экземпляр LogEntry или None, если строка не соответствует шаблону.
        """
        stripped_line = line.strip()
        if not stripped_line:
            return None

        match = self.pattern.match(stripped_line)
        if not match:
            # Пробуем альтернативный шаблон
            match = ALT_LOG_PATTERN.match(stripped_line)

        if not match:
            logger.debug(
                "Строка %d не соответствует шаблону: %s", line_number, stripped_line
            )
            return None

        groups = match.groupdict()
        raw_ts = groups.get("timestamp")
        raw_level = groups.get("level", "UNKNOWN").upper()
        raw_message = groups.get("message", "").strip()

        parsed_ts: datetime | None = None
        if raw_ts:
            clean_ts = raw_ts.replace("T", " ")
            if "." in clean_ts:
                clean_ts = clean_ts.split(".")[0]
            try:
                parsed_ts = datetime.strptime(clean_ts, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                logger.debug(
                    "Не удалось разобрать дату '%s' в строке %d", raw_ts, line_number
                )

        return LogEntry(
            timestamp=parsed_ts,
            level=raw_level,
            message=raw_message,
            raw_line=stripped_line,
            line_number=line_number,
        )

    def stream_file(self, file_path: str) -> Iterator[LogEntry]:
        """Потоково читает файл лога, возвращая генератор объектов LogEntry.

        Обеспечивает минимальное потребление оперативной памяти при работе с большими файлами.

        Args:
            file_path: Путь к файлу логов.

        Yields:
            LogEntry для каждой успешно распознанной строки.

        Raises:
            LogFileNotFoundError: Если файл не найден.
            LogFileReadError: При ошибке прав доступа или повреждении файла.
        """
        if not os.path.exists(file_path):
            raise LogFileNotFoundError(f"Файл логов не найден: {file_path}")

        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                for line_idx, line in enumerate(f, start=1):
                    entry = self.parse_line(line, line_number=line_idx)
                    if entry is not None:
                        yield entry
        except OSError as exc:
            raise LogFileReadError(
                f"Ошибка при чтении файла {file_path}: {exc}"
            ) from exc

    def parse_file(self, file_path: str) -> list[LogEntry]:
        """Считывает и парсит весь файл логов в список объектов LogEntry.

        Args:
            file_path: Путь к файлу логов.

        Returns:
            Список успешно распознанных объектов LogEntry.
        """
        return list(self.stream_file(file_path))


def parse_log_file(file_path: str) -> list[LogEntry]:
    """Функция обратной совместимости для разбора лог-файла.

    Args:
        file_path: Путь к файлу лога.

    Returns:
        Список объектов LogEntry.
    """
    parser = LogParser()
    return parser.parse_file(file_path)
