from __future__ import annotations

import json
import time
from abc import ABC, abstractmethod
from functools import wraps
from typing import Callable, Protocol, TypeVar


# Декоратор для измерения времени выполнения методов export.
F = TypeVar("F", bound=Callable[..., str])


def log_calls(method: F) -> F:
    """Печатает начало вызова метода и время его выполнения."""

    @wraps(method)
    def wrapper(self: object, *args: object, **kwargs: object) -> str:
        class_name = type(self).__name__
        print(f"{class_name}.{method.__name__} начинается")
        start_time = time.perf_counter()

        try:
            return method(self, *args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start_time
            print(
                f"{class_name}.{method.__name__} завершён "
                f"за {elapsed:.6f} сек."
            )

    return wrapper  # type: ignore[return-value]


class Report:
    """Хранит заголовок, колонки и строки отчёта."""

    __slots__ = ("title", "columns", "_rows")

    def __init__(self, title: str, columns: list[str]) -> None:
        self.title: str = title
        self.columns: list[str] = list(columns)
        self._rows: list[dict[str, str]] = []

    def add_row(self, row: dict[str, str]) -> None:
        if set(row.keys()) != set(self.columns):
            raise ValueError(
                "Ключи строки должны в точности совпадать с колонками отчёта."
            )

        # Формируем словарь в порядке колонок и приводим значения к str.
        converted_row: dict[str, str] = {
            column: str(row[column]) for column in self.columns
        }
        self._rows.append(converted_row)

    def rows(self) -> list[dict[str, str]]:
        return self._rows

    @property
    def rows_count(self) -> int:
        return len(self._rows)

    def __str__(self) -> str:
        columns_text = ", ".join(self.columns)
        row_word = "строка" if self.rows_count == 1 else "строк"
        return (
            f"Отчёт '{self.title}' "
            f"({self.rows_count} {row_word}, колонки: {columns_text})"
        )

    def __repr__(self) -> str:
        return f"Report(title={self.title!r}, columns={self.columns!r})"


class IReportExporter(ABC):
    """Абстрактный интерфейс экспортёра отчёта."""

    __slots__ = ()

    @abstractmethod
    def export(self, report: Report) -> str:
        """Преобразует отчёт в строку определённого формата."""
        raise NotImplementedError


class JsonExporter(IReportExporter):
    __slots__ = ()

    @log_calls
    def export(self, report: Report) -> str:
        data: dict[str, object] = {
            "title": report.title,
            "columns": report.columns,
            "rows": report.rows(),
        }
        return json.dumps(data, ensure_ascii=False, indent=2)


class CsvExporter(IReportExporter):
    __slots__ = ()

    @log_calls
    def export(self, report: Report) -> str:
        lines: list[str] = [";".join(report.columns)]

        for row in report.rows():
            lines.append(";".join(row[column] for column in report.columns))

        return "\n".join(lines)


class MarkdownExporter(IReportExporter):
    __slots__ = ()

    @log_calls
    def export(self, report: Report) -> str:
        header = "| " + " | ".join(report.columns) + " |"
        separator = "| " + " | ".join(
            "---" for _ in report.columns
        ) + " |"

        lines: list[str] = [header, separator]

        for row in report.rows():
            line = "| " + " | ".join(
                row[column] for column in report.columns
            ) + " |"
            lines.append(line)

        return "\n".join(lines)


class Saver(Protocol):
    """Структурный протокол объекта, умеющего сохранять строки."""

    def save(self, path: str, content: str) -> None:
        ...


class FileSaver:
    __slots__ = ()

    def save(self, path: str, content: str) -> None:
        with open(path, "w", encoding="utf-8") as file:
            file.write(content)


class ConsoleSaver:
    __slots__ = ()

    def save(self, path: str, content: str) -> None:
        # Параметр path по условию не используется.
        print(content)


class MemorySaver:
    __slots__ = ("storage",)

    def __init__(self) -> None:
        self.storage: dict[str, str] = {}

    def save(self, path: str, content: str) -> None:
        self.storage[path] = content


class ReportPipeline:
    """Связывает экспортёр и сохранялку, не зная их конкретных типов."""

    __slots__ = ("_exporter", "_saver")

    def __init__(
        self,
        exporter: IReportExporter,
        saver: Saver,
    ) -> None:
        self._exporter: IReportExporter = exporter
        self._saver: Saver = saver

    def run(self, report: Report, path: str) -> None:
        content = self._exporter.export(report)
        self._saver.save(path, content)


def main() -> None:
    # 1. Создаём отчёт и добавляем пять строк.
    report = Report("Продажи", ["date", "product", "amount"])

    report.add_row({"date": "2026-11-20", "product": "Ноутбук", "amount": 75000})
    report.add_row({"date": "2026-11-21", "product": "Мышь", "amount": 2500})
    report.add_row({"date": "2026-11-22", "product": "Клавиатура", "amount": 4500})
    report.add_row({"date": "2026-11-23", "product": "Монитор", "amount": 32000})
    report.add_row({"date": "2026-11-24", "product": "Наушники", "amount": 6000})

    print("ИНФОРМАЦИЯ ОБ ОТЧЁТЕ")
    print(report)
    print(repr(report))
    print(f"Количество строк: {report.rows_count}")

    # 2. Экспортируем и сохраняем каждый формат тремя способами.
    exporters: list[tuple[str, IReportExporter, str]] = [
        ("JSON", JsonExporter(), "report.json"),
        ("CSV", CsvExporter(), "report.csv"),
        ("Markdown", MarkdownExporter(), "report.md"),
    ]

    file_saver = FileSaver()
    console_saver = ConsoleSaver()
    memory_saver = MemorySaver()

    savers: list[tuple[str, Saver]] = [
        ("FileSaver", file_saver),
        ("ConsoleSaver", console_saver),
        ("MemorySaver", memory_saver),
    ]

    for format_name, exporter, filename in exporters:
        print(f"\n{'=' * 15} {format_name} {'=' * 15}")

        for saver_name, saver in savers:
            print(f"\nСохранение через {saver_name}:")

            # Для каждого сочетания экспортёра и сохранялки используем pipeline.
            pipeline = ReportPipeline(exporter, saver)
            pipeline.run(report, filename)

    # 3. Проверяем, что MemorySaver работает без наследования от Saver.
    print("\nПРОВЕРКА MEMORY SAVER")
    print("MemorySaver не наследуется от Saver.")
    print("Ключи хранилища:", list(memory_saver.storage.keys()))
    print("\nСодержимое memory_saver.storage['report.json']:")
    print(memory_saver.storage["report.json"])


if __name__ == "__main__":
    main()
