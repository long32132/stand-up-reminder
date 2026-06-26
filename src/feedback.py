"""起身成功后的暖心反馈卡片。

设计目标：让「起身成功」成为一个值得庆祝的小奖励瞬间，而不是一行冷冰冰的字。
全程用 Canvas 矢量绘制（不依赖会渲染成灰色的彩色 emoji）：
  - 暖色渐变底（奶油 → 蜜桃）
  - 左侧圆形奖章：里程碑显示大号次数，平常显示一颗手绘星星，带回弹弹出动画
  - 几颗一闪一闪的四角星光特效
  - 右下角滑入淡入 → 停留 → 自动淡出
"""

import math
import tkinter as tk

import theme
from widgets import lerp_color, get_work_area

_W = 332
_PADX = 16
_BADGE_CX = 48
_BADGE_R = 26
_TEXT_X = 88

# 暖色渐变与点缀
_GRAD_TOP = "#FFF7EE"
_GRAD_BOTTOM = "#FFE6CF"
_BADGE = theme.BTN_PRIMARY
_BADGE_EDGE = "#FB8C00"
_SPARKLE_DIM = "#FCE3B8"
_SPARKLE_BRIGHT = "#FFFFFF"


def _star_points(cx, cy, outer, inner):
    """四角星（sparkle）的 8 顶点。"""
    return [
        cx, cy - outer, cx + inner, cy - inner,
        cx + outer, cy, cx + inner, cy + inner,
        cx, cy + outer, cx - inner, cy + inner,
        cx - outer, cy, cx - inner, cy - inner,
    ]


class FeedbackToast:
    def __init__(self, master, feedback, on_closed=None, duration_ms=3400):
        self.fb = feedback
        self._on_closed = on_closed
        self._closed = False
        self._afters = []
        self._phase = 0.0

        self.win = tk.Toplevel(master)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.0)
        self.win.configure(bg=theme.BORDER)

        self.canvas = tk.Canvas(self.win, width=_W, height=160,
                                highlightthickness=0, bd=0, bg=_GRAD_TOP)
        self.canvas.pack(padx=1, pady=1)

        self._render()
        self._layout()
        self._after(20, lambda: self._slide_in(1))
        self._after(60, self._twinkle)
        self._after(20, lambda: self._pop_badge(0))
        self._after(duration_ms, self._fade_out)

    # ---- 调度 ----
    def _after(self, ms, fn):
        self._afters.append(self.win.after(ms, fn))

    # ---- 绘制 ----
    def _render(self):
        c = self.canvas
        tw = _W - _TEXT_X - _PADX

        # 先放文字测高（之后把背景压到文字下面）
        tid = c.create_text(_TEXT_X, 18, text=self.fb.title, anchor="nw",
                            fill=theme.ACCENT_DARK, font=(theme.FONT, 13, "bold"),
                            width=tw, tags="txt")
        tb = c.bbox(tid)
        bid = c.create_text(_TEXT_X, tb[3] + 6, text=self.fb.body, anchor="nw",
                            fill=theme.TEXT, font=(theme.FONT, 11), width=tw,
                            justify="left", tags="txt")
        bb = c.bbox(bid)

        self._h = max(96, bb[3] + 16, _BADGE_R * 2 + 28)
        c.config(height=self._h)

        # 渐变底（逐行）
        for y in range(self._h):
            col = lerp_color(_GRAD_TOP, _GRAD_BOTTOM, y / max(1, self._h - 1))
            c.create_line(0, y, _W, y, fill=col, tags="bg")
        c.create_rectangle(0, 0, _W, 3, fill=theme.ACCENT, outline="", tags="bg")
        c.create_rectangle(0, 0, _W - 1, self._h - 1, outline=theme.BORDER, tags="bg")
        c.tag_lower("bg")  # 背景压到文字下方

        self._badge_cy = self._h / 2
        self._draw_badge(1.0)

        # 星光基准位置（围绕奖章与卡片上沿，避开正文）
        self._sparkles = [
            (22, 18, 0.0), (70, 14, 1.1), (_BADGE_CX, self._h - 16, 2.0),
            (_W - 20, 16, 0.6), (_W - 42, 30, 3.0), (24, self._h - 22, 1.7),
        ]
        self._draw_sparkles()

    def _draw_badge(self, scale):
        c = self.canvas
        c.delete("badge")
        r = _BADGE_R * scale
        cx, cy = _BADGE_CX, self._badge_cy
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=_BADGE,
                      outline=_BADGE_EDGE, width=2, tags="badge")
        if self.fb.milestone:
            # 大号次数数字
            num = self.fb.title.replace("第", "").replace("次达成！", "").strip()
            size = max(10, int(18 * scale))
            c.create_text(cx, cy, text=num, fill="#FFFFFF",
                          font=(theme.FONT, size, "bold"), tags="badge")
        else:
            # 一颗白色小星星
            pts = _star_points(cx, cy, 13 * scale, 5 * scale)
            c.create_polygon(pts, fill="#FFFFFF", outline="", tags="badge")

    def _draw_sparkles(self):
        c = self.canvas
        c.delete("sparkle")
        for (x, y, ph) in self._sparkles:
            t = abs(math.sin(self._phase + ph))
            outer = 2.0 + 3.5 * t
            inner = outer * 0.4
            col = lerp_color(_SPARKLE_DIM, _SPARKLE_BRIGHT, t)
            c.create_polygon(_star_points(x, y, outer, inner),
                             fill=col, outline="", tags="sparkle")

    # ---- 动画 ----
    def _twinkle(self):
        if self._closed:
            return
        self._phase += 0.28
        self._draw_sparkles()
        self._after(70, self._twinkle)

    def _pop_badge(self, i):
        if self._closed:
            return
        n = 14  # ~280ms
        t = i / n
        # ease-out-back：带轻微回弹
        c1 = 1.70158
        c3 = c1 + 1
        scale = 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
        self._draw_badge(max(0.1, scale))
        if i < n:
            self._after(20, lambda: self._pop_badge(i + 1))
        else:
            self._draw_badge(1.0)

    # ---- 定位与进出场 ----
    def _layout(self):
        wa = get_work_area()
        if wa:
            _, _, right, bottom = wa
        else:
            right = self.win.winfo_screenwidth()
            bottom = self.win.winfo_screenheight() - 48
        self._x = right - _W - 20
        self._y_final = bottom - self._h - 20
        self._y_start = self._y_final + 30
        self.win.geometry(f"{_W}x{self._h}+{self._x}+{self._y_start}")

    def _slide_in(self, i):
        n = 15
        eased = 1 - (1 - i / n) ** 3
        y = int(self._y_start + (self._y_final - self._y_start) * eased)
        self.win.geometry(f"{_W}x{self._h}+{self._x}+{y}")
        self.win.attributes("-alpha", eased)
        if i < n:
            self._after(20, lambda: self._slide_in(i + 1))
        else:
            self.win.geometry(f"{_W}x{self._h}+{self._x}+{self._y_final}")
            self.win.attributes("-alpha", 1.0)

    def _fade_out(self, i=0):
        n = 12
        try:
            self.win.attributes("-alpha", max(0.0, 1.0 - i / n))
        except tk.TclError:
            return
        if i < n:
            self._after(20, lambda: self._fade_out(i + 1))
        else:
            self.close()

    def close(self):
        if self._closed:
            return
        self._closed = True
        for after_id in self._afters:
            try:
                self.win.after_cancel(after_id)
            except Exception:
                pass
        try:
            self.win.destroy()
        finally:
            if self._on_closed:
                self._on_closed()
