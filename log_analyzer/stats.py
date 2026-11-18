"""Модуль вычисления статистических показателей по записям лога.

Выполняет подсчет общего числа записей, распределение по уровням логирования,
расчет процентных соотношений, выявление наиболее частых ошибок и предупреждений,
а также определение временных рамок исследуемого периода.
"""

from collections import Counter
from typing import Any, Iterable, List, Tuple, Union

from log_analyzer.models import LogEntry, LogStats


class StatsCalculator:
    """Класс для агрегации и вычисления аналитических метрик лог-файла."""

    def __init__(self, top_limit: int = 5) -> None:
        """Инициализирует калькулятор статистики.

        Args:
            top_limit: Максимальное количество элементов в топе частых ошибок и предупреждений.
        """
        self.top_limit = top_limit

    def calculate(self, entries: Iterable[Union[LogEntry, dict[str, Any]]]) -> LogStats:
        """Вычисляет сводную статистику по переданным записям лога.

        Поддерживает как объекты LogEntry, так и стандартные словари (dict).

        Args:
            entries: Итерируемый набор записей лога.

        Returns:
            Экземпляр LogStats с рассчитанными метриками.
        """
        levels_counter: Counter[str] = Counter()
        error_messages: List[str] = []
        warning_messages: List[str] = []
        timestamps: List[str] = []

        total_count = 0
        parsed_count = 0

        for item in entries:
            total_count += 1

            if isinstance(item, LogEntry):
                level = item.level.upper()
                msg = item.message
                ts_str = item.timestamp_str
            elif isinstance(item, dict):
                level = str(item.get("level", "UNKNOWN")).upper()
                msg = str(item.get("message", ""))
                ts_str = str(item.get("timestamp", ""))
            else:
                continue

            parsed_count += 1
            levels_counter[level] += 1

            if level in {"ERROR", "CRITICAL"}:
                if msg:
                    error_messages.append(msg)
            elif level in {"WARNING", "WARN"}:
                if msg:
                    warning_messages.append(msg)

            if ts_str:
                timestamps.append(ts_str)

        # Расчет процентов
        percentages: dict[str, float] = {}
        if parsed_count > 0:
            for lvl, count in levels_counter.items():
                percentages[lvl] = round((count / parsed_count) * 100.0, 2)

        # Вычисление наиболее частых сообщений
        top_errs: List[Tuple[str, int]] = Counter(error_messages).most_common(self.top_limit)
        top_warns: List[Tuple[str, int]] = Counter(warning_messages).most_common(self.top_limit)

        first_ts = timestamps[0] if timestamps else None
        last_ts = timestamps[-1] if timestamps else None

        return LogStats(
            total_lines=total_count,
            parsed_lines=parsed_count,
            failed_lines=total_count - parsed_count,
            levels=dict(levels_counter),
            level_percentages=percentages,
            errors=error_messages,
            top_errors=top_errs,
            top_warnings=top_warns,
            first_timestamp=first_ts,
            last_timestamp=last_ts,
        )


def calculate_stats(
    log_entries: Iterable[Union[LogEntry, dict[str, Any]]],
    top_limit: int = 5,
) -> LogStats:
    """Функция обратной совместимости для расчета статистики по записям лога.

    Args:
        log_entries: Записи лога (LogEntry или dict).
        top_limit: Ограничение количества в списках топ-ошибок.

    Returns:
        Экземпляр LogStats, совместимый с обращениями по ключам словаря.
    """
    calculator = StatsCalculator(top_limit=top_limit)
    return calculator.calculate(log_entries)
