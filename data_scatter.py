from __future__ import annotations

from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

import dataset


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output_graphs"
MARKER_STYLE = "s"


class ScatterApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Первичная визуализация данных")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.numeric_columns = dataset.numeric_columns(dataset.df)
        if len(self.numeric_columns) < 2:
            raise ValueError("Для построения диаграммы нужны минимум две числовые колонки.")

        self.x_var = tk.StringVar(value=self.numeric_columns[0])
        self.y_var = tk.StringVar(value=self.numeric_columns[1])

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
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        y_panel = ttk.LabelFrame(main, text="Ось Y", padding=8)
        y_panel.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        for col in self.numeric_columns:
            ttk.Radiobutton(
                y_panel,
                text=col,
                value=col,
                variable=self.y_var,
                command=self.update_plot,
            ).pack(anchor="w", pady=2)

        self.canvas = FigureCanvasTkAgg(self.figure, master=main)
        self.canvas.get_tk_widget().grid(row=0, column=1, sticky="nsew")

        x_panel = ttk.LabelFrame(main, text="Ось X", padding=8)
        x_panel.grid(row=1, column=1, sticky="ew", pady=(10, 0))
        for index, col in enumerate(self.numeric_columns):
            ttk.Radiobutton(
                x_panel,
                text=col,
                value=col,
                variable=self.x_var,
                command=self.update_plot,
            ).grid(row=0, column=index, padx=4, sticky="w")

        ttk.Button(main, text="Сохранить", command=self.save_plot).grid(
            row=1, column=0, sticky="ew", pady=(10, 0)
        )

    def update_plot(self) -> None:
        x_col = self.x_var.get()
        y_col = self.y_var.get()
        self.ax.clear()
        self.ax.scatter(dataset.df[x_col], dataset.df[y_col], marker=MARKER_STYLE, alpha=0.72)
        self.ax.set_xlabel(x_col)
        self.ax.set_ylabel(y_col)
        self.ax.set_title(f"Точечная диаграмма: {y_col} от {x_col}")
        self.ax.grid(True, alpha=0.25)
        self.figure.tight_layout()
        self.canvas.draw()

    def save_plot(self) -> None:
        OUTPUT_DIR.mkdir(exist_ok=True)
        filename = f"graph{datetime.now():%H_%M_%S}.png"
        path = OUTPUT_DIR / filename
        self.figure.savefig(path, dpi=150, bbox_inches="tight")
        messagebox.showinfo("Сохранение", f"График сохранен: {path}")

    def close(self) -> None:
        self.root.quit()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    ScatterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
