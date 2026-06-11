from __future__ import annotations

from io import StringIO
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "dataset.csv"
REPORT_PATH = BASE_DIR / "report.txt"
TECHNICAL_INDEX_COLUMNS = {"Unnamed: 0"}


def load_dataset(path: Path = DATASET_PATH) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"Файл {path.name} не найден. Поместите dataset.csv рядом с Python-файлами проекта."
        )
    return pd.read_csv(path)


try:
    df = load_dataset()
except FileNotFoundError as exc:
    if __name__ == "__main__":
        print(exc)
        raise SystemExit(1)
    raise


def is_technical_index(column: str, data: pd.DataFrame) -> bool:
    if column not in data.columns or column not in TECHNICAL_INDEX_COLUMNS:
        return False
    values = data[column].dropna()
    if values.empty:
        return False
    return values.is_monotonic_increasing and values.is_unique


def analytical_columns(data: pd.DataFrame) -> list[str]:
    return [col for col in data.columns if not is_technical_index(col, data)]


def numeric_columns(data: pd.DataFrame) -> list[str]:
    return [
        col
        for col in analytical_columns(data)
        if pd.api.types.is_numeric_dtype(data[col])
    ]


def categorical_columns(data: pd.DataFrame) -> list[str]:
    return [
        col
        for col in analytical_columns(data)
        if not pd.api.types.is_numeric_dtype(data[col])
    ]


def build_report(data: pd.DataFrame = df) -> str:
    buffer = StringIO()
    write = buffer.write

    rows, columns = data.shape
    numeric = numeric_columns(data)
    categorical = categorical_columns(data)
    technical = [col for col in data.columns if is_technical_index(col, data)]

    write("Первичный анализ датасета\n")
    write("=" * 30 + "\n\n")
    write(f"Файл данных: {DATASET_PATH.name}\n")
    write(f"Размер датасета: {rows} строк, {columns} колонок\n\n")

    write("Колонки датасета:\n")
    for col in data.columns:
        role = "технический индекс" if col in technical else "аналитический признак"
        write(f"- {col}: {role}\n")

    write("\nТипы данных:\n")
    for col, dtype in data.dtypes.items():
        write(f"- {col}: {dtype}\n")

    write("\nПропущенные значения:\n")
    for col, count in data.isna().sum().items():
        write(f"- {col}: {int(count)}\n")

    write("\nЧисловые колонки для анализа:\n")
    for col in numeric:
        write(f"- {col}\n")

    if numeric:
        write("\nСтатистика числовых колонок:\n")
        for col in numeric:
            series = data[col].dropna()
            write(f"\n{col}\n")
            write(f"  Среднее: {series.mean():.2f}\n")
            write(f"  Медиана: {series.median():.2f}\n")
            write(f"  Стандартное отклонение: {series.std():.2f}\n")

    write("\nКатегориальные колонки:\n")
    for col in categorical:
        write(f"- {col}\n")

    if categorical:
        write("\nЧастоты категориальных значений:\n")
        for col in categorical:
            write(f"\n{col}\n")
            counts = data[col].value_counts(dropna=False)
            for value, count in counts.items():
                write(f"  {value}: {int(count)}\n")

    if technical:
        write("\nТехнические колонки:\n")
        for col in technical:
            write(
                f"- {col}: используется как индекс и не включается в содержательную статистику.\n"
            )

    return buffer.getvalue()


def main() -> None:
    try:
        report = build_report(df)
    except FileNotFoundError as exc:
        print(exc)
        return

    print(report)
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(f"Отчет сохранен в файл: {REPORT_PATH}")


if __name__ == "__main__":
    main()
