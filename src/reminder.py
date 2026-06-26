"""提醒卡片：右下角滑入的温暖治愈系通知窗口。

特点：
  - 无系统标题栏（overrideredirect），卡片质感；
  - 从下方 30px 处淡入上移（ease-out, 300ms）；
  - 出现后每 3 秒做一次极克制的呼吸（alpha 0.95~1.0）；
  - 停留直到用户操作，不自动消失，也不抢焦点、不弹系统提示音——温柔不咄咄逼人。
"""

import math
import tkinter as tk

import theme
from widgets import RoundedButton, get_work_area

# 卡片右/下与屏幕边缘的间距
_MARGIN = 20
_WIDTH = 340
_MIN_HEIGHT = 150
_MAX_HEIGHT = 220


class ReminderWindow:
    """到点弹出的温暖提醒卡片。两个出口：起来了 / 再等一会。"""

    def __init__(self, master, message, snooze_minutes,
                 on_stood_up, on_snooze, on_closed,
                 encouragement="", stats_text=""):
        self._on_stood_up = on_stood_up
        self._on_snooze = on_snooze
        self._on_closed = on_closed
        self._slide_after = None
        self._breathe_after = None
        self._closed = False

        self.win = tk.Toplevel(master)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.0)
        self.win.configure(bg=theme.BORDER)  # 1px 奶茶色描边

        self._build(message, snooze_minutes, encouragement, stats_text)
        self._layout_and_animate()

    # ------------------------------------------------------------------
    # 内容
    # ------------------------------------------------------------------
    def _build(self, message, snooze_minutes, encouragement, stats_text):
        card = tk.Frame(self.win, bg=theme.CARD_BG)
        card.pack(fill="both", expand=True, padx=1, pady=1)

        # 顶部 2px 暖色装饰条
        tk.Frame(card, bg=theme.ACCENT, height=2).pack(fill="x", side="top")

        body = tk.Frame(card, bg=theme.CARD_BG)
        body.pack(fill="both", expand=True, padx=18, pady=14)

        wrap = _WIDTH - 2 - 36  # 扣掉描边与内边距

        # 标题：小图标 + 暖色标题
        tk.Label(body, text="☕  该起来活动啦", bg=theme.CARD_BG,
                 fg=theme.ACCENT_DARK, font=theme.FONT_TITLE,
                 anchor="w", justify="left").pack(fill="x", anchor="w")

        # 提醒文案
        tk.Label(body, text=message, bg=theme.CARD_BG, fg=theme.TEXT,
                 font=theme.FONT_BODY, anchor="w", justify="left",
                 wraplength=wrap).pack(fill="x", anchor="w", pady=(8, 0))

        # 温柔的鼓励语
        if encouragement:
            tk.Label(body, text=encouragement, bg=theme.CARD_BG, fg=theme.TEXT_SOFT,
                     font=(theme.FONT, 11), anchor="w", justify="left",
                     wraplength=wrap).pack(fill="x", anchor="w", pady=(4, 0))

        # 按钮区
        btns = tk.Frame(body, bg=theme.CARD_BG)
        btns.pack(fill="x", anchor="w", pady=(14, 0))

        RoundedButton(
            btns, text="✅ 起来了", command=self._stand_up,
            width=104, height=38, radius=8,
            bg=theme.BTN_PRIMARY, fg=theme.BTN_PRIMARY_FG,
            hover_bg=theme.BTN_PRIMARY_HOVER, parent_bg=theme.CARD_BG,
            font=theme.FONT_BTN,
        ).pack(side="left")

        RoundedButton(
            btns, text=f"再等 {snooze_minutes} 分钟", command=self._snooze,
            width=120, height=38, radius=8,
            bg=theme.CARD_BG, fg=theme.TEXT_SOFT,
            hover_bg=theme.HOVER_TINT, parent_bg=theme.CARD_BG,
            outline=theme.BORDER, outline_width=1,
            font=(theme.FONT, 11),
        ).pack(side="left", padx=(10, 0))

        # 极轻的今日统计（正反馈）
        if stats_text:
            tk.Label(body, text=stats_text, bg=theme.CARD_BG, fg=theme.TEXT_SOFT,
                     font=(theme.FONT, 9), anchor="w").pack(fill="x", anchor="w",
                                                            pady=(10, 0))

    # ------------------------------------------------------------------
    # 定位与动画
    # ------------------------------------------------------------------
    def _layout_and_animate(self):
        self.win.update_idletasks()
        h = max(_MIN_HEIGHT, min(_MAX_HEIGHT, self.win.winfo_reqheight()))

        wa = get_work_area()
        if wa:
            _, _, right, bottom = wa
        else:
            right = self.win.winfo_screenwidth()
            bottom = self.win.winfo_screenheight() - 48  # 粗略避开任务栏

        self._x = right - _WIDTH - _MARGIN
        self._y_final = bottom - h - _MARGIN
        self._y_start = self._y_final + 30
        self._h = h

        self.win.geometry(f"{_WIDTH}x{h}+{self._x}+{self._y_start}")
        self.win.attributes("-alpha", 0.0)
        self.win.lift()
        self._slide_after = self.win.after(20, lambda: self._slide_in(1))

    def _slide_in(self, i):
        n = 15  # 15 帧 × 20ms ≈ 300ms
        p = i / n
        eased = 1 - (1 - p) ** 3  # ease-out cubic：先快后慢
        y = int(self._y_start + (self._y_final - self._y_start) * eased)
        self.win.geometry(f"{_WIDTH}x{self._h}+{self._x}+{y}")
        self.win.attributes("-alpha", eased)
        if i < n:
            self._slide_after = self.win.after(20, lambda: self._slide_in(i + 1))
        else:
            self.win.geometry(f"{_WIDTH}x{self._h}+{self._x}+{self._y_final}")
            self.win.attributes("-alpha", 1.0)
            self._breathe_after = self.win.after(3000, lambda: self._breathe(0))

    def _breathe(self, i):
        n = 40  # 40 × 25ms ≈ 1s
        a = 1.0 - 0.05 * math.sin(math.pi * (i / n))  # 1.0 → 0.95 → 1.0
        try:
            self.win.attributes("-alpha", a)
        except tk.TclError:
            return
        if i < n:
            self._breathe_after = self.win.after(25, lambda: self._breathe(i + 1))
        else:
            self.win.attributes("-alpha", 1.0)
            self._breathe_after = self.win.after(3000, lambda: self._breathe(0))

    # ------------------------------------------------------------------
    # 关闭
    # ------------------------------------------------------------------
    def _close(self):
        if self._closed:
            return
        self._closed = True
        for after_id in (self._slide_after, self._breathe_after):
            if after_id is not None:
                try:
                    self.win.after_cancel(after_id)
                except Exception:
                    pass
        try:
            self.win.destroy()
        finally:
            if self._on_closed:
                self._on_closed()

    def _stand_up(self):
        self._close()
        self._on_stood_up()

    def _snooze(self):
        self._close()
        self._on_snooze()
