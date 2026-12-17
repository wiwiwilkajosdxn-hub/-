import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, date, timedelta
import sqlite3

import db
import models
from export import export_to_excel
from logger import setup_logger

log = setup_logger()
conn = db.init_db()

COLUMNS = ("id", "number", "date_signed", "supplier", "inn",
           "subject", "price", "deadline", "status")
HEADERS = ("ID", "Номер", "Дата закл.", "Поставщик", "ИНН",
           "Предмет", "Цена", "Срок", "Статус")

# --- Цветовая палитра ---
BG_COLOR = "#F4F6F9"         # Светло-серый фон
HEADER_BG = "#1E3A8A"        # Темно-синий (шапка)
HEADER_FG = "#FFFFFF"        # Белый текст
BTN_BG = "#3B82F6"           # Ярко-синий (кнопки)
BTN_FG = "#FFFFFF"
BTN_ACTIVE = "#2563EB"       # Синий при нажатии
DANGER_BG = "#EF4444"        # Красный (удаление)
TEXT_COLOR = "#1F2937"       # Темно-серый текст

class ToolTip:
    """Всплывающие подсказки для кнопок"""
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tipwindow = None
        widget.bind("<Enter>", self.show_tip)
        widget.bind("<Leave>", self.hide_tip)

    def show_tip(self, event=None):
        x, y, _, _ = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 25
        self.tipwindow = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=self.text, justify=tk.LEFT,
                         background="#FFFFE0", relief=tk.SOLID, borderwidth=1,
                         font=("Segoe UI", 9))
        label.pack(ipadx=4, ipady=2)

    def hide_tip(self, event=None):
        if self.tipwindow:
            self.tipwindow.destroy()
            self.tipwindow = None

def create_btn(parent, text, command, bg=BTN_BG, fg=BTN_FG, width=15, tooltip=""):
    """Фабрика красивых плоских кнопок"""
    btn = tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                    activebackground=BTN_ACTIVE, activeforeground=fg,
                    font=("Segoe UI", 10, "bold"), relief="flat",
                    width=width, cursor="hand2", padx=5, pady=5)
    if tooltip:
        ToolTip(btn, tooltip)
    return btn

