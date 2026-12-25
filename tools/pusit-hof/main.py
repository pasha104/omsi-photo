from __future__ import annotations

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from hof_parser import parse_hof


class HofReader(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ПУ-СИТ Emulator — поддержка HOF")
        self.geometry("1000x680")
        self.minsize(760, 520)
        self._build()

    def _build(self):
        header = ttk.Frame(self, padding=12)
        header.pack(fill="x")
        ttk.Label(header, text="ПУ-СИТ Emulator", font=("Segoe UI", 19, "bold")).pack(side="left")
        ttk.Button(header, text="Открыть HOF…", command=self.open_hof).pack(side="right")

        self.file_label = ttk.Label(self, text="HOF-файл не выбран", padding=(12, 0))
        self.file_label.pack(anchor="w")

        info = ttk.LabelFrame(self, text="Сведения о файле", padding=10)
        info.pack(fill="x", padx=12, pady=10)
        self.name_var = tk.StringVar(value="—")
        self.encoding_var = tk.StringVar(value="—")
        self.routes_var = tk.StringVar(value="0")
        self.stops_var = tk.StringVar(value="0")
        fields = [
            ("Название", self.name_var),
            ("Кодировка", self.encoding_var),
            ("Маршрутов", self.routes_var),
            ("Остановок", self.stops_var),
        ]
        for column, (caption, variable) in enumerate(fields):
            cell = ttk.Frame(info)
            cell.grid(row=0, column=column, sticky="ew", padx=8)
            ttk.Label(cell, text=caption).pack(anchor="w")
            ttk.Label(cell, textvariable=variable, font=("Segoe UI", 11, "bold")).pack(anchor="w")
            info.columnconfigure(column, weight=1)

        panes = ttk.Panedwindow(self, orient="horizontal")
        panes.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        route_frame = ttk.LabelFrame(panes, text="Маршруты", padding=8)
        stop_frame = ttk.LabelFrame(panes, text="Конечные пункты и остановки", padding=8)
        section_frame = ttk.LabelFrame(panes, text="Секции HOF", padding=8)
        panes.add(route_frame, weight=1)
        panes.add(stop_frame, weight=2)
        panes.add(section_frame, weight=1)

        self.routes = self._listbox(route_frame)
        self.stops = self._listbox(stop_frame)
        self.sections = self._listbox(section_frame)

        self.log = tk.Text(self, height=6, wrap="word", font=("Segoe UI", 9))
        self.log.pack(fill="x", padx=12, pady=(0, 12))
        self._log("Откройте .hof-файл. Исходный файл будет прочитан без изменений.")

    @staticmethod
    def _listbox(parent):
        widget = tk.Listbox(parent, font=("Segoe UI", 10))
        widget.pack(fill="both", expand=True)
        return widget

    def _log(self, message):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.insert("end", message)
        self.log.configure(state="disabled")

    def open_hof(self):
        path = filedialog.askopenfilename(
            title="Выберите HOF-файл",
            filetypes=[("OMSI HOF", "*.hof"), ("Все файлы", "*.*")]
        )
        if not path:
            return
        try:
            hof = parse_hof(path)
        except Exception as error:
            messagebox.showerror("Не удалось прочитать HOF", str(error))
            return

        self.file_label.configure(text=hof.path)
        self.name_var.set(hof.name or "Не определено")
        self.encoding_var.set(hof.encoding)
        self.routes_var.set(str(len(hof.routes)))
        self.stops_var.set(str(len(hof.stops)))

        for widget in (self.routes, self.stops, self.sections):
            widget.delete(0, "end")
        for item in hof.routes:
            self.routes.insert("end", item)
        for item in hof.terminuses:
            self.stops.insert("end", "[Конечный пункт] " + item)
        for item in hof.stops:
            self.stops.insert("end", item)
        for section, blocks in hof.sections.items():
            self.sections.insert("end", f"[{section}] — блоков: {len(blocks)}")

        messages = [f"Секций найдено: {len(hof.sections)}"]
        messages.extend(hof.warnings)
        self._log("\n".join(messages))


if __name__ == "__main__":
    HofReader().mainloop()
