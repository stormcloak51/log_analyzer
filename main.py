"""Главная точка входа для консольного анализатора лог-файлов.

Поддерживает работу как в режиме командной строки (CLI) с флагами и аргументами,
так и в интерактивном консольном меню.
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime

from log_analyzer.exceptions import (
    FilterValidationError,
    LogAnalyzerError,
    LogFileNotFoundError,
    LogFileReadError,
    ReportExportError,
)
from log_analyzer.filters import LogFilter
from log_analyzer.models import LogEntry
from log_analyzer.parser import LogParser
from log_analyzer.reporter import ReportGenerator
from log_analyzer.stats import StatsCalculator

logger = logging.getLogger("log_analyzer")


def parse_date_arg(date_str: str | None) -> datetime | None:
    """Преобразует строку в объект datetime с поддержкой нескольких форматов."""
    if not date_str:
        return None
    date_str = date_str.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    raise FilterValidationError(
        f"Неверный формат даты '{date_str}'. Используйте 'YYYY-MM-DD' или 'YYYY-MM-DD HH:MM:SS'."
    )


def run_interactive_mode() -> None:
    """Запускает интерактивное меню пользователя в консоли."""
    print("=" * 60)
    print("          ИНТЕРАКТИВНЫЙ АНАЛИЗАТОР ЛОГ-ФАЙЛОВ          ")
    print("=" * 60)

    current_file: str | None = None
    all_entries: list[LogEntry] = []
    filtered_entries: list[LogEntry] = []
    active_filter: LogFilter | None = None
    parser = LogParser()
    stats_calc = StatsCalculator()
    reporter = ReportGenerator()

    while True:
        print("\n--- ГЛАВНОЕ МЕНЮ ---")
        if current_file:
            print(
                f"Текущий файл: {current_file} (Загружено записей: {len(all_entries)}, отобрано: {len(filtered_entries)})"
            )
        else:
            print("Файл логов еще не выбран.")

        print("1. Загрузить файл логов")
        print("2. Вывести сводный отчет в консоль")
        print("3. Настроить фильтр (по уровню / дате / ключевому слову)")
        print("4. Просмотреть список ошибок")
        print("5. Экспортировать отчет в файл (TXT, JSON, CSV, MD)")
        print("6. Сбросить фильтры")
        print("0. Выход из программы")

        choice = input("\nВыберите действие (0-6): ").strip()

        if choice == "0":
            print("Завершение работы. До свидания!")
            break

        elif choice == "1":
            path = input("Введите путь к файлу логов: ").strip()
            if not path:
                print("Путь не может быть пустым.")
                continue
            try:
                all_entries = parser.parse_file(path)
                current_file = path
                active_filter = None
                filtered_entries = list(all_entries)
                print(f"Успешно загружено и распознано {len(all_entries)} записей.")
            except (LogFileNotFoundError, LogFileReadError) as err:
                print(f"Ошибка: {err}")

        elif choice == "2":
            if not current_file:
                print("Сначала загрузите файл логов (пункт 1).")
                continue
            stats = stats_calc.calculate(filtered_entries)
            print(reporter.to_terminal(stats))

        elif choice == "3":
            if not current_file:
                print("Сначала загрузите файл логов (пункт 1).")
                continue
            lvl_input = input(
                "Уровни логирования через запятую (например, ERROR, WARNING) или Enter: "
            ).strip()
            levels = [
                lvl.strip() for lvl in lvl_input.split(",") if lvl.strip()
            ] or None

            start_str = input(
                "Начальная дата (YYYY-MM-DD [HH:MM:SS]) или Enter: "
            ).strip()
            end_str = input("Конечная дата (YYYY-MM-DD [HH:MM:SS]) или Enter: ").strip()
            kw = input("Ключевое слово в сообщении или Enter: ").strip() or None

            try:
                start_dt = parse_date_arg(start_str) if start_str else None
                end_dt = parse_date_arg(end_str) if end_str else None
                active_filter = LogFilter(
                    levels=levels, start_date=start_dt, end_date=end_dt, keyword=kw
                )
                filtered_entries = active_filter.filter_list(all_entries)
                print(
                    f"Фильтр применен! Отобрано {len(filtered_entries)} из {len(all_entries)} записей."
                )
            except FilterValidationError as err:
                print(f"Ошибка параметров фильтрации: {err}")

        elif choice == "4":
            if not current_file:
                print("Сначала загрузите файл логов (пункт 1).")
                continue
            stats = stats_calc.calculate(filtered_entries)
            if not stats.errors:
                print("Ошибок не обнаружено.")
            else:
                print(f"\nВсего обнаружено ошибок: {len(stats.errors)}")
                for idx, err in enumerate(stats.errors[:20], start=1):
                    print(f"  {idx}. {err}")
                if len(stats.errors) > 20:
                    print(f"  ... и еще {len(stats.errors) - 20} ошибок.")

        elif choice == "5":
            if not current_file:
                print("Сначала загрузите файл логов (пункт 1).")
                continue
            out_path = input(
                "Введите путь для сохранения отчета (например, report.json): "
            ).strip()
            if not out_path:
                print("Путь не указан.")
                continue
            fmt = (
                input("Формат отчета (txt, json, csv, md) [по умолчанию: txt]: ")
                .strip()
                .lower()
                or "txt"
            )
            stats = stats_calc.calculate(filtered_entries)
            try:
                reporter.export(stats, out_path, format_type=fmt)
                print(f"Отчет успешно сохранен в файл: {out_path}")
            except ReportExportError as err:
                print(f"Ошибка сохранения: {err}")

        elif choice == "6":
            if not current_file:
                print("Сначала загрузите файл логов.")
                continue
            active_filter = None
            filtered_entries = list(all_entries)
            print(
                f"Фильтры сброшены. Отображаются все {len(filtered_entries)} записей."
            )

        else:
            print("Неверный ввод. Пожалуйста, выберите номер от 0 до 6.")


def create_cli_parser() -> argparse.ArgumentParser:
    """Создает и настраивает парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="log_analyzer",
        description="CLI утилита для анализа, фильтрации и формирования отчетов по лог-файлам.",
    )
    parser.add_argument(
        "logfile",
        nargs="?",
        default=None,
        help="Путь к исследуемому файлу логов.",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Путь для сохранения сформированного отчета в файл.",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=["txt", "json", "csv", "md"],
        default="txt",
        help="Формат сохраняемого отчета (по умолчанию: txt).",
    )
    parser.add_argument(
        "-l",
        "--level",
        help="Фильтрация по уровням логирования через запятую (например: ERROR,WARNING).",
    )
    parser.add_argument(
        "--start-date",
        help="Начальная дата/время фильтрации (формат: YYYY-MM-DD или 'YYYY-MM-DD HH:MM:SS').",
    )
    parser.add_argument(
        "--end-date",
        help="Конечная дата/время фильтрации (формат: YYYY-MM-DD или 'YYYY-MM-DD HH:MM:SS').",
    )
    parser.add_argument(
        "-k",
        "--keyword",
        help="Фильтрация записей по ключевому слову в тексте сообщения.",
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Запустить программу в интерактивном диалоговом меню.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Включить подробный вывод отладочных сообщений.",
    )
    return parser


