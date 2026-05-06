"""
=====================================================================
  STUDENT RECORD SYSTEM (Desktop Edition)
  Author  : Princess Zyra Joyce U. Lagmay (Enhanced Implementation)
  Language: Python 3.x (Tkinter GUI + SQLite Database)
  Purpose : Final Project - Student Record Management System
=====================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import os
import random
import re

# ── Constants & Theme Colors ──────────────────────────────────────────
is_dark_mode = False

BG_MAIN       = "#E8F5E9"
BG_SIDEBAR    = "#1B4332"
BG_CARD       = "#FFFFFF"
BG_HEADER     = "#2D6A4F"
BG_BUTTON_PRI = "#2D6A4F"
BG_BUTTON_SEC = "#40916C"
BG_BUTTON_DEL = "#C0392B"
BG_BUTTON_CAN = "#95A5A6"
BG_INPUT      = "#FFFFFF"
BORDER_COLOR  = "#A7D7C5"

TXT_HEADER    = "#FFFFFF"
TXT_DARK      = "#1A1A2E"
TXT_MUTED     = "#6C757D"
TXT_PASS      = "#155724"
TXT_FAIL      = "#721C24"
BG_PASS       = "#D4EDDA"
BG_FAIL       = "#F8D7DA"
TXT_REQUIRED  = "#E74C3C"

def apply_theme(dark=False):
    global BG_MAIN, BG_CARD, TXT_DARK, TXT_MUTED, BG_INPUT, BORDER_COLOR
    if dark:
        BG_MAIN       = "#121212"
        BG_CARD       = "#1E1E1E"
        TXT_DARK      = "#FFFFFF"
        TXT_MUTED     = "#A0A0A0"
        BG_INPUT      = "#2C2C2C"
        BORDER_COLOR  = "#333333"
    else:
        BG_MAIN       = "#E8F5E9"
        BG_CARD       = "#FFFFFF"
        TXT_DARK      = "#1A1A2E"
        TXT_MUTED     = "#6C757D"
        BG_INPUT      = "#FFFFFF"
        BORDER_COLOR  = "#A7D7C5"

SUBJECTS = ["Math", "Science", "English", "Filipino", "MAPEH"]
GRADE_COMPONENTS = ["Prelim", "Midterm", "Final"]
PASSING_GRADE = 75.0

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "students.db")


# ─────────────────────────────────────────────────────────────────────
# DATABASE LAYER
# ─────────────────────────────────────────────────────────────────────
class Database:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        cur = self.conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                course TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS grades (
                                                  student_id TEXT NOT NULL,
                                                  subject TEXT NOT NULL,
                                                  prelim REAL DEFAULT 0,
                                                  midterm REAL DEFAULT 0,
                                                  final REAL DEFAULT 0,
                                                  average REAL DEFAULT 0,
                                                  remarks TEXT DEFAULT 'N/A',
                                                  PRIMARY KEY (student_id,subject),
                FOREIGN KEY (student_id) REFERENCES students(id)
            )
        """)
        self.conn.commit()

    def add_student(self, sid: str, name: str, course: str) -> bool:
        try:
            self.conn.execute("INSERT INTO students VALUES (?, ?, ?)", (sid, name, course))
            for subj in SUBJECTS:
                self.conn.execute("INSERT OR IGNORE INTO grades VALUES (?,?,0,0,0,0,'N/A')", (sid, subj))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_all_students(self) -> list:
        rows = self.conn.execute("SELECT * FROM students ORDER BY full_name").fetchall()
        return [dict(r) for r in rows]

    def get_student(self, sid: str):
        row = self.conn.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
        return dict(row) if row else None

    def update_student(self, sid: str, name: str, course: str):
        self.conn.execute("UPDATE students SET full_name=?, course=? WHERE id=?", (name, course, sid))
        self.conn.commit()

    def delete_student(self, sid: str):
        self.conn.execute("DELETE FROM grades WHERE student_id=?", (sid,))
        self.conn.execute("DELETE FROM students WHERE id=?", (sid,))
        self.conn.commit()

    def get_grades(self, sid: str) -> list:
        rows = self.conn.execute("SELECT * FROM grades WHERE student_id=? ORDER BY subject", (sid,)).fetchall()
        return [dict(r) for r in rows]

    def save_grade(self, sid: str, subject: str, prelim: float, midterm: float, final: float):
        avg = round((prelim + midterm + final) / 3, 2)
        remarks = "Pass" if avg >= PASSING_GRADE else "Fail"
        self.conn.execute("""
            INSERT INTO grades (student_id, subject, prelim, midterm, final, average, remarks)
            VALUES (?,?,?,?,?,?,?)
            ON CONFLICT(student_id, subject) DO UPDATE SET
                prelim=excluded.prelim, midterm=excluded.midterm,
                final=excluded.final, average=excluded.average, remarks=excluded.remarks
        """, (sid, subject, prelim, midterm, final, avg, remarks))
        self.conn.commit()

    def search_students(self, query: str) -> list:
        q = f"%{query}%"
        rows = self.conn.execute(
            "SELECT * FROM students WHERE full_name LIKE ? OR id LIKE ? ORDER BY full_name", (q, q)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_summary(self) -> dict:
        total = self.conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        # Calculate overall student statuses instead of counting individual subject passes/fails
        rows = self.conn.execute("""
            SELECT student_id, AVG(average) as overall
            FROM grades
            WHERE remarks != 'N/A' AND average > 0
            GROUP BY student_id
        """).fetchall()

        passed_count = sum(1 for r in rows if r["overall"] >= PASSING_GRADE)
        failed_count = sum(1 for r in rows if r["overall"] < PASSING_GRADE)

        return {"total": total, "passed": passed_count, "failed": failed_count}

    def close(self):
        self.conn.close()


# ─────────────────────────────────────────────────────────────────────
# UTILITY FUNCTIONS
# ─────────────────────────────────────────────────────────────────────
def generate_student_id() -> str:
    return "S" + str(random.randint(1000000, 9999999))

def validate_name(name: str) -> bool:
    return bool(re.match(r"^[A-Za-z\s.\-]{2,60}$", name.strip()))

def validate_grade(value: str) -> bool:
    try:
        g = float(value)
        return 0.0 <= g <= 100.0
    except ValueError:
        return False


# ─────────────────────────────────────────────────────────────────────
# MAIN APPLICATION WINDOW
# ─────────────────────────────────────────────────────────────────────
class StudentRecordApp(tk.Tk):
    COURSES = [
        "BS Computer Science", "BS Information Technology", "BS Education",
        "BS Nursing", "BS Business Administration", "AB Communication",
        "BS Criminology", "BS Engineering"
    ]

    def __init__(self):
        super().__init__()
        apply_theme(is_dark_mode) # Initialize Theme First
        self.title("Student Record System - Desktop Edition")
        # PC Geometry Adjustments
        self.geometry("900x750")
        self.minsize(800, 700)
        self.configure(bg=BG_MAIN)
        self.resizable(True, True)

        self.db = Database(DB_PATH)
        self.selected_student_id = None

        self.container = tk.Frame(self, bg=BG_MAIN)
        self.container.pack(fill="both", expand=True)

        self.screens = {}
        self._build_screens()
        self.show_screen("dashboard")

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_screens(self):
        for name, cls in [
            ("dashboard", DashboardScreen),
            ("add_student", AddStudentScreen),
            ("add_grades", AddGradesScreen),
            ("search", SearchScreen),
            ("edit_student", EditStudentScreen),
            ("report", ReportScreen),
            ("settings", SettingsScreen)
        ]:
            frame = cls(self.container, self)
            frame.place(x=0, y=0, relwidth=1, relheight=1)
            self.screens[name] = frame

    def rebuild_all_screens(self):
        # Used for applying Dark Mode properly without restart
        for child in self.container.winfo_children():
            child.destroy()
        self.screens.clear()
        self.configure(bg=BG_MAIN)
        self.container.configure(bg=BG_MAIN)
        self._build_screens()
        self.show_screen("settings")

    def show_screen(self, name: str):
        screen = self.screens[name]
        screen.tkraise()
        if hasattr(screen, "on_show"):
            screen.on_show()

    def _on_close(self):
        self.db.close()
        self.destroy()


# ─────────────────────────────────────────────────────────────────────
# BASE SCREEN CLASS
# ─────────────────────────────────────────────────────────────────────
class BaseScreen(tk.Frame):
    def __init__(self, parent, app: StudentRecordApp):
        super().__init__(parent, bg=BG_MAIN)
        self.app = app


# ─────────────────────────────────────────────────────────────────────
# SCREEN 1 — DASHBOARD (Wireframe Matched for PC)
# ─────────────────────────────────────────────────────────────────────
class DashboardScreen(BaseScreen):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._build()

    def _build(self):
        # ── Header ─────────────────────────────────────────────────
        header = tk.Frame(self, bg=BG_HEADER, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        # Student icon + title on the left
        left_frame = tk.Frame(header, bg=BG_HEADER)
        left_frame.pack(side="left", padx=20, pady=10)
        tk.Label(left_frame, text="👤", font=("Segoe UI Emoji", 16),
                 bg=BG_HEADER, fg=TXT_HEADER).pack(side="left", padx=(0, 8))
        tk.Label(left_frame, text="STUDENT RECORDS", font=("Arial", 16, "bold"),
                 fg=TXT_HEADER, bg=BG_HEADER).pack(side="left")

        # Icons on the right
        icon_frame = tk.Frame(header, bg=BG_HEADER)
        icon_frame.pack(side="right", padx=20)

        ham_btn = tk.Label(icon_frame, text="☰", font=("Arial", 18, "bold"),
                           bg=BG_HEADER, fg=TXT_HEADER, cursor="hand2")
        ham_btn.pack(side="left", padx=5)
        ham_btn.bind("<Button-1>", self._show_hamburger_menu)

        # ── Main Content Container (Centered) ──────────────────────
        # We use a container frame so the 2x2 grid doesn't stretch infinitely wide on a huge monitor
        content_wrapper = tk.Frame(self, bg=BG_MAIN)
        content_wrapper.pack(fill="both", expand=True)

        content = tk.Frame(content_wrapper, bg=BG_MAIN, width=700)
        content.pack(fill="both", expand=True, padx=40, pady=(10, 0))

        # ── Navigation Grid (2x2 as requested) ─────────────────────
        nav_frame = tk.Frame(content, bg=BG_MAIN)
        nav_frame.pack(fill="x", pady=(0, 8))

        nav_buttons = [
            ("👤+", "ADD STUDENT", "add_student"),
            ("📝", "ADD GRADES", "add_grades"),
            ("🔍", "SEARCH\nRECORDS", "search"),
            ("📊", "GENERATE\nREPORT", "report"),
        ]

        for i, (icon, text, target) in enumerate(nav_buttons):
            row, col = i // 2, i % 2
            nav_frame.columnconfigure(col, weight=1)
            btn_frame = tk.Frame(nav_frame, bg=BG_CARD, relief="solid", bd=1,
                                 highlightthickness=1, highlightbackground=BORDER_COLOR)
            btn_frame.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")

            inner = tk.Frame(btn_frame, bg=BG_CARD, cursor="hand2")
            inner.pack(expand=True, fill="both", padx=15, pady=15)

            tk.Label(inner, text=icon, font=("Segoe UI Emoji", 32),
                     bg=BG_CARD, fg=BG_HEADER).pack()
            tk.Label(inner, text=text, font=("Arial", 11, "bold"),
                     bg=BG_CARD, fg=TXT_DARK, justify="center").pack(pady=(10, 0))

            self._bind_click(inner, lambda t=target: self.app.show_screen(t))
            self._bind_click(btn_frame, lambda t=target: self.app.show_screen(t))

        # ── Quick Access ───────────────────────────────────────────
        qa_label = tk.Label(content, text="QUICK ACCESS", font=("Arial", 11, "bold"),
                            fg=TXT_MUTED, bg=BG_MAIN, anchor="w")
        qa_label.pack(fill="x", pady=(3, 3), padx=10)

        qa_outer = tk.Frame(content, bg=BG_CARD, relief="solid", bd=1, height=160)
        qa_outer.pack(fill="x", padx=10, pady=(0, 8))
        qa_outer.pack_propagate(False)

        qa_canvas = tk.Canvas(qa_outer, bg=BG_CARD, highlightthickness=0)
        qa_scrollbar = ttk.Scrollbar(qa_outer, orient="vertical", command=qa_canvas.yview)
        self.quick_access_frame = tk.Frame(qa_canvas, bg=BG_CARD)

        self.quick_access_frame.bind(
            "<Configure>",
            lambda e: qa_canvas.configure(scrollregion=qa_canvas.bbox("all"))
        )
        qa_canvas.create_window((0, 0), window=self.quick_access_frame, anchor="nw")
        qa_canvas.configure(yscrollcommand=qa_scrollbar.set)

        qa_scrollbar.pack(side="right", fill="y")
        qa_canvas.pack(side="left", fill="both", expand=True)

        def _qa_mousewheel(event):
            qa_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        qa_canvas.bind("<MouseWheel>", _qa_mousewheel)
        self.quick_access_frame.bind("<MouseWheel>", _qa_mousewheel)

        # ── Stats Bar (Bottom) ─────────────────────────────────────
        stats_frame = tk.Frame(content, bg=BG_CARD, relief="solid", bd=1)
        stats_frame.pack(fill="x", padx=10, pady=(0, 6))

        self.stat_vars = {}
        self.canvas_gauges = {}
        stats_inner = tk.Frame(stats_frame, bg=BG_CARD)
        stats_inner.pack(fill="x", padx=20, pady=8)

        for key, label, color in [
            ("total", "Total\nStudents", BG_HEADER),
            ("passed", "Total\nPassed", "#27AE60"),
            ("failed", "Total\nFailed", "#E74C3C"),
        ]:
            col = tk.Frame(stats_inner, bg=BG_CARD)
            col.pack(side="left", expand=True, fill="x")

            # Gauge-like circle with text inside
            canvas = tk.Canvas(col, width=70, height=50, bg=BG_CARD, highlightthickness=0)
            canvas.pack()
            # Draw an arc (semi-circle)
            canvas.create_arc(10, 10, 60, 60, start=0, extent=180, outline=color, width=5, style=tk.ARC)

            # The value inside the gauge
            val_id = canvas.create_text(35, 35, text="0", font=("Arial", 14, "bold"), fill=TXT_DARK)
            self.canvas_gauges[key] = (canvas, val_id)

            tk.Label(col, text=label, font=("Arial", 9, "bold"),
                     fg=TXT_MUTED, bg=BG_CARD, justify="center").pack()

        # ── Bottom Navigation Bar ──────────────────────────────────
        bottom_nav = tk.Frame(self, bg=BG_CARD, height=60)
        bottom_nav.pack(fill="x", side="bottom")
        bottom_nav.pack_propagate(False)

        for icon, target in [("🏠", "dashboard"), ("🔍", "search"), ("⚙", "settings")]:
            btn = tk.Label(bottom_nav, text=icon, font=("Segoe UI Emoji", 20),
                           bg=BG_CARD, fg=BG_HEADER if target == "dashboard" else TXT_MUTED,
                           cursor="hand2" if target else "arrow")
            btn.pack(side="left", expand=True, pady=10)
            if target:
                btn.bind("<Button-1>", lambda e, t=target: self.app.show_screen(t))

    def _show_hamburger_menu(self, event):
        menu = tk.Menu(self, tearoff=0, bg=BG_CARD, fg=TXT_DARK)
        menu.add_command(label="About System", command=lambda: messagebox.showinfo("About", "Student Record Management System\nDesktop Edition V2.0"))
        menu.add_command(label="Refresh Database", command=self.on_show)
        menu.add_separator()
        menu.add_command(label="Exit App", command=self.app.destroy)
        menu.tk_popup(event.x_root, event.y_root)

    def _bind_click(self, widget, command):
        widget.bind("<Button-1>", lambda e: command())
        for child in widget.winfo_children():
            self._bind_click(child, command)

    def _go_edit(self, sid):
        self.app.selected_student_id = sid
        self.app.show_screen("edit_student")

    def on_show(self):
        summary = self.app.db.get_summary()

        # Update canvas texts
        self.canvas_gauges["total"][0].itemconfig(self.canvas_gauges["total"][1], text=str(summary["total"]))
        self.canvas_gauges["passed"][0].itemconfig(self.canvas_gauges["passed"][1], text=str(summary["passed"]))
        self.canvas_gauges["failed"][0].itemconfig(self.canvas_gauges["failed"][1], text=str(summary["failed"]))

        # Refresh quick access
        for w in self.quick_access_frame.winfo_children():
            w.destroy()

        students = self.app.db.get_all_students()
        if not students:
            tk.Label(self.quick_access_frame, text="No students yet",
                     font=("Arial", 11), fg=TXT_MUTED, bg=BG_CARD).pack(pady=30)
        else:
            for s in students:
                row = tk.Frame(self.quick_access_frame, bg=BG_CARD, cursor="hand2")
                row.pack(fill="x", padx=15, pady=10)

                tk.Label(row, text="👤", font=("Segoe UI Emoji", 14),
                         bg=BG_CARD, cursor="hand2").pack(side="left")

                info = tk.Frame(row, bg=BG_CARD, cursor="hand2")
                info.pack(side="left", fill="x", expand=True, padx=15)
                tk.Label(info, text=s["full_name"], font=("Arial", 11, "bold"),
                         fg=TXT_DARK, bg=BG_CARD, anchor="w", cursor="hand2").pack(fill="x")
                tk.Label(info, text=f"ID: {s['id']}", font=("Arial", 9),
                         fg=TXT_MUTED, bg=BG_CARD, anchor="w", cursor="hand2").pack(fill="x")

                tk.Label(row, text="EDIT ✏", font=("Arial", 9, "bold"),
                         fg=TXT_MUTED, bg=BG_CARD, cursor="hand2").pack(side="right")

                # Make the row routing to edit student functional
                self._bind_click(row, lambda t=s["id"]: self._go_edit(t))


# ─────────────────────────────────────────────────────────────────────
# SCREEN 2 — ADD STUDENT
# ─────────────────────────────────────────────────────────────────────
class AddStudentScreen(BaseScreen):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._build()

    def _build(self):
        self._create_header("ADD STUDENT")
        content = tk.Frame(self, bg=BG_MAIN)
        content.pack(fill="both", expand=True, padx=40, pady=30)

        card = tk.Frame(content, bg=BG_CARD, relief="solid", bd=1)
        card.pack(fill="both", expand=True, padx=100) # Centered card layout

        tk.Label(card, text="NEW STUDENT REGISTRATION", font=("Arial", 14, "bold"),
                 fg=BG_HEADER, bg=BG_CARD).pack(pady=(30, 20))

        form = tk.Frame(card, bg=BG_CARD)
        form.pack(fill="x", padx=50, pady=10)

        # Full Name
        tk.Label(form, text="Full Name", font=("Arial", 11),
                 fg=TXT_MUTED, bg=BG_CARD, anchor="w").pack(fill="x")
        self.name_var = tk.StringVar()
        name_entry = tk.Entry(form, textvariable=self.name_var, font=("Arial", 12),
                              relief="solid", bd=1, bg=BG_INPUT, fg=TXT_DARK)
        name_entry.pack(fill="x", pady=(5, 0), ipady=8)

        self.name_err = tk.Label(form, text="*Valid Full Name Required*", font=("Arial", 9),
                                 fg=TXT_REQUIRED, bg=BG_CARD, anchor="w")
        self.name_err.pack(fill="x")
        self.name_err.pack_forget()

        # Student ID
        tk.Label(form, text="Student ID", font=("Arial", 11),
                 fg=TXT_MUTED, bg=BG_CARD, anchor="w").pack(fill="x", pady=(15, 0))
        self.sid_var = tk.StringVar(value=generate_student_id())
        sid_frame = tk.Frame(form, bg=BG_CARD)
        sid_frame.pack(fill="x", pady=(5, 0))
        sid_entry = tk.Entry(sid_frame, textvariable=self.sid_var, font=("Arial", 12),
                             relief="solid", bd=1, bg="#F0F0F0", state="readonly")
        sid_entry.pack(side="left", fill="x", expand=True, ipady=8)
        regen_btn = tk.Button(sid_frame, text="↻ Generate", font=("Arial", 10),
                              bg=BG_HEADER, fg=TXT_HEADER, relief="flat", cursor="hand2",
                              command=lambda: self.sid_var.set(generate_student_id()))
        regen_btn.pack(side="right", padx=(10, 0), ipady=6, ipadx=10)

        # Course
        tk.Label(form, text="Course Curriculum", font=("Arial", 11),
                 fg=TXT_MUTED, bg=BG_CARD, anchor="w").pack(fill="x", pady=(15, 0))
        self.course_var = tk.StringVar(value="Course selection")
        course_combo = ttk.Combobox(form, textvariable=self.course_var,
                                    values=self.app.COURSES, state="readonly",
                                    font=("Arial", 11))
        course_combo.pack(fill="x", pady=(5, 0), ipady=8)
        self.course_err = tk.Label(form, text="*Course Required*", font=("Arial", 9),
                                   fg=TXT_REQUIRED, bg=BG_CARD, anchor="w")
        self.course_err.pack(fill="x")
        self.course_err.pack_forget()

        # Buttons
        btn_frame = tk.Frame(card, bg=BG_CARD)
        btn_frame.pack(pady=40)

        submit_btn = tk.Button(btn_frame, text="SUBMIT REGISTRATION", font=("Arial", 11, "bold"),
                               bg=BG_HEADER, fg=TXT_HEADER, relief="flat", cursor="hand2",
                               command=self._submit, width=22, pady=12)
        submit_btn.pack(side="left", padx=10)

        cancel_btn = tk.Button(btn_frame, text="CANCEL", font=("Arial", 11, "bold"),
                               bg=BG_CARD, fg=TXT_DARK, relief="solid", bd=1, cursor="hand2",
                               command=self._cancel, width=15, pady=12)
        cancel_btn.pack(side="left", padx=10)

    def _create_header(self, title):
        header = tk.Frame(self, bg=BG_HEADER, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        back_btn = tk.Button(header, text="◀ Back to Dashboard", font=("Arial", 12, "bold"),
                             bg=BG_SIDEBAR, fg=TXT_HEADER, relief="flat", cursor="hand2",
                             command=lambda: self.app.show_screen("dashboard"))
        back_btn.pack(side="left", padx=15, pady=12)
        tk.Label(header, text=f"|  {title}", font=("Arial", 14, "bold"),
                 fg=TXT_HEADER, bg=BG_HEADER).pack(side="left", padx=5)

    def _submit(self):
        name = self.name_var.get().strip()
        sid = self.sid_var.get().strip()
        course = self.course_var.get().strip()
        valid = True

        self.name_err.pack_forget()
        self.course_err.pack_forget()

        if not name or not validate_name(name):
            self.name_err.pack(fill="x")
            valid = False
        if course == "Course selection" or not course:
            self.course_err.pack(fill="x")
            valid = False
        if not valid: return

        if self.app.db.add_student(sid, name, course):
            messagebox.showinfo("Success", f"Student '{name}' registered successfully!\nID: {sid}")
            self._reset()
            self.app.show_screen("dashboard")
        else:
            messagebox.showerror("Error", "Student ID already exists.")

    def _cancel(self):
        self._reset()
        self.app.show_screen("dashboard")

    def _reset(self):
        self.name_var.set("")
        self.course_var.set("Course selection")
        self.sid_var.set(generate_student_id())
        self.name_err.pack_forget()
        self.course_err.pack_forget()


# ─────────────────────────────────────────────────────────────────────
# SCREEN 3 — ADD GRADES & COMPUTE
# ─────────────────────────────────────────────────────────────────────
class AddGradesScreen(BaseScreen):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.selected_id = None
        self.grade_entries = {}
        self.avg_vars = {}
        self.remark_labels = {}
        self._build()

    def _build(self):
        self._create_header("ADD GRADES & COMPUTE")
        content = tk.Frame(self, bg=BG_MAIN)
        content.pack(fill="both", expand=True, padx=40, pady=20)

        title_card = tk.Frame(content, bg=BG_HEADER)
        title_card.pack(fill="x")
        tk.Label(title_card, text="RECORD SUBJECT GRADES", font=("Arial", 13, "bold"),
                 fg=TXT_HEADER, bg=BG_HEADER).pack(pady=15, padx=20, anchor="w")

        sel_frame = tk.Frame(content, bg=BG_CARD, relief="solid", bd=1)
        sel_frame.pack(fill="x")

        sel_inner = tk.Frame(sel_frame, bg=BG_CARD)
        sel_inner.pack(fill="x", padx=20, pady=15)

        tk.Label(sel_inner, text="Select Registered Student:", font=("Arial", 11),
                 fg=TXT_MUTED, bg=BG_CARD).pack(side="left", padx=(0, 10))

        self.student_var = tk.StringVar()
        self.student_combo = ttk.Combobox(sel_inner, textvariable=self.student_var,
                                          state="readonly", font=("Arial", 11), width=40)
        self.student_combo.pack(side="left", fill="x", expand=True)
        self.student_combo.bind("<<ComboboxSelected>>", self._on_student_select)

        self.info_frame = tk.Frame(sel_frame, bg=BG_PASS)
        self.info_frame.pack(fill="x", padx=20, pady=(0, 20))
        self.info_label = tk.Label(self.info_frame, text="Awaiting Selection...",
                                   font=("Arial", 11, "bold"), fg=TXT_DARK, bg=BG_PASS)
        self.info_label.pack(pady=8)

        table_frame = tk.Frame(content, bg=BG_CARD, relief="solid", bd=1)
        table_frame.pack(fill="both", expand=True, pady=(20, 0))

        header_frame = tk.Frame(table_frame, bg=BG_HEADER)
        header_frame.pack(fill="x")

        cols = [("Subject", 200), ("Prelim", 120), ("Midterm", 120), ("Final", 120), ("Remarks", 120)]
        for text, width in cols:
            tk.Label(header_frame, text=text, font=("Arial", 11, "bold"),
                     fg=TXT_HEADER, bg=BG_HEADER, width=width // 10).pack(side="left", padx=5, pady=12)

        self.table_body = tk.Frame(table_frame, bg=BG_CARD)
        self.table_body.pack(fill="both", expand=True)

        for i, subj in enumerate(SUBJECTS):
            row_bg = "#F8FBF8" if (i % 2 == 0 and not is_dark_mode) else BG_CARD
            row = tk.Frame(self.table_body, bg=row_bg)
            row.pack(fill="x")

            tk.Label(row, text=subj, font=("Arial", 11, "bold"), fg=TXT_DARK,
                     bg=row_bg, width=19, anchor="w").pack(side="left", padx=15, pady=15)

            self.grade_entries[subj] = {}
            for comp in GRADE_COMPONENTS:
                var = tk.StringVar(value="0")
                entry = tk.Entry(row, textvariable=var, font=("Arial", 11), fg=TXT_DARK, bg=BG_INPUT,
                                 width=10, justify="center", relief="solid", bd=1)
                entry.pack(side="left", padx=12, pady=5)
                var.trace_add("write", lambda *_, s=subj: self._recompute(s))
                self.grade_entries[subj][comp] = var

            remark_lbl = tk.Label(row, text="N/A", font=("Arial", 10, "bold"),
                                  fg=TXT_MUTED, bg=BG_INPUT, width=10)
            remark_lbl.pack(side="left", padx=15, pady=5)
            self.remark_labels[subj] = remark_lbl

        btn_frame = tk.Frame(content, bg=BG_MAIN)
        btn_frame.pack(fill="x", pady=20)

        compute_btn = tk.Button(btn_frame, text="COMPUTE & UPDATE RECORDS", font=("Arial", 12, "bold"),
                                bg=BG_HEADER, fg=TXT_HEADER, relief="flat", cursor="hand2",
                                command=self._save_grades, pady=12)
        compute_btn.pack(fill="x")

    def _create_header(self, title):
        header = tk.Frame(self, bg=BG_HEADER, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        back_btn = tk.Button(header, text="◀ Back", font=("Arial", 12, "bold"),
                             bg=BG_SIDEBAR, fg=TXT_HEADER, relief="flat", cursor="hand2",
                             command=lambda: self.app.show_screen("dashboard"))
        back_btn.pack(side="left", padx=15, pady=12)
        tk.Label(header, text=f"|  {title}", font=("Arial", 14, "bold"),
                 fg=TXT_HEADER, bg=BG_HEADER).pack(side="left", padx=5)

    def on_show(self):
        students = self.app.db.get_all_students()
        names = [f"{s['full_name']} ({s['id']})" for s in students]
        self.student_combo["values"] = names
        self._student_map = {f"{s['full_name']} ({s['id']})": s["id"] for s in students}

        if self.app.selected_student_id:
            for k, v in self._student_map.items():
                if v == self.app.selected_student_id:
                    self.student_var.set(k)
                    self._load_grades(v)
                    self.info_label.config(text=f"Editing Grades For: {k}")
                    break
            self.app.selected_student_id = None
        else:
            self.student_var.set("")
            self.info_label.config(text="Awaiting Selection...")
            for subj in SUBJECTS:
                for comp in GRADE_COMPONENTS: self.grade_entries[subj][comp].set("0")
                self.remark_labels[subj].config(text="N/A", bg=BG_INPUT, fg=TXT_MUTED)

    def _on_student_select(self, event=None):
        key = self.student_var.get()
        sid = self._student_map.get(key)
        if sid:
            self.selected_id = sid
            self.info_label.config(text=f"Editing Grades For: {key}")
            self._load_grades(sid)

    def _load_grades(self, sid):
        rows = self.app.db.get_grades(sid)
        grade_by_subj = {r["subject"]: r for r in rows}
        for subj in SUBJECTS:
            row = grade_by_subj.get(subj, {})
            self.grade_entries[subj]["Prelim"].set(str(row.get("prelim", 0)))
            self.grade_entries[subj]["Midterm"].set(str(row.get("midterm", 0)))
            self.grade_entries[subj]["Final"].set(str(row.get("final", 0)))
            self._recompute(subj)

    def _recompute(self, subj):
        try:
            p = float(self.grade_entries[subj]["Prelim"].get() or 0)
            m = float(self.grade_entries[subj]["Midterm"].get() or 0)
            f = float(self.grade_entries[subj]["Final"].get() or 0)

            # Prevent N/A calculation if all inputs are strictly default 0
            if p == 0 and m == 0 and f == 0:
                self.remark_labels[subj].config(text="N/A", bg=BG_INPUT, fg=TXT_MUTED)
                return

            avg = round((p + m + f) / 3, 2)
            remarks = "Pass" if avg >= PASSING_GRADE else "Fail"

            lbl = self.remark_labels[subj]
            lbl.config(text=remarks)
            if remarks == "Pass":
                lbl.config(fg=TXT_PASS, bg=BG_PASS)
            else:
                lbl.config(fg=TXT_FAIL, bg=BG_FAIL)
        except ValueError:
            pass

    def _save_grades(self):
        if not self.selected_id:
            messagebox.showwarning("No Student", "Please select a student first.")
            return

        errors = []
        for subj in SUBJECTS:
            for comp in GRADE_COMPONENTS:
                val = self.grade_entries[subj][comp].get()
                if not validate_grade(val): errors.append(f"{subj} - {comp}")

        if errors:
            messagebox.showerror("Invalid Grades", "Please check entries for: " + ", ".join(errors))
            return

        for subj in SUBJECTS:
            p = float(self.grade_entries[subj]["Prelim"].get())
            m = float(self.grade_entries[subj]["Midterm"].get())
            f = float(self.grade_entries[subj]["Final"].get())
            self.app.db.save_grade(self.selected_id, subj, p, m, f)

        messagebox.showinfo("Saved", "Grades computed and updated successfully!")
        self.app.show_screen("dashboard")


# ─────────────────────────────────────────────────────────────────────
# SCREEN 4 — SEARCH & UPDATE
# ─────────────────────────────────────────────────────────────────────
class SearchScreen(BaseScreen):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._all_students = []
        self._sort_asc = True
        self._build()

    def _build(self):
        self._create_header("SEARCH & UPDATE")
        content = tk.Frame(self, bg=BG_MAIN)
        content.pack(fill="both", expand=True, padx=40, pady=20)

        title_card = tk.Frame(content, bg=BG_HEADER)
        title_card.pack(fill="x")
        tk.Label(title_card, text="DIRECTORY: FIND & EDIT STUDENTS", font=("Arial", 13, "bold"),
                 fg=TXT_HEADER, bg=BG_HEADER).pack(pady=15, padx=20, anchor="w")

        search_frame = tk.Frame(content, bg=BG_CARD, relief="solid", bd=1)
        search_frame.pack(fill="x")

        search_inner = tk.Frame(search_frame, bg=BG_CARD)
        search_inner.pack(fill="x", padx=20, pady=15)

        tk.Label(search_inner, text="🔍", font=("Segoe UI Emoji", 14), bg=BG_CARD).pack(side="left")

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._filter())
        search_entry = tk.Entry(search_inner, textvariable=self.search_var, fg=TXT_DARK, bg=BG_INPUT,
                                font=("Arial", 12), relief="solid", bd=1)
        search_entry.pack(side="left", fill="x", expand=True, padx=15, ipady=8)

        self.filter_btn = tk.Button(search_inner, text="Sort (A-Z) ↕", font=("Arial", 10, "bold"),
                                    bg=BG_SIDEBAR, fg=TXT_HEADER, relief="flat", cursor="hand2",
                                    command=self._toggle_sort, width=15)
        self.filter_btn.pack(side="right", ipady=5)

        list_frame = tk.Frame(content, bg=BG_CARD, relief="solid", bd=1)
        list_frame.pack(fill="both", expand=True, pady=(15, 0))

        self.canvas = tk.Canvas(list_frame, bg=BG_CARD, highlightthickness=0)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable = tk.Frame(self.canvas, bg=BG_CARD)

        self.scrollable.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.scrollable, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _create_header(self, title):
        header = tk.Frame(self, bg=BG_HEADER, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        back_btn = tk.Button(header, text="◀ Dashboard", font=("Arial", 12, "bold"),
                             bg=BG_SIDEBAR, fg=TXT_HEADER, relief="flat", cursor="hand2",
                             command=lambda: self.app.show_screen("dashboard"))
        back_btn.pack(side="left", padx=15, pady=12)
        tk.Label(header, text=f"|  {title}", font=("Arial", 14, "bold"),
                 fg=TXT_HEADER, bg=BG_HEADER).pack(side="left", padx=5)

    def on_show(self):
        self._all_students = self.app.db.get_all_students()
        self._filter() # apply sorting & query on show

    def _toggle_sort(self):
        self._sort_asc = not self._sort_asc
        self.filter_btn.config(text="Sort (A-Z) ↕" if self._sort_asc else "Sort (Z-A) ↕")
        self._filter()

    def _filter(self):
        query = self.search_var.get().strip().lower()
        if not query:
            filtered = list(self._all_students)
        else:
            filtered = [s for s in self._all_students
                        if query in s["full_name"].lower() or query in s["id"].lower()]

        filtered.sort(key=lambda x: x["full_name"], reverse=not self._sort_asc)
        self._render_list(filtered)

    def _render_list(self, students):
        for w in self.scrollable.winfo_children(): w.destroy()

        if not students:
            tk.Label(self.scrollable, text="No active records found.",
                     font=("Arial", 12), fg=TXT_MUTED, bg=BG_CARD).pack(pady=50)
            return

        for s in students:
            card = tk.Frame(self.scrollable, bg=BG_CARD, relief="solid", bd=1)
            card.pack(fill="x", padx=15, pady=8)

            inner = tk.Frame(card, bg=BG_CARD)
            inner.pack(fill="x", padx=20, pady=15)

            tk.Label(inner, text="👤", font=("Segoe UI Emoji", 20), bg=BG_CARD).pack(side="left")

            info = tk.Frame(inner, bg=BG_CARD)
            info.pack(side="left", fill="x", expand=True, padx=20)

            tk.Label(info, text=s["full_name"], font=("Arial", 13, "bold"),
                     fg=TXT_DARK, bg=BG_CARD, anchor="w").pack(fill="x")
            tk.Label(info, text=f"ID: {s['id']}  |  {s['course']}", font=("Arial", 10),
                     fg=TXT_MUTED, bg=BG_CARD, anchor="w").pack(fill="x")

            edit_btn = tk.Button(inner, text="✏ EDIT PROFILE", font=("Arial", 10, "bold"),
                                 bg=BG_HEADER, fg=TXT_HEADER, relief="flat", cursor="hand2",
                                 command=lambda sid=s["id"]: self._edit(sid), width=18, pady=8)
            edit_btn.pack(side="right", padx=10)

    def _edit(self, sid):
        self.app.selected_student_id = sid
        self.app.show_screen("edit_student")


# ─────────────────────────────────────────────────────────────────────
# SCREEN 5 — EDIT STUDENT
# ─────────────────────────────────────────────────────────────────────
class EditStudentScreen(BaseScreen):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.current_sid = None
        self._build()

    def _build(self):
        self._create_header("UPDATE STUDENT DETAILS")
        content = tk.Frame(self, bg=BG_MAIN)
        content.pack(fill="both", expand=True, padx=40, pady=20)

        card = tk.Frame(content, bg=BG_CARD, relief="solid", bd=1)
        card.pack(fill="both", expand=True)

        tk.Label(card, text="MANAGE STUDENT INFORMATION", font=("Arial", 13, "bold"),
                 fg=BG_HEADER, bg=BG_CARD).pack(pady=(20, 15))

        form = tk.Frame(card, bg=BG_CARD)
        form.pack(fill="x", padx=40)

        tk.Label(form, text="Full Name", font=("Arial", 11),
                 fg=TXT_MUTED, bg=BG_CARD, anchor="w").pack(fill="x")
        self.name_var = tk.StringVar()
        tk.Entry(form, textvariable=self.name_var, font=("Arial", 12), fg=TXT_DARK, bg=BG_INPUT,
                 relief="solid", bd=1).pack(fill="x", pady=(5, 15), ipady=6)

        tk.Label(form, text="System ID (Read Only)", font=("Arial", 11),
                 fg=TXT_MUTED, bg=BG_CARD, anchor="w").pack(fill="x")
        self.sid_var = tk.StringVar()
        sid_entry = tk.Entry(form, textvariable=self.sid_var, font=("Arial", 12),
                             relief="solid", bd=1, state="readonly", bg="#F0F0F0")
        sid_entry.pack(fill="x", pady=(5, 15), ipady=6)

        tk.Label(form, text="Assigned Course", font=("Arial", 11),
                 fg=TXT_MUTED, bg=BG_CARD, anchor="w").pack(fill="x")
        self.course_var = tk.StringVar()
        ttk.Combobox(form, textvariable=self.course_var, values=self.app.COURSES,
                     state="readonly", font=("Arial", 12)).pack(fill="x", pady=(5, 20), ipady=6)

        self.grade_frame = tk.Frame(card, bg=BG_CARD)
        self.grade_frame.pack(fill="x", padx=40, pady=10)

        hdr = tk.Frame(self.grade_frame, bg=BG_HEADER)
        hdr.pack(fill="x")
        cols = [("Subject", 20), ("Prelim", 10), ("Midterm", 10), ("Final", 10), ("Remarks", 15)]
        for text, width in cols:
            tk.Label(hdr, text=text, font=("Arial", 10, "bold"),
                     fg=TXT_HEADER, bg=BG_HEADER, width=width).pack(side="left", padx=2, pady=8)

        self.grade_body = tk.Frame(self.grade_frame, bg=BG_CARD)
        self.grade_body.pack(fill="x")

        btn_frame = tk.Frame(card, bg=BG_CARD)
        btn_frame.pack(pady=25)

        tk.Button(btn_frame, text="SAVE CHANGES", font=("Arial", 11, "bold"),
                  bg=BG_BUTTON_PRI, fg=TXT_HEADER, relief="flat", cursor="hand2",
                  command=self._save, width=20, pady=10).pack(side="left", padx=15)

        tk.Button(btn_frame, text="DELETE RECORD", font=("Arial", 11, "bold"),
                  bg=BG_BUTTON_DEL, fg=TXT_HEADER, relief="flat", cursor="hand2",
                  command=self._delete, width=20, pady=10).pack(side="left", padx=15)

    def _create_header(self, title):
        header = tk.Frame(self, bg=BG_HEADER, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        back_btn = tk.Button(header, text="◀ Search Directory", font=("Arial", 12, "bold"),
                             bg=BG_SIDEBAR, fg=TXT_HEADER, relief="flat", cursor="hand2",
                             command=lambda: self.app.show_screen("search"))
        back_btn.pack(side="left", padx=15, pady=12)
        tk.Label(header, text=f"|  {title}", font=("Arial", 14, "bold"),
                 fg=TXT_HEADER, bg=BG_HEADER).pack(side="left", padx=5)

    def on_show(self):
        sid = self.app.selected_student_id
        if not sid: return
        self.current_sid = sid
        student = self.app.db.get_student(sid)
        if not student:
            self.app.show_screen("search")
            return

        self.name_var.set(student["full_name"])
        self.sid_var.set(student["id"])
        self.course_var.set(student["course"])

        for w in self.grade_body.winfo_children(): w.destroy()

        grades = self.app.db.get_grades(sid)
        for i, g in enumerate(grades):
            row_bg = "#F8FBF8" if (i % 2 == 0 and not is_dark_mode) else BG_CARD
            row = tk.Frame(self.grade_body, bg=row_bg)
            row.pack(fill="x")

            for val, w in [(g["subject"], 20), (g["prelim"], 10), (g["midterm"], 10), (g["final"], 10)]:
                tk.Label(row, text=str(val), font=("Arial", 10),
                         fg=TXT_DARK, bg=row_bg, width=w).pack(side="left", padx=2, pady=6)

            rem = g["remarks"]
            if rem == "N/A":
                tk.Label(row, text="N/A", font=("Arial", 9, "bold"), fg=TXT_MUTED, bg=BG_INPUT, width=15).pack(side="left", padx=2, pady=6)
            else:
                rem_bg = BG_PASS if rem == "Pass" else BG_FAIL
                rem_fg = TXT_PASS if rem == "Pass" else TXT_FAIL
                tk.Label(row, text=rem, font=("Arial", 9, "bold"),
                         fg=rem_fg, bg=rem_bg, width=15).pack(side="left", padx=2, pady=6)

    def _save(self):
        name = self.name_var.get().strip()
        course = self.course_var.get().strip()

        if not validate_name(name):
            messagebox.showwarning("Invalid", "Please provide a valid full name.")
            return

        self.app.db.update_student(self.current_sid, name, course)
        messagebox.showinfo("Saved", "Student details updated successfully!")
        self.app.show_screen("search")

    def _delete(self):
        if messagebox.askyesno("Confirm Deletion", f"Permanently delete student record for '{self.name_var.get()}'?"):
            self.app.db.delete_student(self.current_sid)
            messagebox.showinfo("Deleted", "Student record and associated grades removed.")
            self.app.show_screen("search")


# ─────────────────────────────────────────────────────────────────────
# SCREEN 6 — GENERATE REPORT
# ─────────────────────────────────────────────────────────────────────
class ReportScreen(BaseScreen):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._build()

    def _build(self):
        self._create_header("SUMMARY STATISTICS")
        self.content = tk.Frame(self, bg=BG_MAIN)
        self.content.pack(fill="both", expand=True, padx=40, pady=20)

    def _create_header(self, title):
        header = tk.Frame(self, bg=BG_HEADER, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        back_btn = tk.Button(header, text="◀ Dashboard", font=("Arial", 12, "bold"),
                             bg=BG_SIDEBAR, fg=TXT_HEADER, relief="flat", cursor="hand2",
                             command=lambda: self.app.show_screen("dashboard"))
        back_btn.pack(side="left", padx=15, pady=12)
        tk.Label(header, text=f"|  {title}", font=("Arial", 14, "bold"),
                 fg=TXT_HEADER, bg=BG_HEADER).pack(side="left", padx=5)

    def on_show(self):
        for w in self.content.winfo_children(): w.destroy()

        summary = self.app.db.get_summary()
        students = self.app.db.get_all_students()

        stats_row = tk.Frame(self.content, bg=BG_MAIN)
        stats_row.pack(fill="x", pady=(0, 20))

        for label, val, color in [
            ("Total Students Registered", summary["total"], BG_HEADER),
            ("Total Passing Students", summary["passed"], "#27AE60"),
            ("Total Failing Students", summary["failed"], "#E74C3C"),
        ]:
            card = tk.Frame(stats_row, bg=BG_CARD, relief="solid", bd=1)
            card.pack(side="left", expand=True, fill="both", padx=10)

            tk.Label(card, text=str(val), font=("Arial", 32, "bold"),
                     fg=color, bg=BG_CARD).pack(pady=(20, 5))
            tk.Label(card, text=label, font=("Arial", 11, "bold"),
                     fg=TXT_MUTED, bg=BG_CARD).pack(pady=(0, 20))

        table_card = tk.Frame(self.content, bg=BG_CARD, relief="solid", bd=1)
        table_card.pack(fill="both", expand=True)

        hdr = tk.Frame(table_card, bg=BG_HEADER)
        hdr.pack(fill="x")
        for col, w in [("Student Name", 30), ("System ID", 15), ("Degree Program", 30), ("Overall Avg", 15), ("Status", 15)]:
            tk.Label(hdr, text=col, font=("Arial", 11, "bold"),
                     fg=TXT_HEADER, bg=BG_HEADER, width=w, anchor="w").pack(side="left", padx=5, pady=12)

        canvas = tk.Canvas(table_card, bg=BG_CARD, highlightthickness=0)
        sb = ttk.Scrollbar(table_card, orient="vertical", command=canvas.yview)
        body = tk.Frame(canvas, bg=BG_CARD)
        body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=body, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        if not students:
            tk.Label(body, text="No data available to report.", font=("Arial", 12),
                     fg=TXT_MUTED, bg=BG_CARD).pack(pady=40)
            return

        for i, s in enumerate(students):
            grades = self.app.db.get_grades(s["id"])
            avgs = [g["average"] for g in grades if g["average"] > 0 and g["remarks"] != 'N/A']

            row_bg = "#F8FBF8" if (i % 2 == 0 and not is_dark_mode) else BG_CARD
            row = tk.Frame(body, bg=row_bg)
            row.pack(fill="x")

            overall_str = "N/A"
            status = "N/A"
            sfg = TXT_MUTED
            sbg = BG_INPUT

            if avgs:
                overall = round(sum(avgs) / len(avgs), 1)
                overall_str = f"{overall}"
                status = "Pass" if overall >= PASSING_GRADE else "Fail"
                sfg = TXT_PASS if status == "Pass" else TXT_FAIL
                sbg = BG_PASS if status == "Pass" else BG_FAIL

            for val, w in [(s["full_name"], 30), (s["id"], 15), (s["course"], 30), (overall_str, 15)]:
                tk.Label(row, text=val, font=("Arial", 10),
                         fg=TXT_DARK, bg=row_bg, width=w, anchor="w").pack(side="left", padx=5, pady=8)

            tk.Label(row, text=status, font=("Arial", 9, "bold"),
                     fg=sfg, bg=sbg, width=15).pack(side="left", padx=5, pady=8)


# ─────────────────────────────────────────────────────────────────────
# SCREEN 7 — SETTINGS (New Feature)
# ─────────────────────────────────────────────────────────────────────
class SettingsScreen(BaseScreen):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._build()

    def _build(self):
        self._create_header("APPLICATION SETTINGS")
        content = tk.Frame(self, bg=BG_MAIN)
        content.pack(fill="both", expand=True, padx=40, pady=30)

        card = tk.Frame(content, bg=BG_CARD, relief="solid", bd=1)
        card.pack(fill="both", expand=True, padx=100)

        tk.Label(card, text="SYSTEM PREFERENCES", font=("Arial", 14, "bold"),
                 fg=BG_HEADER, bg=BG_CARD).pack(pady=(30, 20))

        # Theme Section
        theme_frame = tk.Frame(card, bg=BG_CARD)
        theme_frame.pack(fill="x", padx=50, pady=20)

        tk.Label(theme_frame, text="Display Theme:", font=("Arial", 12, "bold"),
                 fg=TXT_DARK, bg=BG_CARD).pack(side="left")

        self.toggle_btn = tk.Button(theme_frame, text="🌙 Toggle Dark Mode" if not is_dark_mode else "☀️ Toggle Light Mode",
                                    font=("Arial", 11, "bold"), bg=BG_SIDEBAR, fg=TXT_HEADER, cursor="hand2",
                                    relief="flat", command=self._toggle_theme, width=20, pady=8)
        self.toggle_btn.pack(side="right")

        # Database Info
        info_frame = tk.Frame(card, bg=BG_CARD)
        info_frame.pack(fill="x", padx=50, pady=20)
        tk.Label(info_frame, text="Database Path:", font=("Arial", 12, "bold"),
                 fg=TXT_DARK, bg=BG_CARD, anchor="w").pack(fill="x")
        tk.Label(info_frame, text=DB_PATH, font=("Arial", 10),
                 fg=TXT_MUTED, bg=BG_CARD, anchor="w").pack(fill="x", pady=5)

    def _create_header(self, title):
        header = tk.Frame(self, bg=BG_HEADER, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        back_btn = tk.Button(header, text="◀ Return", font=("Arial", 12, "bold"),
                             bg=BG_SIDEBAR, fg=TXT_HEADER, relief="flat", cursor="hand2",
                             command=lambda: self.app.show_screen("dashboard"))
        back_btn.pack(side="left", padx=15, pady=12)
        tk.Label(header, text=f"|  {title}", font=("Arial", 14, "bold"),
                 fg=TXT_HEADER, bg=BG_HEADER).pack(side="left", padx=5)

    def _toggle_theme(self):
        global is_dark_mode
        is_dark_mode = not is_dark_mode
        apply_theme(is_dark_mode)
        self.app.rebuild_all_screens()

# ─────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = StudentRecordApp()
    app.mainloop()