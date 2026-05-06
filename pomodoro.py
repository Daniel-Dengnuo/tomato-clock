import tkinter as tk
from tkinter import ttk
import winsound
import threading

# --- Config ---
WORK_SEC = 25 * 60
SHORT_BREAK_SEC = 5 * 60
LONG_BREAK_SEC = 15 * 60
SESSIONS_BEFORE_LONG = 4

STATES = (["WORK", "SHORT_BREAK"] * SESSIONS_BEFORE_LONG)[:-1] + ["LONG_BREAK"]

STATE_LABELS = {
    "WORK": "专注工作",
    "SHORT_BREAK": "短休息",
    "LONG_BREAK": "长休息",
}

COLORS = {
    "WORK": "#e74c3c",       # red
    "SHORT_BREAK": "#2ecc71", # green
    "LONG_BREAK": "#3498db",  # blue
    "bg": "#1e1e2e",
    "fg": "#cdd6f4",
    "btn_bg": "#313244",
    "btn_fg": "#cdd6f4",
    "btn_active": "#45475a",
    "progress_bg": "#313244",
    "timer_text": "#cdd6f4",
}


class PomodoroApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("番茄钟")
        self.geometry("360x420")
        self.resizable(False, False)
        self.configure(bg=COLORS["bg"])

        # State
        self.state_index = 0
        self.time_left = WORK_SEC
        self.completed_pomodoros = 0
        self.running = False
        self.after_id = None

        self._build_ui()
        self._update_display()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── UI Construction ──────────────────────────────────────────

    def _build_ui(self):
        # Always-on-top checkbox
        self.topmost_var = tk.BooleanVar(value=True)
        self.attributes("-topmost", True)
        top_cb = tk.Checkbutton(
            self,
            text="置顶",
            variable=self.topmost_var,
            command=self._toggle_topmost,
            bg=COLORS["bg"],
            fg=COLORS["fg"],
            selectcolor=COLORS["bg"],
            activebackground=COLORS["bg"],
            activeforeground=COLORS["fg"],
        )
        top_cb.pack(anchor="w", padx=12, pady=(10, 0))

        # Phase label + pomodoro count
        header = tk.Frame(self, bg=COLORS["bg"])
        header.pack(fill="x", padx=20, pady=(10, 0))

        self.phase_label = tk.Label(
            header, text="", font=("微软雅黑", 14, "bold"),
            bg=COLORS["bg"], fg=COLORS["fg"],
        )
        self.phase_label.pack(side="left")

        self.count_label = tk.Label(
            header, text="", font=("微软雅黑", 12),
            bg=COLORS["bg"], fg=COLORS["fg"],
        )
        self.count_label.pack(side="right")

        # Timer display
        self.timer_label = tk.Label(
            self, text="25:00", font=("Consolas", 56, "bold"),
            bg=COLORS["bg"], fg=COLORS["timer_text"],
        )
        self.timer_label.pack(pady=(10, 5))

        # Progress bar
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Pomodoro.Horizontal.TProgressbar",
            troughcolor=COLORS["progress_bg"],
            background=COLORS["WORK"],
            thickness=8,
        )
        self.progress = ttk.Progressbar(
            self, style="Pomodoro.Horizontal.TProgressbar",
            mode="determinate", length=300,
        )
        self.progress.pack(pady=(0, 16))

        # Buttons
        btn_frame = tk.Frame(self, bg=COLORS["bg"])
        btn_frame.pack()

        self.start_btn = tk.Button(
            btn_frame, text="开始", command=self._start,
            width=8, font=("微软雅黑", 11),
            bg=COLORS["btn_bg"], fg=COLORS["btn_fg"],
            activebackground=COLORS["btn_active"],
            activeforeground=COLORS["btn_fg"],
            relief="flat", bd=0, padx=10, pady=4,
            cursor="hand2",
        )
        self.start_btn.pack(side="left", padx=4)

        self.pause_btn = tk.Button(
            btn_frame, text="暂停", command=self._pause,
            width=8, font=("微软雅黑", 11),
            bg=COLORS["btn_bg"], fg=COLORS["btn_fg"],
            activebackground=COLORS["btn_active"],
            activeforeground=COLORS["btn_fg"],
            relief="flat", bd=0, padx=10, pady=4,
            cursor="hand2", state="disabled",
        )
        self.pause_btn.pack(side="left", padx=4)

        self.reset_btn = tk.Button(
            btn_frame, text="重置", command=self._reset,
            width=8, font=("微软雅黑", 11),
            bg=COLORS["btn_bg"], fg=COLORS["btn_fg"],
            activebackground=COLORS["btn_active"],
            activeforeground=COLORS["btn_fg"],
            relief="flat", bd=0, padx=10, pady=4,
            cursor="hand2",
        )
        self.reset_btn.pack(side="left", padx=4)

        self.skip_btn = tk.Button(
            btn_frame, text="跳过", command=self._skip,
            width=8, font=("微软雅黑", 11),
            bg=COLORS["btn_bg"], fg=COLORS["btn_fg"],
            activebackground=COLORS["btn_active"],
            activeforeground=COLORS["btn_fg"],
            relief="flat", bd=0, padx=10, pady=4,
            cursor="hand2",
        )
        self.skip_btn.pack(side="left", padx=4)

        # Hint text
        self.hint_label = tk.Label(
            self, text="", font=("微软雅黑", 9),
            bg=COLORS["bg"], fg="#6c7086",
        )
        self.hint_label.pack(pady=(16, 0))

    # ── Display ───────────────────────────────────────────────────

    def _update_display(self):
        state = self._current_state()
        self.phase_label.config(text=STATE_LABELS[state], fg=COLORS[state])
        self.count_label.config(text=f"已完成 {self.completed_pomodoros} 🍅")

        m, s = divmod(self.time_left, 60)
        self.timer_label.config(text=f"{m:02d}:{s:02d}")

        total = self._state_seconds(state)
        elapsed = total - self.time_left
        self.progress["maximum"] = total
        self.progress["value"] = elapsed

        pct = elapsed / total * 100 if total > 0 else 0
        style = ttk.Style()
        style.configure("Pomodoro.Horizontal.TProgressbar", background=COLORS[state])

        if state == "WORK":
            self.hint_label.config(text="专注当下，一次只做一件事")
        elif state == "SHORT_BREAK":
            self.hint_label.config(text="起来走走，放松一下眼睛")
        else:
            self.hint_label.config(text="好好休息，准备下一轮冲刺")

    # ── State Machine ────────────────────────────────────────────

    def _current_state(self):
        return STATES[self.state_index % len(STATES)]

    def _state_seconds(self, state):
        if state == "WORK":
            return WORK_SEC
        elif state == "SHORT_BREAK":
            return SHORT_BREAK_SEC
        else:
            return LONG_BREAK_SEC

    def _next_state(self):
        if self._current_state() == "WORK":
            self.completed_pomodoros += 1
        self.state_index = (self.state_index + 1) % len(STATES)
        self.time_left = self._state_seconds(self._current_state())

    # ── Timer ─────────────────────────────────────────────────────

    def _tick(self):
        if not self.running:
            return
        self.time_left -= 1
        self._update_display()

        if self.time_left <= 0:
            self._on_timeout()
            return

        self.after_id = self.after(1000, self._tick)

    def _on_timeout(self):
        self.running = False
        self._play_sound()
        self._flash_alert()
        self._next_state()
        self._update_display()
        self._set_buttons(running=False)

    def _play_sound(self):
        def _beep():
            for _ in range(3):
                winsound.Beep(800, 200)
                winsound.Beep(1000, 200)
        threading.Thread(target=_beep, daemon=True).start()

    def _flash_alert(self):
        self.attributes("-topmost", True)
        self.deiconify()
        self.lift()
        self.focus_force()

    # ── Button Actions ────────────────────────────────────────────

    def _start(self):
        self.running = True
        self._set_buttons(running=True)
        if self.after_id:
            self.after_cancel(self.after_id)
        self._tick()

    def _pause(self):
        self.running = False
        self._set_buttons(running=False)
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None

    def _reset(self):
        self.running = False
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None
        self.state_index = 0
        self.time_left = WORK_SEC
        self.completed_pomodoros = 0
        self._set_buttons(running=False)
        self._update_display()

    def _skip(self):
        was_running = self.running
        self.running = False
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None
        self._next_state()
        self._update_display()
        self._set_buttons(running=False)
        if was_running:
            self._start()

    def _set_buttons(self, running):
        if running:
            self.start_btn.config(state="disabled")
            self.pause_btn.config(state="normal")
        else:
            self.start_btn.config(state="normal")
            self.pause_btn.config(state="disabled")

    def _toggle_topmost(self):
        self.attributes("-topmost", self.topmost_var.get())

    def _on_close(self):
        self.running = False
        if self.after_id:
            self.after_cancel(self.after_id)
        self.destroy()


if __name__ == "__main__":
    app = PomodoroApp()
    app.mainloop()