def main() -> None:
    """Основная функция выполнения приложения."""
    parser = create_cli_parser()
    args = parser.parse_args()

    # Настройка логирования
    log_level = logging.DEBUG if args.verbose else logging.WARNING
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    if args.interactive or (args.logfile is None and sys.stdin.isatty()):
        run_interactive_mode()
        return

    if not args.logfile:
        parser.print_help()
        sys.exit(1)

    try:
        log_parser = LogParser()
        entries = log_parser.parse_file(args.logfile)

        # Применение фильтров, если они заданы
        levels = [lvl.strip() for lvl in args.level.split(",")] if args.level else None
        start_dt = parse_date_arg(args.start_date)
        end_dt = parse_date_arg(args.end_date)

        if levels or start_dt or end_dt or args.keyword:
            log_filter = LogFilter(
                levels=levels,
                start_date=start_dt,
                end_date=end_dt,
                keyword=args.keyword,
            )
            entries = log_filter.filter_list(entries)

        stats_calculator = StatsCalculator()
        stats = stats_calculator.calculate(entries)

        reporter = ReportGenerator()

        if args.output:
            reporter.export(stats, file_path=args.output, format_type=args.format)
            print(f"Отчет успешно сохранен в файл: {args.output}")
        else:
            print(reporter.to_terminal(stats))

    except LogAnalyzerError as err:
        logger.error("Ошибка при выполнении: %s", err)
        print(f"Ошибка: {err}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nОперация прервана пользователем.", file=sys.stderr)
        sys.exit(130)
    except Exception as exc:
        logger.exception("Непредвиденная критическая ошибка")
        print(f"Критическая ошибка: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
