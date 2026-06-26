"""应用主类：组装配置、计时器、提醒弹窗、托盘，并承载设置窗口。"""

import datetime
import threading
import tkinter as tk

import ttkbootstrap as ttk
from ttkbootstrap.constants import BOTH, YES, LEFT, X, W

import theme
import autostart
import messages
from config import Config
from timer import Timer
from reminder import ReminderWindow
from feedback import FeedbackToast
from tray import Tray

_FONT = theme.FONT

# 工作日下拉选项 -> 对应的 weekday 列表
_DAYS_WEEKDAYS = [0, 1, 2, 3, 4]
_DAYS_EVERYDAY = [0, 1, 2, 3, 4, 5, 6]
_DAYS_LABEL_WEEKDAYS = "周一至周五"
_DAYS_LABEL_EVERYDAY = "每天"


class App:
    def __init__(self):
        self.config = Config()

        # 运行状态（须在创建 Tray 之前就绪，因为托盘菜单会读取它们）。
        self._reminder = None
        self._toast = None
        self._paused = False
        self._pause_until = None
        self._pause_after_id = None

        # root 窗口同时充当“设置窗口”，默认隐藏到托盘。
        self.root = ttk.Window(themename="cosmo")
        self.root.title("久坐提醒 · 设置")
        self.root.update_idletasks()
        # 高度按屏幕自适应并留出余量，避免内容（尤其是底部按钮）被裁掉。
        _h = min(720, max(560, self.root.winfo_screenheight() - 120))
        self.root.geometry(f"470x{_h}")
        self.root.minsize(470, 380)
        self.root.resizable(False, True)
        self.root.protocol("WM_DELETE_WINDOW", self.hide_settings)

        self._apply_theme()
        self._build_settings()
        self.root.withdraw()  # 启动即隐藏，不占任务栏

        self.timer = Timer(self.root, self._on_timer_fire)
        self.tray = Tray(self)

    # ------------------------------------------------------------------
    # 主题
    # ------------------------------------------------------------------
    def _apply_theme(self):
        """在 cosmo 浅色主题基础上，把设置页调成统一的暖色调。"""
        style = self.root.style
        self.root.configure(background=theme.BG_WARM)
        style.configure("TFrame", background=theme.BG_WARM)
        style.configure("TLabel", background=theme.BG_WARM,
                        foreground=theme.TEXT, font=(_FONT, 10))
        style.configure("TLabelframe", background=theme.BG_WARM,
                        bordercolor=theme.BORDER)
        style.configure("TLabelframe.Label", background=theme.BG_WARM,
                        foreground=theme.ACCENT_DARK, font=(_FONT, 10, "bold"))
        style.configure("TCheckbutton", background=theme.BG_WARM, foreground=theme.TEXT)
        for widget in ("TSpinbox", "TCombobox"):
            style.configure(widget, fieldbackground=theme.CARD_BG,
                            foreground=theme.TEXT, arrowcolor=theme.ACCENT_DARK)
        style.configure("TEntry", fieldbackground=theme.CARD_BG, foreground=theme.TEXT)

        # 暖橙主按钮
        style.configure("Warm.TButton", background=theme.BTN_PRIMARY,
                        foreground=theme.BTN_PRIMARY_FG, borderwidth=0,
                        focuscolor=theme.BTN_PRIMARY, font=(_FONT, 10, "bold"),
                        padding=(18, 8))
        style.map("Warm.TButton",
                  background=[("active", theme.BTN_PRIMARY_HOVER),
                              ("pressed", theme.BTN_PRIMARY_HOVER)],
                  foreground=[("active", theme.BTN_PRIMARY_FG)])
        # 浅色描边次按钮
        style.configure("Soft.TButton", background=theme.CARD_BG,
                        foreground=theme.TEXT, borderwidth=1,
                        bordercolor=theme.BORDER, font=(_FONT, 10), padding=(18, 8))
        style.map("Soft.TButton", background=[("active", theme.HOVER_TINT)])

    # ------------------------------------------------------------------
    # 启动
    # ------------------------------------------------------------------
    def run(self):
        threading.Thread(target=self.tray.run, daemon=True).start()
        self.timer.start(self.config.interval_minutes)
        self.root.mainloop()

    def schedule(self, fn):
        """把回调切回 tk 主线程执行（供托盘线程调用）。"""
        self.root.after(0, fn)

    # ------------------------------------------------------------------
    # 设置窗口
    # ------------------------------------------------------------------
    def _build_settings(self):
        self.var_interval = tk.IntVar(value=self.config.interval_minutes)
        self.var_snooze = tk.IntVar(value=self.config.snooze_minutes)
        self.var_name = tk.StringVar(value=self.config.user_name)
        self.var_text = tk.StringVar(value=self.config.reminder_text)
        self.var_work_enabled = tk.BooleanVar(value=self.config.work_hours_enabled)
        self.var_work_start = tk.IntVar(value=self.config.work_start_hour)
        self.var_work_end = tk.IntVar(value=self.config.work_end_hour)
        self.var_work_days = tk.StringVar(value=self._days_to_label(self.config.work_days))
        self.var_autostart = tk.BooleanVar(value=autostart.is_enabled())

        # 底部固定按钮栏：先 pack 到底部，保证「保存/关闭」永远可见、不被内容挤出窗口。
        btnbar = ttk.Frame(self.root, padding=(18, 12))
        btnbar.pack(side="bottom", fill=X)
        ttk.Button(btnbar, text="💾 保存", style="Warm.TButton", width=10,
                   command=self._save_settings).pack(side="right")
        ttk.Button(btnbar, text="关闭", style="Soft.TButton", width=8,
                   command=self.hide_settings).pack(side="right", padx=(0, 10))
        ttk.Separator(self.root).pack(side="bottom", fill=X)

        # 可滚动内容区（内容过高时可上下滚动，适配不同屏幕/缩放）。
        canvas = tk.Canvas(self.root, bg=theme.BG_WARM, highlightthickness=0)
        vsb = ttk.Scrollbar(self.root, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        canvas.pack(side="left", fill=BOTH, expand=YES)

        outer = ttk.Frame(canvas, padding=18)
        win_id = canvas.create_window((0, 0), window=outer, anchor="nw")
        outer.bind("<Configure>",
                   lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfigure(win_id, width=e.width))
        # 鼠标滚轮（仅在指针位于设置窗内时绑定，避免影响其他窗口）。
        canvas.bind("<Enter>", lambda e: canvas.bind_all(
            "<MouseWheel>", lambda ev: canvas.yview_scroll(int(-ev.delta / 120), "units")))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

        ttk.Label(outer, text="🌤️  久坐提醒设置", font=(_FONT, 16, "bold"),
                  foreground=theme.ACCENT_DARK).pack(anchor=W, pady=(0, 14))

        # —— 提醒 ——
        f1 = ttk.Labelframe(outer, text="提醒", padding=12)
        f1.pack(fill=X, pady=6)
        f1.columnconfigure(1, weight=1)
        self._row_spin(f1, 0, "提醒间隔（分钟，5–120）", self.var_interval, 5, 120)
        self._row_spin(f1, 1, "延后时间（分钟，1–30）", self.var_snooze, 1, 30)

        # —— 文案 ——
        f2 = ttk.Labelframe(outer, text="文案", padding=12)
        f2.pack(fill=X, pady=6)
        f2.columnconfigure(1, weight=1)
        ttk.Label(f2, text="用户名").grid(row=0, column=0, sticky=W, pady=6)
        ttk.Entry(f2, textvariable=self.var_name, width=22).grid(
            row=0, column=1, sticky="e", pady=6)
        ttk.Label(f2, text="提醒文案").grid(row=1, column=0, sticky=W, pady=6)
        ttk.Entry(f2, textvariable=self.var_text, width=22).grid(
            row=1, column=1, sticky="e", pady=6)
        ttk.Label(f2, text="文案中的 {name} 会替换为用户名",
                  font=(_FONT, 9), foreground=theme.TEXT_SOFT).grid(
            row=2, column=0, columnspan=2, sticky=W)

        # —— 工作时间 ——
        f3 = ttk.Labelframe(outer, text="工作时间", padding=12)
        f3.pack(fill=X, pady=6)
        f3.columnconfigure(1, weight=1)
        ttk.Checkbutton(f3, text="仅在工作时间提醒（其余时间安静）",
                        variable=self.var_work_enabled,
                        bootstyle="warning-round-toggle").grid(
            row=0, column=0, columnspan=2, sticky=W, pady=(0, 8))
        ttk.Label(f3, text="开始整点（0–23）").grid(row=1, column=0, sticky=W, pady=6)
        ttk.Spinbox(f3, from_=0, to=23, width=10, textvariable=self.var_work_start).grid(
            row=1, column=1, sticky="e", pady=6)
        ttk.Label(f3, text="结束整点（0–23）").grid(row=2, column=0, sticky=W, pady=6)
        ttk.Spinbox(f3, from_=0, to=23, width=10, textvariable=self.var_work_end).grid(
            row=2, column=1, sticky="e", pady=6)
        ttk.Label(f3, text="提醒日").grid(row=3, column=0, sticky=W, pady=6)
        ttk.Combobox(f3, textvariable=self.var_work_days, state="readonly", width=12,
                     values=[_DAYS_LABEL_WEEKDAYS, _DAYS_LABEL_EVERYDAY]).grid(
            row=3, column=1, sticky="e", pady=6)

        # —— 启动 ——
        f4 = ttk.Labelframe(outer, text="启动", padding=12)
        f4.pack(fill=X, pady=6)
        chk = ttk.Checkbutton(f4, text="开机自动启动", variable=self.var_autostart,
                              bootstyle="warning-round-toggle")
        chk.pack(anchor=W)
        if not autostart.is_supported():
            chk.configure(state="disabled")
            ttk.Label(f4, text="（当前系统不支持自动设置，请手动添加）",
                      font=(_FONT, 9), foreground=theme.TEXT_SOFT).pack(anchor=W)

    def _row_spin(self, parent, row, label, var, low, high):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky=W, pady=6)
        ttk.Spinbox(parent, from_=low, to=high, width=10, textvariable=var).grid(
            row=row, column=1, sticky="e", pady=6)

    @staticmethod
    def _days_to_label(days):
        return _DAYS_LABEL_EVERYDAY if sorted(days) == _DAYS_EVERYDAY else _DAYS_LABEL_WEEKDAYS

    @staticmethod
    def _label_to_days(label):
        return list(_DAYS_EVERYDAY) if label == _DAYS_LABEL_EVERYDAY else list(_DAYS_WEEKDAYS)

    def _save_settings(self):
        self.config.interval_minutes = self.var_interval.get()
        self.config.snooze_minutes = self.var_snooze.get()
        self.config.user_name = self.var_name.get()
        self.config.reminder_text = self.var_text.get()
        self.config.work_hours_enabled = self.var_work_enabled.get()
        self.config.work_start_hour = self.var_work_start.get()
        self.config.work_end_hour = self.var_work_end.get()
        self.config.work_days = self._label_to_days(self.var_work_days.get())
        self.config.save()

        if autostart.is_supported():
            try:
                autostart.set_enabled(self.var_autostart.get())
            except OSError:
                pass

        self._refresh_vars()
        self.reset_timer()  # 按新间隔重新计时
        self.hide_settings()

    def _refresh_vars(self):
        self.var_interval.set(self.config.interval_minutes)
        self.var_snooze.set(self.config.snooze_minutes)
        self.var_name.set(self.config.user_name)
        self.var_text.set(self.config.reminder_text)
        self.var_work_enabled.set(self.config.work_hours_enabled)
        self.var_work_start.set(self.config.work_start_hour)
        self.var_work_end.set(self.config.work_end_hour)
        self.var_work_days.set(self._days_to_label(self.config.work_days))
        self.var_autostart.set(autostart.is_enabled())

    def show_settings(self):
        self._refresh_vars()
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide_settings(self):
        self.root.withdraw()

    # ------------------------------------------------------------------
    # 计时器
    # ------------------------------------------------------------------
    def _on_timer_fire(self):
        # 非工作时间：不打扰，继续计时，下次再判断。
        if not self.config.is_within_work_hours():
            self.timer.start(self.config.interval_minutes)
            return
        self.show_reminder()

    def reset_timer(self):
        self._cancel_pause_resume()
        self._paused = False
        self.timer.start(self.config.interval_minutes)
        self.tray.update_menu()

    def test_reminder(self):
        """立即弹一次提醒用于测试：跳过工作时间限制，不计入今日统计。"""
        self.show_reminder(count=False)

    # ------------------------------------------------------------------
    # 暂停 / 恢复（定时，自动恢复）
    # ------------------------------------------------------------------
    def pause_for(self, minutes):
        self._start_pause(minutes)

    def pause_until_end_of_day(self):
        now = datetime.datetime.now()
        end = now.replace(hour=23, minute=59, second=0, microsecond=0)
        minutes = max(1.0, (end - now).total_seconds() / 60.0)
        self._start_pause(minutes)

    def _start_pause(self, minutes):
        self._cancel_pause_resume()
        self._paused = True
        self.timer.pause()
        self._pause_until = datetime.datetime.now() + datetime.timedelta(minutes=minutes)
        self._pause_after_id = self.root.after(int(minutes * 60 * 1000), self._auto_resume)
        self.tray.update_menu()

    def _auto_resume(self):
        self._pause_after_id = None
        self.resume()

    def resume(self):
        self._cancel_pause_resume()
        if self._paused:
            self._paused = False
            self.timer.resume()
        self.tray.update_menu()

    def _cancel_pause_resume(self):
        if self._pause_after_id is not None:
            try:
                self.root.after_cancel(self._pause_after_id)
            except Exception:
                pass
            self._pause_after_id = None
        self._pause_until = None

    def is_paused(self):
        return self._paused

    def status_text(self):
        """托盘菜单 / 提示里展示的当前状态（供 pystray 线程调用，纯数据无 tk）。"""
        reminded, stood = self.config.today_stats()
        if self._paused and self._pause_until is not None:
            return f"已暂停（至 {self._pause_until.strftime('%H:%M')}）"
        return f"今日：提醒 {reminded} 次 · 起身 {stood} 次"

    # ------------------------------------------------------------------
    # 提醒卡片
    # ------------------------------------------------------------------
    def show_reminder(self, count=True):
        if self._reminder is not None:  # 已有卡片时不重复创建
            return
        if count:
            self.config.record_reminded()
            self.tray.update_menu()
        reminded, stood = self.config.today_stats()
        self._reminder = ReminderWindow(
            self.root,
            self.config.format_message(),
            self.config.snooze_minutes,
            on_stood_up=self._on_stood_up,
            on_snooze=self._on_snooze,
            on_closed=self._on_reminder_closed,
            encouragement=messages.reminder_encouragement(stood),
            stats_text=f"今天第 {reminded} 次提醒 · 已起身 {stood} 次",
        )

    def _on_reminder_closed(self):
        self._reminder = None

    def _on_stood_up(self):
        self.config.record_stood_up()
        # 起身成功 → 送上一张暖心奖励卡片（按累计总次数选择，含里程碑）。
        self._show_feedback(messages.standup_feedback(self.config.total_stood_up))
        self.reset_timer()

    def _show_feedback(self, feedback):
        if feedback is None:
            return
        if self._toast is not None:          # 已有反馈则先收掉，避免叠放
            self._toast.close()
        self._toast = FeedbackToast(self.root, feedback,
                                    on_closed=self._on_toast_closed)

    def _on_toast_closed(self):
        self._toast = None

    def _on_snooze(self):
        self._cancel_pause_resume()
        self._paused = False
        self.timer.start(self.config.snooze_minutes)
        self.tray.update_menu()

    # ------------------------------------------------------------------
    # 退出
    # ------------------------------------------------------------------
    def quit(self):
        self.tray.stop()
        self._cancel_pause_resume()
        if self._toast is not None:
            self._toast.close()
        self.timer.cancel()
        try:
            self.root.quit()
            self.root.destroy()
        except tk.TclError:
            pass
