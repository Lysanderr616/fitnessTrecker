import tkinter as tk
from tkinter import ttk, messagebox
import csv
import os
from collections import Counter
from datetime import datetime, date, timedelta

DATA_DIR = "fitness_tracker_data"
USER_FILE = os.path.join(DATA_DIR, "user.csv")
WORKOUTS_FILE = os.path.join(DATA_DIR, "workouts.csv")

GOALS = [
    "Снижение веса",
    "Набор мышечной массы",
    "Повышение выносливости",
    "Поддержание формы",
]

WORKOUT_TYPES = [
    "Бег",
    "Ходьба",
    "Плавание",
    "Велотренировка",
    "Силовая тренировка",
    "Растяжка",
    "Другие",
]


class FitnessTrackerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Фитнес-трекер")
        self.root.geometry("1260x800")
        self.root.minsize(900, 650)

        self.user_profile = {
            "fio": "",
            "age": 0,
            "gender": "Мужской",
            "height_cm": 0.0,
            "weight_kg": 0.0,
            "goal": GOALS[0],
            "weekly_target": 3,
        }
        self.workouts = []
        self.selected_workout_id = None
        self.sort_state = {}

        os.makedirs(DATA_DIR, exist_ok=True)
        self.load_user_data()
        self.load_workouts_data()
        self.build_ui()
        self.populate_user_form()
        self.refresh_all_views()

    # ==================== СОХРАНЕНИЕ И ЗАГРУЗКА ====================

    def load_user_data(self):
        if not os.path.exists(USER_FILE):
            return
        try:
            with open(USER_FILE, "r", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
                if not rows:
                    return
                row = rows[0]
                self.user_profile = {
                    "fio": row.get("fio", "").strip(),
                    "age": int(row.get("age", 0)),
                    "gender": row.get("gender", "Мужской").strip() or "Мужской",
                    "height_cm": float(row.get("height_cm", 0.0)),
                    "weight_kg": float(row.get("weight_kg", 0.0)),
                    "goal": row.get("goal", GOALS[0]).strip() or GOALS[0],
                    "weekly_target": max(1, int(row.get("weekly_target", 3))),
                }
        except Exception as e:
            messagebox.showerror("Ошибка загрузки профиля", f"Файл user.csv повреждён или недоступен:\n{e}")

    def save_user_data(self):
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            fieldnames = ["fio", "age", "gender", "height_cm", "weight_kg", "goal", "weekly_target"]
            with open(USER_FILE, "w", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerow(self.user_profile)
        except Exception as e:
            messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить данные пользователя:\n{e}")

    def load_workouts_data(self):
        self.workouts = []
        if not os.path.exists(WORKOUTS_FILE):
            return
        try:
            with open(WORKOUTS_FILE, "r", encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    if not row.get("id") or not row.get("exercise"):
                        continue
                    self.workouts.append({
                        "id": int(row["id"]),
                        "date": row.get("date", date.today().strftime("%Y-%m-%d")).strip(),
                        "workout_type": row.get("workout_type", WORKOUT_TYPES[0]).strip(),
                        "exercise": row["exercise"].strip(),
                        "duration": float(row.get("duration", 0.0)),
                        "sets": int(row.get("sets", 0)),
                        "reps": int(row.get("reps", 0)),
                        "distance": float(row.get("distance", 0.0)),
                        "calories": float(row.get("calories", 0.0)),
                    })
        except Exception as e:
            messagebox.showerror("Ошибка загрузки тренировок", f"Файл workouts.csv повреждён или недоступен:\n{e}")
            self.workouts = []

    def save_workouts_data(self):
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            fieldnames = ["id", "date", "workout_type", "exercise", "duration", "sets", "reps", "distance", "calories"]
            with open(WORKOUTS_FILE, "w", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(self.workouts)
        except Exception as e:
            messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить историю тренировок:\n{e}")

    # ==================== ПОСТРОЕНИЕ ИНТЕРФЕЙСА ====================

    @staticmethod
    def attach_scrollbars(parent, tree):
        vsb = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
        hsb = ttk.Scrollbar(parent, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        parent.grid_rowconfigure(0, weight=1)
        parent.grid_columnconfigure(0, weight=1)

    def build_ui(self):
        # Верхняя область: Форма пользователя + Форма тренировки
        top_pane = ttk.Frame(self.root, padding=(8, 8, 8, 4))
        top_pane.pack(fill="x")
        top_pane.columnconfigure(0, weight=2)
        top_pane.columnconfigure(1, weight=3)

        self.build_user_panel(top_pane)
        self.build_workout_panel(top_pane)

        # Панель поиска, фильтрации и сортировки
        self.build_search_filter_panel()

        # Таблица тренировок
        self.build_workouts_table()

        # Нижний блок статистики и недельной цели
        self.build_stats_panel()

    def build_user_panel(self, parent):
        box = ttk.LabelFrame(parent, text="Параметры пользователя", padding=8)
        box.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.var_fio = tk.StringVar()
        self.var_age = tk.StringVar()
        self.var_gender = tk.StringVar(value="Мужской")
        self.var_height = tk.StringVar()
        self.var_weight = tk.StringVar()
        self.var_goal = tk.StringVar(value=GOALS[0])
        self.var_weekly_goal = tk.StringVar(value="3")

        ttk.Label(box, text="Ф.И.О.*:").grid(row=0, column=0, sticky="w", padx=4, pady=2)
        ttk.Entry(box, textvariable=self.var_fio, width=26).grid(row=0, column=1, columnspan=3, sticky="ew", padx=4, pady=2)

        ttk.Label(box, text="Возраст*:").grid(row=1, column=0, sticky="w", padx=4, pady=2)
        ttk.Entry(box, textvariable=self.var_age, width=8).grid(row=1, column=1, sticky="ew", padx=4, pady=2)

        ttk.Label(box, text="Пол*:").grid(row=1, column=2, sticky="w", padx=4, pady=2)
        ttk.Combobox(box, textvariable=self.var_gender, values=["Мужской", "Женский"], state="readonly", width=11).grid(
            row=1, column=3, sticky="ew", padx=4, pady=2
        )

        ttk.Label(box, text="Рост (см)*:").grid(row=2, column=0, sticky="w", padx=4, pady=2)
        ttk.Entry(box, textvariable=self.var_height, width=8).grid(row=2, column=1, sticky="ew", padx=4, pady=2)

        ttk.Label(box, text="Вес (кг)*:").grid(row=2, column=2, sticky="w", padx=4, pady=2)
        ttk.Entry(box, textvariable=self.var_weight, width=8).grid(row=2, column=3, sticky="ew", padx=4, pady=2)

        ttk.Label(box, text="Цель*:").grid(row=3, column=0, sticky="w", padx=4, pady=2)
        ttk.Combobox(box, textvariable=self.var_goal, values=GOALS, state="readonly", width=24).grid(
            row=3, column=1, columnspan=3, sticky="ew", padx=4, pady=2
        )

        ttk.Label(box, text="Цель в неделю (трен.):").grid(row=4, column=0, columnspan=2, sticky="w", padx=4, pady=2)
        ttk.Entry(box, textvariable=self.var_weekly_goal, width=8).grid(row=4, column=2, sticky="ew", padx=4, pady=2)
        ttk.Button(box, text="Сохранить профиль", command=self.save_user_from_form).grid(row=4, column=3, sticky="ew", padx=4, pady=2)

        for col in (1, 3):
            box.columnconfigure(col, weight=1)

    def build_workout_panel(self, parent):
        box = ttk.LabelFrame(parent, text="Регистрация и редактирование тренировки", padding=8)
        box.grid(row=0, column=1, sticky="nsew")

        self.var_w_date = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        self.var_w_type = tk.StringVar(value=WORKOUT_TYPES[0])
        self.var_w_exercise = tk.StringVar()
        self.var_w_duration = tk.StringVar()
        self.var_w_sets = tk.StringVar(value="0")
        self.var_w_reps = tk.StringVar(value="0")
        self.var_w_distance = tk.StringVar(value="0")
        self.var_w_calories = tk.StringVar(value="0")

        ttk.Label(box, text="Дата (ГГГГ-ММ-ДД)*:").grid(row=0, column=0, sticky="w", padx=4, pady=2)
        ttk.Entry(box, textvariable=self.var_w_date, width=14).grid(row=0, column=1, sticky="ew", padx=4, pady=2)

        ttk.Label(box, text="Вид тренировки*:").grid(row=0, column=2, sticky="w", padx=4, pady=2)
        ttk.Combobox(box, textvariable=self.var_w_type, values=WORKOUT_TYPES, state="readonly", width=20).grid(
            row=0, column=3, sticky="ew", padx=4, pady=2
        )

        ttk.Label(box, text="Упражнение*:").grid(row=1, column=0, sticky="w", padx=4, pady=2)
        ttk.Entry(box, textvariable=self.var_w_exercise, width=30).grid(row=1, column=1, columnspan=3, sticky="ew", padx=4, pady=2)

        ttk.Label(box, text="Длительность (мин)*:").grid(row=2, column=0, sticky="w", padx=4, pady=2)
        ttk.Entry(box, textvariable=self.var_w_duration, width=12).grid(row=2, column=1, sticky="ew", padx=4, pady=2)

        ttk.Label(box, text="Подходы:").grid(row=2, column=2, sticky="w", padx=4, pady=2)
        ttk.Entry(box, textvariable=self.var_w_sets, width=12).grid(row=2, column=3, sticky="ew", padx=4, pady=2)

        ttk.Label(box, text="Повторения:").grid(row=3, column=0, sticky="w", padx=4, pady=2)
        ttk.Entry(box, textvariable=self.var_w_reps, width=12).grid(row=3, column=1, sticky="ew", padx=4, pady=2)

        ttk.Label(box, text="Расстояние (км):").grid(row=3, column=2, sticky="w", padx=4, pady=2)
        ttk.Entry(box, textvariable=self.var_w_distance, width=12).grid(row=3, column=3, sticky="ew", padx=4, pady=2)

        ttk.Label(box, text="Калории (ккал):").grid(row=4, column=0, sticky="w", padx=4, pady=2)
        ttk.Entry(box, textvariable=self.var_w_calories, width=12).grid(row=4, column=1, sticky="ew", padx=4, pady=2)

        btns = ttk.Frame(box)
        btns.grid(row=4, column=2, columnspan=2, sticky="e", pady=2)
        ttk.Button(btns, text="Добавить тренировку", command=self.add_workout).pack(side="left", padx=3)
        ttk.Button(btns, text="Сохранить изменения", command=self.update_workout).pack(side="left", padx=3)
        ttk.Button(btns, text="Удалить", command=self.delete_workout).pack(side="left", padx=3)
        ttk.Button(btns, text="Очистить", command=self.clear_workout_form).pack(side="left", padx=3)

        for col in (1, 3):
            box.columnconfigure(col, weight=1)

    def build_search_filter_panel(self):
        panel = ttk.LabelFrame(self.root, text="Поиск, фильтрация и сортировка тренировок", padding=8)
        panel.pack(fill="x", padx=8, pady=4)

        self.var_search_ex = tk.StringVar()
        self.var_search_ex.trace_add("write", lambda *_: self.refresh_workouts_tree())

        self.var_flt_type = tk.StringVar(value="Все виды")
        self.var_flt_date = tk.StringVar()
        self.var_flt_min_dur = tk.StringVar()
        self.var_flt_min_cal = tk.StringVar()

        row1 = ttk.Frame(panel)
        row1.pack(fill="x", pady=(0, 4))

        ttk.Label(row1, text="Поиск по упражнению:").pack(side="left", padx=4)
        ttk.Entry(row1, textvariable=self.var_search_ex, width=22).pack(side="left", padx=4)
        ttk.Button(row1, text="Сброс поиска", command=self.reset_search_only).pack(side="left", padx=3)

        ttk.Label(row1, text="Вид:").pack(side="left", padx=(10, 3))
        ttk.Combobox(row1, textvariable=self.var_flt_type, values=["Все виды"] + WORKOUT_TYPES, state="readonly", width=18).pack(
            side="left", padx=3
        )

        ttk.Label(row1, text="Дата:").pack(side="left", padx=(8, 3))
        ttk.Entry(row1, textvariable=self.var_flt_date, width=12).pack(side="left", padx=3)

        ttk.Label(row1, text="Длит. от (мин):").pack(side="left", padx=(8, 3))
        ttk.Entry(row1, textvariable=self.var_flt_min_dur, width=7).pack(side="left", padx=3)

        ttk.Label(row1, text="Ккал от:").pack(side="left", padx=(8, 3))
        ttk.Entry(row1, textvariable=self.var_flt_min_cal, width=7).pack(side="left", padx=3)

        ttk.Button(row1, text="Фильтровать", command=self.refresh_workouts_tree).pack(side="left", padx=6)
        ttk.Button(row1, text="Показать все", command=self.reset_all_filters).pack(side="left", padx=3)

        row2 = ttk.Frame(panel)
        row2.pack(fill="x")

        ttk.Label(row2, text="Сортировка:").pack(side="left", padx=4)
        ttk.Button(row2, text="По дате", command=lambda: self.sort_workouts("date")).pack(side="left", padx=3)
        ttk.Button(row2, text="По длительности", command=lambda: self.sort_workouts("duration")).pack(side="left", padx=3)
        ttk.Button(row2, text="По расстоянию", command=lambda: self.sort_workouts("distance")).pack(side="left", padx=3)
        ttk.Button(row2, text="По калориям", command=lambda: self.sort_workouts("calories")).pack(side="left", padx=3)

        ttk.Button(row2, text="Очистить историю", command=self.clear_all_workouts).pack(side="right", padx=4)
        ttk.Button(row2, text="Подробная статистика", command=self.open_detailed_stats_window).pack(side="right", padx=4)

    def build_workouts_table(self):
        wrap = ttk.LabelFrame(self.root, text="История тренировок (выберите запись для редактирования или удаления)", padding=6)
        wrap.pack(fill="both", expand=True, padx=8, pady=4)

        cols = ("id", "date", "type", "exercise", "duration", "sets", "reps", "distance", "calories")
        self.tree = ttk.Treeview(wrap, columns=cols, show="headings", selectmode="browse")

        headers = {
            "id": "Номер",
            "date": "Дата",
            "type": "Вид",
            "exercise": "Упражнение",
            "duration": "Длительность (мин)",
            "sets": "Подходы",
            "reps": "Повторения",
            "distance": "Расстояние (км)",
            "calories": "Калории (ккал)",
        }
        widths = {
            "id": 65,
            "date": 105,
            "type": 155,
            "exercise": 230,
            "duration": 135,
            "sets": 85,
            "reps": 95,
            "distance": 120,
            "calories": 120,
        }
        for col, text in headers.items():
            self.tree.heading(col, text=text)
            anchor = "w" if col in ("type", "exercise") else "center"
            self.tree.column(col, width=widths[col], anchor=anchor)

        self.attach_scrollbars(wrap, self.tree)
        self.tree.bind("<<TreeviewSelect>>", self.on_workout_select)

    def build_stats_panel(self):
        panel = ttk.LabelFrame(self.root, text="Сводная статистика, ИМТ и недельная цель", padding=8)
        panel.pack(fill="x", padx=8, pady=(4, 8))

        self.lbl_st_count = ttk.Label(panel, text="Тренировок: 0", font=("Segoe UI", 10, "bold"))
        self.lbl_st_dur = ttk.Label(panel, text="Общая / ср. длит.: 0 / 0 мин", font=("Segoe UI", 10))
        self.lbl_st_dist = ttk.Label(panel, text="Расстояние: 0.00 км", font=("Segoe UI", 10))
        self.lbl_st_cal = ttk.Label(panel, text="Калории: 0 ккал", font=("Segoe UI", 10, "bold"))
        self.lbl_bmi = ttk.Label(panel, text="ИМТ: не рассчитан", font=("Segoe UI", 10, "bold"), foreground="#004080")

        self.lbl_st_count.grid(row=0, column=0, padx=10, pady=2, sticky="w")
        self.lbl_st_dur.grid(row=0, column=1, padx=10, pady=2, sticky="w")
        self.lbl_st_dist.grid(row=0, column=2, padx=10, pady=2, sticky="w")
        self.lbl_st_cal.grid(row=0, column=3, padx=10, pady=2, sticky="w")
        self.lbl_bmi.grid(row=0, column=4, padx=10, pady=2, sticky="w")

        goal_row = ttk.Frame(panel)
        goal_row.grid(row=1, column=0, columnspan=5, sticky="ew", padx=10, pady=(6, 2))

        self.lbl_weekly_progress = ttk.Label(goal_row, text="Прогресс за текущую неделю: 0 / 3 тренировок (0%)", font=("Segoe UI", 10))
        self.lbl_weekly_progress.pack(side="left", padx=(0, 12))

        self.pb_weekly = ttk.Progressbar(goal_row, orient="horizontal", mode="determinate", maximum=100, length=340)
        self.pb_weekly.pack(side="left", fill="x", expand=True)

    # ==================== ПОЛЬЗОВАТЕЛЬ И ИМТ ====================

    def populate_user_form(self):
        u = self.user_profile
        self.var_fio.set(u["fio"])
        self.var_age.set(str(u["age"]) if u["age"] > 0 else "")
        self.var_gender.set(u["gender"])
        self.var_height.set(str(u["height_cm"]) if u["height_cm"] > 0 else "")
        self.var_weight.set(str(u["weight_kg"]) if u["weight_kg"] > 0 else "")
        self.var_goal.set(u["goal"])
        self.var_weekly_goal.set(str(u["weekly_target"]))

    def save_user_from_form(self):
        fio = self.var_fio.get().strip()
        gender = self.var_gender.get().strip()
        goal = self.var_goal.get().strip()

        if not fio or not gender or not goal:
            messagebox.showerror("Ошибка профиля", "Заполните Ф.И.О., пол и цель тренировок.")
            return

        try:
            age = int(self.var_age.get().strip())
            height_cm = float(self.var_height.get().strip().replace(",", "."))
            weight_kg = float(self.var_weight.get().strip().replace(",", "."))
            weekly_target = int(self.var_weekly_goal.get().strip())
            if age <= 0 or height_cm <= 0 or weight_kg <= 0 or weekly_target <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка профиля", "Возраст, рост, вес и недельная цель должны быть положительными числами.")
            return

        self.user_profile = {
            "fio": fio,
            "age": age,
            "gender": gender,
            "height_cm": round(height_cm, 1),
            "weight_kg": round(weight_kg, 1),
            "goal": goal,
            "weekly_target": weekly_target,
        }
        self.save_user_data()
        self.update_statistics()
        messagebox.showinfo("Профиль сохранён", "Параметры пользователя успешно сохранены.")

    def calculate_bmi_info(self):
        h_cm = self.user_profile["height_cm"]
        w_kg = self.user_profile["weight_kg"]
        if h_cm <= 0 or w_kg <= 0:
            return None, "Не заданы рост и вес"
        h_m = h_cm / 100.0
        bmi = round(w_kg / (h_m ** 2), 2)
        if bmi < 18.5:
            cat = "Недостаточная масса"
        elif bmi < 25.0:
            cat = "Нормальная масса"
        elif bmi < 30.0:
            cat = "Избыточная масса"
        else:
            cat = "Ожирение"
        return bmi, cat

    # ==================== CRUD ТРЕНИРОВОК ====================

    def get_workout_by_id(self, wid: int):
        for w in self.workouts:
            if w["id"] == wid:
                return w
        return None

    def validate_workout_form(self):
        w_date = self.var_w_date.get().strip()
        w_type = self.var_w_type.get().strip()
        exercise = self.var_w_exercise.get().strip()

        if not w_date or not w_type or not exercise:
            messagebox.showerror("Ошибка проверки", "Заполните обязательные поля: дата, вид тренировки и упражнение.")
            return None

        if w_type not in WORKOUT_TYPES:
            messagebox.showerror("Ошибка проверки", "Выберите вид тренировки из списка.")
            return None

        try:
            datetime.strptime(w_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Ошибка проверки", "Дата должна быть в формате ГГГГ-ММ-ДД.")
            return None

        try:
            duration = float(self.var_w_duration.get().strip().replace(",", "."))
            if duration <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка проверки", "Продолжительность тренировки должна быть положительным числом.")
            return None

        try:
            sets = int(self.var_w_sets.get().strip() or "0")
            reps = int(self.var_w_reps.get().strip() or "0")
            distance = float((self.var_w_distance.get().strip() or "0").replace(",", "."))
            calories = float((self.var_w_calories.get().strip() or "0").replace(",", "."))
            if sets < 0 or reps < 0 or distance < 0 or calories < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка проверки", "Подходы, повторения, расстояние и калории не могут быть отрицательными.")
            return None

        return {
            "date": w_date,
            "workout_type": w_type,
            "exercise": exercise,
            "duration": round(duration, 1),
            "sets": sets,
            "reps": reps,
            "distance": round(distance, 2),
            "calories": round(calories, 1),
        }

    def add_workout(self):
        data = self.validate_workout_form()
        if not data:
            return
        next_id = max([w["id"] for w in self.workouts], default=0) + 1
        data["id"] = next_id
        self.workouts.append(data)
        self.save_workouts_data()
        self.clear_workout_form()
        self.refresh_all_views()
        messagebox.showinfo("Тренировка добавлена", f"Тренировка «{data['exercise']}» добавлена в журнал.")

    def on_workout_select(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        wid = int(self.tree.item(sel[0], "values")[0])
        w = self.get_workout_by_id(wid)
        if not w:
            return
        self.selected_workout_id = wid
        self.var_w_date.set(w["date"])
        self.var_w_type.set(w["workout_type"])
        self.var_w_exercise.set(w["exercise"])
        self.var_w_duration.set(str(w["duration"]))
        self.var_w_sets.set(str(w["sets"]))
        self.var_w_reps.set(str(w["reps"]))
        self.var_w_distance.set(str(w["distance"]))
        self.var_w_calories.set(str(w["calories"]))

    def update_workout(self):
        if self.selected_workout_id is None:
            messagebox.showwarning("Выбор записи", "Выберите тренировку в таблице для редактирования.")
            return
        w = self.get_workout_by_id(self.selected_workout_id)
        if not w:
            return
        data = self.validate_workout_form()
        if not data:
            return

        w.update(data)
        self.save_workouts_data()
        self.clear_workout_form()
        self.refresh_all_views()
        messagebox.showinfo("Обновлено", f"Тренировка №{w['id']} успешно обновлена.")

    def delete_workout(self):
        if self.selected_workout_id is None:
            messagebox.showwarning("Выбор записи", "Выберите тренировку в таблице для удаления.")
            return
        w = self.get_workout_by_id(self.selected_workout_id)
        if not w:
            return

        if not messagebox.askyesno("Подтверждение удаления", f"Удалить тренировку №{w['id']} «{w['exercise']}» от {w['date']}?"):
            return

        self.workouts = [item for item in self.workouts if item["id"] != w["id"]]
        self.save_workouts_data()
        self.clear_workout_form()
        self.refresh_all_views()

    def clear_workout_form(self):
        self.selected_workout_id = None
        self.var_w_date.set(date.today().strftime("%Y-%m-%d"))
        self.var_w_type.set(WORKOUT_TYPES[0])
        self.var_w_exercise.set("")
        self.var_w_duration.set("")
        self.var_w_sets.set("0")
        self.var_w_reps.set("0")
        self.var_w_distance.set("0")
        self.var_w_calories.set("0")
        for item in self.tree.selection():
            self.tree.selection_remove(item)

    def clear_all_workouts(self):
        if not self.workouts:
            messagebox.showinfo("История пуста", "Записи тренировок отсутствуют.")
            return
        if not messagebox.askyesno("Очистка истории", "Вы уверены, что хотите удалить ВСЮ историю тренировок?"):
            return
        self.workouts = []
        self.save_workouts_data()
        self.clear_workout_form()
        self.refresh_all_views()

    # ==================== ПОИСК, ФИЛЬТРАЦИЯ, СОРТИРОВКА И СТАТИСТИКА ====================

    def reset_search_only(self):
        self.var_search_ex.set("")
        self.refresh_workouts_tree()

    def reset_all_filters(self):
        self.var_search_ex.set("")
        self.var_flt_type.set("Все виды")
        self.var_flt_date.set("")
        self.var_flt_min_dur.set("")
        self.var_flt_min_cal.set("")
        self.refresh_workouts_tree()

    def sort_workouts(self, field: str):
        rev = self.sort_state.get(field, False)
        self.sort_state[field] = not rev
        if field == "date":
            self.workouts.sort(key=lambda w: w["date"], reverse=rev)
        else:
            self.workouts.sort(key=lambda w: float(w[field]), reverse=rev)
        self.refresh_workouts_tree()

    def refresh_all_views(self):
        self.refresh_workouts_tree()
        self.update_statistics()

    def refresh_workouts_tree(self):
        q = self.var_search_ex.get().strip().lower()
        flt_type = self.var_flt_type.get()
        flt_date = self.var_flt_date.get().strip()
        min_dur_s = self.var_flt_min_dur.get().strip().replace(",", ".")
        min_cal_s = self.var_flt_min_cal.get().strip().replace(",", ".")

        try:
            min_dur = float(min_dur_s) if min_dur_s else None
            min_cal = float(min_cal_s) if min_cal_s else None
        except ValueError:
            messagebox.showerror("Ошибка фильтра", "Минимальная длительность и калории должны быть числами.")
            return

        for item in self.tree.get_children():
            self.tree.delete(item)

        for w in self.workouts:
            if q and q not in w["exercise"].lower():
                continue
            if flt_type != "Все виды" and w["workout_type"] != flt_type:
                continue
            if flt_date and w["date"] != flt_date:
                continue
            if min_dur is not None and w["duration"] < min_dur:
                continue
            if min_cal is not None and w["calories"] < min_cal:
                continue

            self.tree.insert(
                "",
                "end",
                values=(
                    w["id"],
                    w["date"],
                    w["workout_type"],
                    w["exercise"],
                    f"{w['duration']:.1f}",
                    w["sets"],
                    w["reps"],
                    f"{w['distance']:.2f}",
                    f"{w['calories']:.1f}",
                )
            )

    def get_current_week_workouts_count(self) -> int:
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        cnt = 0
        for w in self.workouts:
            try:
                wd = datetime.strptime(w["date"], "%Y-%m-%d").date()
                if week_start <= wd <= week_end:
                    cnt += 1
            except ValueError:
                pass
        return cnt

    def update_statistics(self):
        cnt = len(self.workouts)
        total_dur = sum(w["duration"] for w in self.workouts)
        avg_dur = (total_dur / cnt) if cnt > 0 else 0.0
        total_dist = sum(w["distance"] for w in self.workouts)
        total_cal = sum(w["calories"] for w in self.workouts)

        self.lbl_st_count.config(text=f"Тренировок: {cnt}")
        self.lbl_st_dur.config(text=f"Общая / ср. длит.: {total_dur:.1f} / {avg_dur:.1f} мин")
        self.lbl_st_dist.config(text=f"Расстояние: {total_dist:.2f} км")
        self.lbl_st_cal.config(text=f"Калории: {total_cal:.1f} ккал")

        bmi, bmi_cat = self.calculate_bmi_info()
        if bmi is not None:
            self.lbl_bmi.config(text=f"ИМТ: {bmi:.2f} ({bmi_cat})")
        else:
            self.lbl_bmi.config(text="ИМТ: заполните рост и вес")

        target = max(1, self.user_profile.get("weekly_target", 3))
        week_done = self.get_current_week_workouts_count()
        pct = min(100.0, round((week_done / target) * 100.0, 1))
        self.pb_weekly["value"] = pct
        self.lbl_weekly_progress.config(
            text=f"Прогресс за текущую неделю: {week_done} / {target} тренировок ({pct:.0f}%)"
        )

    def open_detailed_stats_window(self):
        win = tk.Toplevel(self.root)
        win.title("Подробная статистика активности")
        win.geometry("540x430")
        win.resizable(False, False)

        box = ttk.Frame(win, padding=16)
        box.pack(fill="both", expand=True)

        u = self.user_profile
        bmi, bmi_cat = self.calculate_bmi_info()
        bmi_str = f"{bmi:.2f} ({bmi_cat})" if bmi is not None else "Не рассчитан"

        cnt = len(self.workouts)
        total_dur = sum(w["duration"] for w in self.workouts)
        avg_dur = (total_dur / cnt) if cnt > 0 else 0.0
        total_dist = sum(w["distance"] for w in self.workouts)
        total_cal = sum(w["calories"] for w in self.workouts)

        if self.workouts:
            popular_type, pop_count = Counter(w["workout_type"] for w in self.workouts).most_common(1)[0]
            popular_str = f"{popular_type} ({pop_count} раз)"
        else:
            popular_str = "Нет данных"

        ttk.Label(box, text="Сводный отчёт пользователя", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))

        report_text = (
            f"Ф.И.О.: {u['fio'] or 'Не указано'}\n"
            f"Возраст: {u['age'] if u['age'] > 0 else '—'}  |  Пол: {u['gender']}\n"
            f"Рост: {u['height_cm']} см  |  Вес: {u['weight_kg']} кг\n"
            f"Цель тренировок: {u['goal']}\n"
            f"Индекс массы тела (ИМТ): {bmi_str}\n"
            f"{'-' * 56}\n"
            f"Всего проведено тренировок: {cnt}\n"
            f"Самый популярный вид тренировки: {popular_str}\n"
            f"Общая продолжительность: {total_dur:.1f} мин (средняя: {avg_dur:.1f} мин)\n"
            f"Суммарное расстояние: {total_dist:.2f} км\n"
            f"Суммарный расход калорий: {total_cal:.1f} ккал\n"
            f"Выполнение недельной цели: {self.get_current_week_workouts_count()} из {u['weekly_target']} тренировок"
        )
        ttk.Label(box, text=report_text, font=("Segoe UI", 10), justify="left").pack(anchor="w", pady=(0, 14))
        ttk.Button(box, text="Закрыть", command=win.destroy).pack(anchor="e")


if __name__ == "__main__":
    root = tk.Tk()
    app = FitnessTrackerApp(root)
    root.mainloop()
