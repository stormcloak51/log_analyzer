"""Модуль фильтрации записей лог-файлов.

Предоставляет инструменты для фильтрации логов по уровню важности,
диапазону дат и времени, а также по ключевым словам или регулярным выражениям.
"""

from datetime import datetime
from typing import Iterable, Iterator, List, Optional, Set

from log_analyzer.exceptions import FilterValidationError
from log_analyzer.models import LogEntry


class LogFilter:
    """Класс для настройки и применения критериев фильтрации к записям лога."""

    def __init__(
        self,
        levels: Optional[Iterable[str]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        keyword: Optional[str] = None,
    ) -> None:
        """Инициализирует фильтр логов.

        Args:
            levels: Допустимые уровни логирования (например: ['ERROR', 'WARNING']).
            start_date: Начальная граница временного диапазона (включительно).
            end_date: Конечная граница временного диапазона (включительно).
            keyword: Подстрока для поиска в сообщении лога (регистронезависимо).

        Raises:
            FilterValidationError: Если начальная дата позже конечной.
        """
        if start_date and end_date and start_date > end_date:
            raise FilterValidationError(
                f"Начальная дата ({start_date}) не может быть позже конечной даты ({end_date})"
            )

        self.levels: Optional[Set[str]] = (
            {lvl.strip().upper() for lvl in levels} if levels else None
        )
        self.start_date = start_date
        self.end_date = end_date
        self.keyword = keyword.lower() if keyword else None

    def match(self, entry: LogEntry) -> bool:
        """Проверяет соответствие записи установленным критериям.

        Args:
            entry: Проверяемая запись лога.

        Returns:
            True, если запись удовлетворяет всем условиям фильтра, иначе False.
        """
        if self.levels and entry.level.upper() not in self.levels:
            return False

        if entry.timestamp:
            if self.start_date and entry.timestamp < self.start_date:
                return False
            if self.end_date and entry.timestamp > self.end_date:
                return False
        elif self.start_date or self.end_date:
            # Если дата в записи отсутствует, но задан фильтр по датам - пропускаем
            return False

        if self.keyword and self.keyword not in entry.message.lower():
            return False

        return True

    def filter(self, entries: Iterable[LogEntry]) -> Iterator[LogEntry]:
        """Применяет фильтр к итерируемой последовательности записей лога.

        Args:
            entries: Исходная последовательность объектов LogEntry.

        Yields:
            Записи, удовлетворяющие критериям фильтрации.
        """
        for entry in entries:
            if self.match(entry):
                yield entry

    def filter_list(self, entries: Iterable[LogEntry]) -> List[LogEntry]:
        """Возвращает отфильтрованные записи в виде списка."""
        return list(self.filter(entries))