class ContractForm(tk.Toplevel):
    def __init__(self, master, on_save, data=None):
        super().__init__(master)
        self.title("Карточка контракта")
        self.geometry("450x450")
        self.configure(bg=BG_COLOR)
        self.on_save = on_save
        self.fields = {}

        # Шапка формы
        tk.Label(self, text="Заполните данные контракта", bg=HEADER_BG, fg=HEADER_FG,
                 font=("Segoe UI", 12, "bold"), pady=10).pack(fill="x")

        frame = tk.Frame(self, bg=BG_COLOR, padx=20, pady=20)
        frame.pack(fill="both", expand=True)

        labels = [
            ("number", "Номер *"), ("date_signed", "Дата закл. (ГГГГ-ММ-ДД)"),
            ("supplier", "Поставщик *"), ("inn", "ИНН"),
            ("subject", "Предмет"), ("price", "Цена"),
            ("deadline", "Срок исполнения (ГГГГ-ММ-ДД)"),
        ]
        
        for i, (key, label) in enumerate(labels):
            tk.Label(frame, text=label, bg=BG_COLOR, fg=TEXT_COLOR,
                     font=("Segoe UI", 10)).grid(row=i, column=0, sticky="w", pady=6)
            entry = tk.Entry(frame, width=30, font=("Segoe UI", 10), relief="solid", bd=1)
            entry.grid(row=i, column=1, padx=10, pady=6)
            self.fields[key] = entry

        tk.Label(frame, text="Статус", bg=BG_COLOR, fg=TEXT_COLOR,
                 font=("Segoe UI", 10)).grid(row=7, column=0, sticky="w", pady=6)
        self.status_var = tk.StringVar(value="в работе")
        cb = ttk.Combobox(frame, textvariable=self.status_var,
                          values=models.STATUSES, state="readonly", width=28)
        cb.grid(row=7, column=1, padx=10, pady=6)

        btn_save = create_btn(self, "Сохранить в базу", self.save, bg=BTN_BG, width=20)
        btn_save.pack(pady=10)

        if data:
            for key, entry in self.fields.items():
                entry.insert(0, data.get(key) or "")
            self.status_var.set(data.get("status") or "в работе")

    def save(self):
        data = {key: entry.get().strip() for key, entry in self.fields.items()}
        data["status"] = self.status_var.get()
        price_raw = data.get("price")
        data["price"] = float(price_raw) if price_raw else None

        errors = models.validate_contract(data)
        if errors:
            messagebox.showerror("Ошибки валидации", "\n".join(errors))
            return

        self.on_save(data)
        self.destroy()

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Реестр контрактов — МКУ «Управление муниципального заказчика»")
        self.geometry("1100x650")
        self.configure(bg=BG_COLOR)
        self.current_rows = []

        # --- Стили ---
        style = ttk.Style()
        style.theme_use("clam") # Базовая тема
        style.configure("Treeview", 
                        background="#FFFFFF", 
                        foreground=TEXT_COLOR, 
                        rowheight=28, 
                        fieldbackground="#FFFFFF", 
                        font=("Segoe UI", 10))
        style.configure("Treeview.Heading", 
                        background=HEADER_BG, 
                        foreground=HEADER_FG, 
                        font=("Segoe UI", 10, "bold"),
                        relief="flat")
        style.map("Treeview.Heading", background=[("active", "#152C6B")])
        style.map("Treeview", background=[("selected", "#BFDBFE")], foreground=[("selected", TEXT_COLOR)])

        # --- Шапка приложения ---
        header_frame = tk.Frame(self, bg=HEADER_BG, pady=15)
        header_frame.pack(fill="x")
        tk.Label(header_frame, text="Реестр контрактов", bg=HEADER_BG, fg=HEADER_FG,
                 font=("Segoe UI", 16, "bold")).pack()
        tk.Label(header_frame, text="Управление муниципального заказчика", bg=HEADER_BG, fg="#A0C4FF",
                 font=("Segoe UI", 10)).pack()

        # --- Панель инструментов ---
        toolbar = tk.Frame(self, bg=BG_COLOR, pady=10, padx=10)
        toolbar.pack(fill="x")

        tk.Label(toolbar, text="Поиск:", bg=BG_COLOR, fg=TEXT_COLOR, font=("Segoe UI", 10)).pack(side="left")
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(toolbar, textvariable=self.search_var, width=25, font=("Segoe UI", 10), relief="solid", bd=1)
        search_entry.pack(side="left", padx=5)
        search_entry.bind("<Return>", lambda e: self.refresh())

        create_btn(toolbar, "Найти", self.refresh, width=8).pack(side="left", padx=5)

        tk.Label(toolbar, text="Статус:", bg=BG_COLOR, fg=TEXT_COLOR, font=("Segoe UI", 10)).pack(side="left", padx=(15, 0))
        self.status_filter = tk.StringVar(value="")
        cb_status = ttk.Combobox(toolbar, textvariable=self.status_filter,
                                 values=[""] + models.STATUSES, width=12, state="readonly")
        cb_status.pack(side="left", padx=5)
        cb_status.bind("<<ComboboxSelected>>", lambda e: self.refresh())

        # Кнопки действий
        create_btn(toolbar, "Добавить", self.add, tooltip="Создать новый контракт").pack(side="left", padx=(20, 5))
        create_btn(toolbar, "Редактировать", self.edit, width=13, tooltip="Изменить выбранный контракт").pack(side="left", padx=5)
        create_btn(toolbar, "Удалить", self.delete, bg=DANGER_BG, width=10, tooltip="Удалить выбранный контракт").pack(side="left", padx=5)
        create_btn(toolbar, "Экспорт в Excel", self.export, width=14, tooltip="Сохранить текущий список в файл Excel").pack(side="left", padx=5)
        create_btn(toolbar, "Сроки ≤ 7 дней", self.show_expiring, bg="#F59E0B", width=14, tooltip="Показать контракты с дедлайном в ближайшую неделю").pack(side="left", padx=5)

        # --- Таблица ---
        table_frame = tk.Frame(self, bg=BG_COLOR, padx=10)
        table_frame.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(table_frame, columns=COLUMNS, show="headings", selectmode="browse")
        for col, head in zip(COLUMNS, HEADERS):
            self.tree.heading(col, text=head)
            self.tree.column(col, width=110, anchor="w")
        
        # Полоса прокрутки
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Зебра и красный цвет для срочных
        self.tree.tag_configure("evenrow", background="#F9FAFB")
        self.tree.tag_configure("oddrow", background="#FFFFFF")
        self.tree.tag_configure("expiring", foreground=DANGER_BG)

        # Двойной клик для редактирования
        self.tree.bind("<Double-1>", lambda e: self.edit())

        # --- Нижняя панель статистики ---
        self.stats_frame = tk.Frame(self, bg="#E5E7EB", pady=10)
        self.stats_frame.pack(fill="x", side="bottom")
        
        self.lbl_total = tk.Label(self.stats_frame, text="Всего контрактов: 0", bg="#E5E7EB", fg=TEXT_COLOR, font=("Segoe UI", 10, "bold"))
        self.lbl_total.pack(side="left", padx=20)
        
        self.lbl_sum = tk.Label(self.stats_frame, text="Общая сумма: 0.00 руб.", bg="#E5E7EB", fg=TEXT_COLOR, font=("Segoe UI", 10, "bold"))
        self.lbl_sum.pack(side="left", padx=20)

        self.lbl_alert = tk.Label(self.stats_frame, text="Требуют внимания (≤ 7 дней): 0", bg="#E5E7EB", fg=DANGER_BG, font=("Segoe UI", 10, "bold"))
        self.lbl_alert.pack(side="right", padx=20)

        self.refresh()

    def update_stats(self, rows):
        """Обновление нижней панели с цифрами"""
        total = len(rows)
        try:
            total_sum = sum(float(r[6]) for r in rows if r[6])
        except (ValueError, TypeError):
            total_sum = 0.0
            
        soon = date.today() + timedelta(days=7)
        alert_count = 0
        for r in rows:
            if r[7]:
                try:
                    if date.fromisoformat(r[7]) <= soon:
                        alert_count += 1
                except ValueError:
                    pass

        self.lbl_total.config(text=f"Всего контрактов: {total}")
        self.lbl_sum.config(text=f"Общая сумма: {total_sum:,.2f} руб.".replace(",", " "))
        self.lbl_alert.config(text=f"Требуют внимания (≤ 7 дней): {alert_count}")

    def refresh(self):
        query = self.search_var.get()
        status = self.status_filter.get() or None
        self.current_rows = db.search_contracts(conn, query, status)
        self.render(self.current_rows)

    def show_expiring(self):
        rows = db.get_expiring_contracts(conn, days=7)
        self.render(rows)
        if not rows:
            messagebox.showinfo("Сроки", "Контрактов со сроком ≤ 7 дней нет")

    def render(self, rows):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        soon = date.today() + timedelta(days=7)
        
        for index, row in enumerate(rows):
            tags = ["evenrow"] if index % 2 == 0 else ["oddrow"]
            deadline = row[7]
            if deadline:
                try:
                    if date.fromisoformat(deadline) <= soon:
                        tags.append("expiring")
                except ValueError:
                    pass
            self.tree.insert("", "end", values=row, tags=tuple(tags))
            
        self.update_stats(rows)

    def add(self):
        ContractForm(self, self._save_new)

    def _save_new(self, data):
        db.add_contract(conn, data)
        self.refresh()

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите строку в таблице.")
            return None
        return self.tree.item(sel[0])["values"]

    def edit(self):
        values = self._selected()
        if not values:
            return
        row_id = values[0]
        data = dict(zip(COLUMNS, values))
        ContractForm(self, lambda d: self._save_edit(row_id, d), data)

    def _save_edit(self, row_id, data):
        db.update_contract(conn, row_id, data)
        self.refresh()

    def delete(self):
        values = self._selected()
        if not values:
            return
        if messagebox.askyesno("Удаление", "Вы уверены, что хотите безвозвратно удалить выбранный контракт?"):
            db.delete_contract(conn, values[0])
            self.refresh()

    def export(self):
        rows = self.current_rows or db.get_all_contracts(conn)
        if not rows:
            messagebox.showinfo("Экспорт", "Нет данных для экспорта.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                                            filetypes=[("Excel", "*.xlsx")])
        if path:
            export_to_excel(rows, path)
            messagebox.showinfo("Экспорт", f"Данные успешно сохранены:\n{path}")

if __name__ == "__main__":
    app = App()
    app.mainloop()