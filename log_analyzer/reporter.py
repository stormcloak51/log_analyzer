"""Модуль генерации и экспорта отчетов по анализу логов.

Поддерживает различные форматы представления:
- Консольный вывод (терминал с разделителями)
- Текстовый файл (.txt)
- Структурированный JSON (.json)
- Табличный формат CSV (.csv)
- Документ Markdown (.md)
"""

import csv
import io
import json
import os
from typing import Any, Union

from log_analyzer.exceptions import ReportExportError
from log_analyzer.models import LogStats


class ReportGenerator:
    """Генератор отчетов по аналитике лог-файлов."""

    @staticmethod
    def _normalize_stats(stats: Union[LogStats, dict[str, Any]]) -> LogStats:
        """Приводит входные данные к объекту LogStats."""
        if isinstance(stats, LogStats):
            return stats
        # Если передан обычный словарь
        levels = stats.get("levels", {})
        total = stats.get("total_lines", 0)
        errors = stats.get("errors", [])
        percentages = {}
        if total > 0:
            for lvl, cnt in levels.items():
                percentages[lvl] = round((cnt / total) * 100.0, 2)
        return LogStats(
            total_lines=total,
            parsed_lines=total,
            failed_lines=0,
            levels=levels,
            level_percentages=percentages,
            errors=errors,
            top_errors=[(msg, errors.count(msg)) for msg in set(errors)][:5],
        )

    def to_terminal(self, stats: Union[LogStats, dict[str, Any]]) -> str:
        """Формирует текстовое представление отчета для вывода в консоль."""
        s = self._normalize_stats(stats)
        lines = [
            "=" * 50,
            "              ОТЧЕТ ПО АНАЛИЗУ ЛОГА               ",
            "=" * 50,
            f"Всего обработано записей:  {s.total_lines}",
            f"Успешно распознано строк:  {s.parsed_lines}",
        ]
        if s.failed_lines > 0:
            lines.append(f"Пропущено некорректных:   {s.failed_lines}")

        if s.first_timestamp and s.last_timestamp:
            lines.append(f"Временной интервал:        {s.first_timestamp} — {s.last_timestamp}")

        lines.append("\n" + "-" * 50)
        lines.append("РАСПРЕДЕЛЕНИЕ ПО УРОВНЯМ ЛОГИРОВАНИЯ:")
        lines.append("-" * 50)
        if s.levels:
            for level, count in sorted(s.levels.items()):
                pct = s.level_percentages.get(level, 0.0)
                lines.append(f"  • {level:<10}: {count:>5} ({pct:>5.1f}%)")
        else:
            lines.append("  (Записей не обнаружено)")

        if s.top_warnings:
            lines.append("\n" + "-" * 50)
            lines.append("ТОП ПРЕДУПРЕЖДЕНИЙ (WARNING):")
            lines.append("-" * 50)
            for idx, (warn, cnt) in enumerate(s.top_warnings, start=1):
                lines.append(f"  {idx}. [{cnt} раз(а)] {warn}")

        if s.top_errors:
            lines.append("\n" + "-" * 50)
            lines.append("ТОП КРИТИЧЕСКИХ ОШИБОК (ERROR):")
            lines.append("-" * 50)
            for idx, (err, cnt) in enumerate(s.top_errors, start=1):
                lines.append(f"  {idx}. [{cnt} раз(а)] {err}")
        elif s.errors:
            lines.append("\n" + "-" * 50)
            lines.append("СПИСОК ОБНАРУЖЕННЫХ ОШИБОК:")
            lines.append("-" * 50)
            for idx, err in enumerate(s.errors[:10], start=1):
                lines.append(f"  {idx}. {err}")
            if len(s.errors) > 10:
                lines.append(f"  ... и еще {len(s.errors) - 10} ошибок.")
        else:
            lines.append("\nОшибок в исследуемом логе не обнаружено.")

        lines.append("=" * 50)
        return "\n".join(lines)

    def to_json(self, stats: Union[LogStats, dict[str, Any]], indent: int = 2) -> str:
        """Сериализует статистику в формат JSON."""
        s = self._normalize_stats(stats)
        return json.dumps(s.to_dict(), ensure_ascii=False, indent=indent)

    def to_csv(self, stats: Union[LogStats, dict[str, Any]]) -> str:
        """Формирует отчет в формате CSV."""
        s = self._normalize_stats(stats)
        output = io.StringIO()
        writer = csv.writer(output, lineterminator="\n")

        writer.writerow(["Категория", "Параметр", "Значение"])
        writer.writerow(["Общие", "Всего строк", s.total_lines])
        writer.writerow(["Общие", "Распознано строк", s.parsed_lines])
        writer.writerow(["Общие", "Ошибочных строк", s.failed_lines])
        writer.writerow(["Общие", "Начало периода", s.first_timestamp or ""])
        writer.writerow(["Общие", "Конец периода", s.last_timestamp or ""])

        for level, count in s.levels.items():
            pct = s.level_percentages.get(level, 0.0)
            writer.writerow(["Уровень", level, f"{count} ({pct}%)"])

        for err, cnt in s.top_errors:
            writer.writerow(["Топ-ошибка", err, cnt])

        for warn, cnt in s.top_warnings:
            writer.writerow(["Топ-предупреждение", warn, cnt])

        return output.getvalue()

    def to_markdown(self, stats: Union[LogStats, dict[str, Any]]) -> str:
        """Формирует отчет в формате разметки Markdown."""
        s = self._normalize_stats(stats)
        lines = [
            "# Отчет по анализу лог-файла",
            "",
            "## Общая статистика",
            "",
            f"- **Всего строк**: {s.total_lines}",
            f"- **Успешно обработано**: {s.parsed_lines}",
            f"- **Пропущено**: {s.failed_lines}",
        ]
        if s.first_timestamp and s.last_timestamp:
            lines.append(f"- **Период**: `{s.first_timestamp}` — `{s.last_timestamp}`")

        lines.extend([
            "",
            "## Распределение по уровням логирования",
            "",
            "| Уровень | Количество | Доля (%) |",
            "| :--- | :---: | :---: |",
        ])
        for level, count in sorted(s.levels.items()):
            pct = s.level_percentages.get(level, 0.0)
            lines.append(f"| **{level}** | {count} | {pct:.1f}% |")

        if s.top_errors:
            lines.extend([
                "",
                "## Топ обнаруженных ошибок",
                "",
                "| № | Текст ошибки | Частота |",
                "| :-: | :--- | :-: |",
            ])
            for idx, (err, cnt) in enumerate(s.top_errors, start=1):
                safe_err = err.replace("|", "\\|")
                lines.append(f"| {idx} | {safe_err} | {cnt} |")

        if s.top_warnings:
            lines.extend([
                "",
                "## Топ предупреждений",
                "",
                "| № | Текст предупреждения | Частота |",
                "| :-: | :--- | :-: |",
            ])
            for idx, (warn, cnt) in enumerate(s.top_warnings, start=1):
                safe_warn = warn.replace("|", "\\|")
                lines.append(f"| {idx} | {safe_warn} | {cnt} |")

        return "\n".join(lines)

    def export(
        self,
        stats: Union[LogStats, dict[str, Any]],
        file_path: str,
        format_type: str = "txt",
    ) -> None:
        """Экспортирует отчет в файл заданного формата.

        Args:
            stats: Статистика анализа.
            file_path: Путь к целевому файлу.
            format_type: Формат ('txt', 'json', 'csv', 'md').

        Raises:
            ReportExportError: При неподдерживаемом формате или ошибке записи.
        """
        fmt = format_type.lower().strip()
        if fmt in {"txt", "text"}:
            content = self.to_terminal(stats)
        elif fmt == "json":
            content = self.to_json(stats)
        elif fmt == "csv":
            content = self.to_csv(stats)
        elif fmt in {"md", "markdown"}:
            content = self.to_markdown(stats)
        else:
            raise ReportExportError(
                f"Неподдерживаемый формат отчета: '{format_type}'. "
                f"Допустимые форматы: txt, json, csv, md"
            )

        try:
            target_dir = os.path.dirname(file_path)
            if target_dir:
                os.makedirs(target_dir, exist_ok=True)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
        except OSError as exc:
            raise ReportExportError(f"Не удалось записать отчет в {file_path}: {exc}") from exc


def print_report(stats: Union[LogStats, dict[str, Any]]) -> None:
    """Функция обратной совместимости для вывода отчета в консоль."""
    generator = ReportGenerator()
    print(generator.to_terminal(stats))


def export_report(
    stats: Union[LogStats, dict[str, Any]],
    file_path: str,
    format_type: str = "txt",
) -> None:
    """Экспортирует отчет в файл."""
    generator = ReportGenerator()
    generator.export(stats, file_path=file_path, format_type=format_type)
