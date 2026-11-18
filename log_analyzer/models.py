"""Модели данных для анализатора лог-файлов.

Содержит структуры данных (dataclass), представляющие отдельные записи лога
и агрегированную статистику.
"""

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class LogEntry:
    """Представление отдельной структурированной записи лог-файла.

    Атрибуты:
        timestamp: Дата и время события (если удалось распознать).
        level: Уровень логирования (например: INFO, WARNING, ERROR, DEBUG).
        message: Текстовое сообщение лога.
        raw_line: Исходная строка из файла без изменений.
        line_number: Номер строки в файле (начиная с 1).
    """

    timestamp: Optional[datetime]
    level: str
    message: str
    raw_line: str
    line_number: int

    @property
    def timestamp_str(self) -> str:
        """Возвращает строковое представление временной метки."""
        if self.timestamp:
            return self.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        return ""

    def is_error(self) -> bool:
        """Проверяет, является ли запись ошибкой (ERROR или CRITICAL)."""
        return self.level.upper() in {"ERROR", "CRITICAL"}

    def is_warning(self) -> bool:
        """Проверяет, является ли запись предупреждением (WARNING или WARN)."""
        return self.level.upper() in {"WARNING", "WARN"}

    def to_dict(self) -> dict[str, Any]:
        """Преобразует запись лога в словарь."""
        return {
            "line_number": self.line_number,
            "timestamp": self.timestamp_str,
            "level": self.level,
            "message": self.message,
            "raw_line": self.raw_line,
        }


@dataclass
class LogStats:
    """Агрегированная статистика по результатам анализа лог-файла.

    Атрибуты:
        total_lines: Общее количество обработанных строк в файле.
        parsed_lines: Количество успешно распознанных строк.
        failed_lines: Количество строк, не подошедших под формат лога.
        levels: Словарь с количеством записей по каждому уровню логирования.
        level_percentages: Словарь с процентной долей каждого уровня.
        errors: Полный список текстов обнаруженных ошибок.
        top_errors: Список наиболее частых ошибок в формате (текст, частота).
        top_warnings: Список наиболее частых предупреждений (текст, частота).
        first_timestamp: Временная метка первой распознанной записи.
        last_timestamp: Временная метка последней распознанной записи.
    """

    total_lines: int = 0
    parsed_lines: int = 0
    failed_lines: int = 0
    levels: dict[str, int] = field(default_factory=dict)
    level_percentages: dict[str, float] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    top_errors: list[tuple[str, int]] = field(default_factory=list)
    top_warnings: list[tuple[str, int]] = field(default_factory=list)
    first_timestamp: Optional[str] = None
    last_timestamp: Optional[str] = None

    def __contains__(self, key: Any) -> bool:
        """Проверяет наличие поля по имени."""
        return isinstance(key, str) and hasattr(self, key)

    def __getitem__(self, key: str) -> Any:
        """Обеспечивает доступ по ключу словаря для обратной совместимости."""
        if isinstance(key, str) and hasattr(self, key):
            return getattr(self, key)
        raise KeyError(key)

    def get(self, key: str, default: Any = None) -> Any:
        """Безопасный доступ по ключу со значением по умолчанию."""
        return getattr(self, key, default)

    def to_dict(self) -> dict[str, Any]:
        """Преобразует статистику в словарь, сериализуемый в JSON."""
        return {
            "total_lines": self.total_lines,
            "parsed_lines": self.parsed_lines,
            "failed_lines": self.failed_lines,
            "levels": self.levels,
            "level_percentages": {
                k: round(v, 2) for k, v in self.level_percentages.items()
            },
            "errors_count": len(self.errors),
            "top_errors": [
                {"message": msg, "count": cnt} for msg, cnt in self.top_errors
            ],
            "top_warnings": [
                {"message": msg, "count": cnt} for msg, cnt in self.top_warnings
            ],
            "time_range": {
                "start": self.first_timestamp,
                "end": self.last_timestamp,
            },
        }
