from __future__ import annotations

from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import colorchooser, messagebox, ttk

import matplotlib
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

import dataset
from data_visual import COLORMAPS, DEFAULT_COLORMAP, MARKER_STYLE


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output_graphs"
DEFAULT_DRAW_COLOR = "#161016"
DEFAULT_LINE_WIDTH = 7


class DrawApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Ручная модификация графика")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.numeric_columns = dataset.numeric_columns(dataset.df)
        self.categorical_columns = dataset.categorical_columns(dataset.df)
        self.columns = self.numeric_columns + self.categorical_columns

        self.x_var = tk.StringVar(value=self.numeric_columns[0])
        self.y_var = tk.StringVar(value=self.numeric_columns[1])
        self.cmap_var = tk.StringVar(value=DEFAULT_COLORMAP)
        self.draw_color = DEFAULT_DRAW_COLOR
        self.width_var = tk.IntVar(value=DEFAULT_LINE_WIDTH)
        self.draw_mode = tk.BooleanVar(value=False)
        self.lines: list[dict[str, object]] = []
        self.current_line: list[tuple[float, float]] = []

        self.figure = Figure(figsize=(8, 5), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.canvas: FigureCanvasTkAgg | None = None

        self._build_layout()
        self.update_plot()
        self._connect_drawing()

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
            width=24,
        ).grid(row=0, column=1, padx=(0, 8))

        ttk.Label(controls, text="Y:").grid(row=0, column=2, padx=(0, 4))
        ttk.Combobox(
            controls,
            values=self.columns,
            textvariable=self.y_var,
            state="readonly",
            width=24,
        ).grid(row=0, column=3, padx=(0, 8))

        ttk.Label(controls, text="Схема:").grid(row=0, column=4, padx=(0, 4))
        ttk.Combobox(
            controls,
            values=COLORMAPS,
            textvariable=self.cmap_var,
            state="readonly",
            width=12,
        ).grid(row=0, column=5, padx=(0, 8))

        self.draw_button = ttk.Checkbutton(
            controls,
            text="Рисование",
            variable=self.draw_mode,
            command=self.toggle_draw_mode,
            style="Toolbutton",
        )
        self.draw_button.grid(row=0, column=6, padx=(0, 8))

        self.color_button = tk.Button(
            controls,
            width=3,
            bg=self.draw_color,
            activebackground=self.draw_color,
            command=self.choose_color,
        )
        self.color_button.grid(row=0, column=7, padx=(0, 8))

        ttk.Label(controls, text="Толщина:").grid(row=0, column=8, padx=(0, 4))
        ttk.Spinbox(
            controls,
            from_=1,
            to=10,
            textvariable=self.width_var,
            width=4,
        ).grid(row=0, column=9, padx=(0, 8))

        ttk.Button(controls, text="Ctrl+Z", command=self.undo).grid(row=0, column=10, padx=(0, 8))
        ttk.Button(controls, text="Сохранить", command=self.save_plot).grid(row=0, column=11)

        self.x_var.trace_add("write", lambda *_: self.reset_plot())
        self.y_var.trace_add("write", lambda *_: self.reset_plot())
        self.cmap_var.trace_add("write", lambda *_: self.reset_plot())
        self.root.bind("<Control-z>", lambda event: self.undo())

        self.canvas = FigureCanvasTkAgg(self.figure, master=main)
        self.canvas.get_tk_widget().grid(row=1, column=0, sticky="nsew")

    def _connect_drawing(self) -> None:
        self.canvas.mpl_connect("button_press_event", self.on_press)
        self.canvas.mpl_connect("motion_notify_event", self.on_motion)
        self.canvas.mpl_connect("button_release_event", self.on_release)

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
            self.ax.hist(
                data[x_col].dropna(),
                bins=10,
                color=matplotlib.colormaps[cmap](0.62),
                edgecolor="white",
            )
            self.ax.set_title(f"Гистограмма распределения: {x_col}")
            self.ax.set_xlabel(x_col)
            self.ax.set_ylabel("Количество записей")
        elif x_col == y_col and x_kind == "categorical":
            counts = data[x_col].value_counts()
            colors = matplotlib.colormaps[cmap](
                pd.Series(range(len(counts))) / max(len(counts) - 1, 1)
            )
            self.ax.pie(counts, labels=counts.index, autopct="%1.1f%%", colors=colors)
            self.ax.set_title(f"Структура категорий: {x_col}")
        elif x_kind == "categorical" and y_kind == "numeric":
            grouped = data.groupby(x_col, dropna=False).size().sort_values(ascending=False)
            colors = matplotlib.colormaps[cmap](
                pd.Series(range(len(grouped))) / max(len(grouped) - 1, 1)
            )
            grouped.plot(kind="bar", ax=self.ax, color=colors)
            self.ax.set_title(f"Количество записей по категориям {x_col}")
            self.ax.set_xlabel(x_col)
            self.ax.set_ylabel("Количество записей")
        elif x_kind == "numeric" and y_kind == "categorical":
            grouped = list(data.groupby(y_col, dropna=False))
            self.ax.boxplot(
                [group[x_col].dropna() for _, group in grouped],
                tick_labels=[str(name) for name, _ in grouped],
                patch_artist=True,
            )
            self.ax.set_title(f"Распределение {x_col} по категориям {y_col}")
            self.ax.set_xlabel(y_col)
            self.ax.set_ylabel(x_col)
        else:
            color_values = pd.Series(range(len(data))) / max(len(data) - 1, 1)
            self.ax.scatter(
                data[x_col],
                data[y_col],
                c=color_values,
                cmap=cmap,
                marker=MARKER_STYLE,
                alpha=0.55,
            )
            self.ax.set_title(f"График с ручными пометками: {y_col} от {x_col}")
            self.ax.set_xlabel(x_col)
            self.ax.set_ylabel(y_col)

        self.ax.grid(True, alpha=0.25)
        self.draw_saved_lines()
        self.figure.tight_layout()
        self.canvas.draw()

    def draw_saved_lines(self) -> None:
        for line in self.lines:
            points = line["points"]
            if len(points) > 1:
                x_values, y_values = zip(*points)
                self.ax.plot(
                    x_values,
                    y_values,
                    color=str(line["color"]),
                    linewidth=int(line["width"]),
                    solid_capstyle="round",
                )

    def toggle_draw_mode(self) -> None:
        if self.draw_mode.get():
            self.set_canvas_cursor("pencil")
        else:
            self.set_canvas_cursor("")
            self.current_line.clear()

    def set_canvas_cursor(self, cursor: str) -> None:
        try:
            self.canvas.get_tk_widget().configure(cursor=cursor)
        except tk.TclError:
            self.canvas.get_tk_widget().configure(cursor="crosshair" if cursor else "")

    def disable_draw_mode(self) -> None:
        if self.draw_mode.get():
            self.draw_mode.set(False)
            self.toggle_draw_mode()

    def reset_plot(self) -> None:
        self.lines.clear()
        self.current_line.clear()
        self.disable_draw_mode()
        self.update_plot()

    def choose_color(self) -> None:
        selected = colorchooser.askcolor(color=self.draw_color, title="Выбор цвета")
        if selected and selected[1]:
            self.draw_color = selected[1]
            self.color_button.configure(bg=self.draw_color, activebackground=self.draw_color)

    def on_press(self, event) -> None:
        if event.button == 3:
            self.disable_draw_mode()
            return
        if not self.draw_mode.get() or event.button != 1:
            return
        if event.inaxes != self.ax or event.xdata is None or event.ydata is None:
            return
        self.current_line = [(event.xdata, event.ydata)]

    def on_motion(self, event) -> None:
        if not self.draw_mode.get() or not self.current_line:
            return
        if event.inaxes != self.ax or event.xdata is None or event.ydata is None:
            return
        previous = self.current_line[-1]
        self.current_line.append((event.xdata, event.ydata))
        self.ax.plot(
            [previous[0], event.xdata],
            [previous[1], event.ydata],
            color=self.draw_color,
            linewidth=self.width_var.get(),
            solid_capstyle="round",
        )
        self.canvas.draw_idle()

    def on_release(self, event) -> None:
        if len(self.current_line) > 1:
            self.lines.append(
                {
                    "points": self.current_line[:],
                    "color": self.draw_color,
                    "width": self.width_var.get(),
                }
            )
        self.current_line.clear()
        self.update_plot()

    def undo(self) -> None:
        if self.current_line:
            return
        if self.lines:
            self.lines.pop()
            self.update_plot()

    def save_plot(self) -> Path:
        OUTPUT_DIR.mkdir(exist_ok=True)
        filename = f"graph{datetime.now():%H_%M_%S}.png"
        path = OUTPUT_DIR / filename
        self.figure.savefig(path, dpi=150, bbox_inches="tight")
        messagebox.showinfo("Сохранение", f"График с пометками сохранен: {path}")
        return path

    def close(self) -> None:
        self.root.quit()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    DrawApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
