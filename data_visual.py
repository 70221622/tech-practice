from __future__ import annotations

from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

import matplotlib
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

import dataset


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output_graphs"

COLORMAPS = [
    "viridis",
    "plasma",
    "inferno",
    "magma",
    "cividis",
    "Greys",
    "Purples",
    "Blues",
    "Greens",
    "Oranges",
    "Reds",
    "YlOrBr",
    "YlOrRd",
    "OrRd",
    "PuRd",
    "RdPu",
    "BuPu",
    "GnBu",
    "PuBu",
    "YlGnBu",
    "PuBuGn",
    "BuGn",
    "YlGn",
    "binary",
    "gist_yarg",
    "spring",
    "summer",
    "autumn",
    "winter",
]
DEFAULT_COLORMAP = "magma"
MARKER_STYLE = "s"


class VisualApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Расширенная визуализация данных")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.numeric_columns = dataset.numeric_columns(dataset.df)
        self.categorical_columns = dataset.categorical_columns(dataset.df)
        self.columns = self.numeric_columns + self.categorical_columns
        if not self.columns:
            raise ValueError("В датасете нет аналитических колонок для визуализации.")

        self.x_var = tk.StringVar(value=self.columns[0])
        self.y_var = tk.StringVar(value=self.columns[1] if len(self.columns) > 1 else self.columns[0])
        self.cmap_var = tk.StringVar(value=DEFAULT_COLORMAP)

        self.figure = Figure(figsize=(8, 5), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.canvas: FigureCanvasTkAgg | None = None

        self._build_layout()
        self.update_plot()

    def _build_layout(self) -> None:
        main = ttk.Frame(self.root, padding=10)
        main.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        controls = ttk.Frame(main)
        controls.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        ttk.Label(controls, text="X:").grid(row=0, column=0, padx=(0, 4))
        ttk.Combobox(
            controls,
            values=self.columns,
            textvariable=self.x_var,
            state="readonly",
            width=26,
        ).grid(row=0, column=1, padx=(0, 12))

        ttk.Label(controls, text="Y:").grid(row=0, column=2, padx=(0, 4))
        ttk.Combobox(
            controls,
            values=self.columns,
            textvariable=self.y_var,
            state="readonly",
            width=26,
        ).grid(row=0, column=3, padx=(0, 12))

        ttk.Label(controls, text="Цветовая схема:").grid(row=0, column=4, padx=(0, 4))
        ttk.Combobox(
            controls,
            values=COLORMAPS,
            textvariable=self.cmap_var,
            state="readonly",
            width=13,
        ).grid(row=0, column=5, padx=(0, 12))

        ttk.Button(controls, text="Сохранить", command=self.save_plot).grid(row=0, column=6)

        for var in (self.x_var, self.y_var, self.cmap_var):
            var.trace_add("write", lambda *_: self.update_plot())

        self.canvas = FigureCanvasTkAgg(self.figure, master=main)
        self.canvas.get_tk_widget().grid(row=1, column=0, sticky="nsew")

    def column_kind(self, column: str) -> str:
        return "numeric" if column in self.numeric_columns else "categorical"

    def update_plot(self) -> None:
        x_col = self.x_var.get()
        y_col = self.y_var.get()
        cmap = self.cmap_var.get()
        x_kind = self.column_kind(x_col)
        y_kind = self.column_kind(y_col)

        self.ax.clear()
        data = dataset.df

        if x_col == y_col and x_kind == "numeric":
            self._plot_histogram(data, x_col, cmap)
        elif x_col == y_col and x_kind == "categorical":
            self._plot_pie(data, x_col, cmap)
        elif x_kind == "categorical" and y_kind == "numeric":
            self._plot_bar_counts(data, x_col, cmap)
        elif x_kind == "numeric" and y_kind == "categorical":
            self._plot_box(data, x_col, y_col)
        else:
            self._plot_scatter(data, x_col, y_col, cmap)

        self.ax.grid(True, alpha=0.2)
        self.figure.tight_layout()
        self.canvas.draw()

    def _plot_histogram(self, data: pd.DataFrame, column: str, cmap: str) -> None:
        self.ax.hist(
            data[column].dropna(),
            bins=10,
            color=matplotlib.colormaps[cmap](0.62),
            edgecolor="white",
        )
        self.ax.set_title(f"Гистограмма распределения: {column}")
        self.ax.set_xlabel(column)
        self.ax.set_ylabel("Количество записей")

    def _plot_pie(self, data: pd.DataFrame, column: str, cmap: str) -> None:
        counts = data[column].value_counts()
        colors = matplotlib.colormaps[cmap](
            pd.Series(range(len(counts))) / max(len(counts) - 1, 1)
        )
        self.ax.pie(counts, labels=counts.index, autopct="%1.1f%%", colors=colors)
        self.ax.set_title(f"Структура категорий: {column}")

    def _plot_bar_counts(self, data: pd.DataFrame, x_col: str, cmap: str) -> None:
        grouped = data.groupby(x_col, dropna=False).size().sort_values(ascending=False)
        colors = matplotlib.colormaps[cmap](
            pd.Series(range(len(grouped))) / max(len(grouped) - 1, 1)
        )
        grouped.plot(kind="bar", ax=self.ax, color=colors)
        self.ax.set_title(f"Количество записей по категориям {x_col}")
        self.ax.set_xlabel(x_col)
        self.ax.set_ylabel("Количество записей")

    def _plot_box(self, data: pd.DataFrame, x_col: str, y_col: str) -> None:
        grouped = list(data.groupby(y_col, dropna=False))
        groups = [group[x_col].dropna() for _, group in grouped]
        labels = [str(name) for name, _ in grouped]
        self.ax.boxplot(groups, tick_labels=labels, patch_artist=True)
        self.ax.set_title(f"Распределение {x_col} по категориям {y_col}")
        self.ax.set_xlabel(y_col)
        self.ax.set_ylabel(x_col)

    def _plot_scatter(self, data: pd.DataFrame, x_col: str, y_col: str, cmap: str) -> None:
        color_values = pd.Series(range(len(data))) / max(len(data) - 1, 1)
        self.ax.scatter(
            data[x_col],
            data[y_col],
            c=color_values,
            cmap=cmap,
            marker=MARKER_STYLE,
            alpha=0.72,
        )
        self.ax.set_title(f"Точечная диаграмма: {y_col} от {x_col}")
        self.ax.set_xlabel(x_col)
        self.ax.set_ylabel(y_col)

    def save_plot(self) -> Path:
        OUTPUT_DIR.mkdir(exist_ok=True)
        filename = f"graph{datetime.now():%H_%M_%S}.png"
        path = OUTPUT_DIR / filename
        self.figure.savefig(path, dpi=150, bbox_inches="tight")
        messagebox.showinfo("Сохранение", f"График сохранен: {path}")
        return path

    def close(self) -> None:
        self.root.quit()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    VisualApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
