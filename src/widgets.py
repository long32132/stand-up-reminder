"""自绘 UI 组件与小工具：圆角按钮、颜色插值、屏幕工作区。

这些用纯 tkinter Canvas 实现，以便完全自由地控制配色、圆角与动效，
不受 ttk 原生控件外观限制。
"""

import sys
import tkinter as tk


def lerp_color(c1, c2, t):
    """在两个 '#rrggbb' 颜色间线性插值，t∈[0,1]。"""
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
    r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
    r = round(r1 + (r2 - r1) * t)
    g = round(g1 + (g2 - g1) * t)
    b = round(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def get_work_area():
    """返回主屏可用工作区 (left, top, right, bottom)，已避开任务栏；失败返回 None。"""
    if sys.platform.startswith("win"):
        try:
            import ctypes
            from ctypes import wintypes
            rect = wintypes.RECT()
            ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)
            return rect.left, rect.top, rect.right, rect.bottom
        except Exception:
            return None
    return None


class RoundedButton(tk.Canvas):
    """圆角按钮：hover 颜色平滑过渡（~150ms），按下时轻微缩放（scale 0.97）。"""

    def __init__(self, parent, text, command=None, width=120, height=40, radius=8,
                 bg="#FFB74D", fg="#FFFFFF", hover_bg="#FB8C00",
                 parent_bg="#FFFFFF", outline="", outline_width=0,
                 font=("Microsoft YaHei UI", 11, "bold")):
        super().__init__(parent, width=width, height=height,
                         highlightthickness=0, bd=0, bg=parent_bg, cursor="hand2")
        # 注意：tkinter 内部用 self._w 存控件路径名，这里务必避开该名字。
        self._bw, self._bh, self._r = width, height, radius
        self._bg, self._hover, self._fg = bg, hover_bg, fg
        self._outline, self._ow = outline, outline_width
        self._command = command
        self._text = text
        self._font = font
        self._cur = bg
        self._scale = 1.0
        self._anim = None

        self._draw(bg, 1.0)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _round_points(self, x0, y0, x1, y1, r):
        return [
            x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r,
            x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1,
            x0, y1, x0, y1 - r, x0, y0 + r, x0, y0,
        ]

    def _draw(self, fill, scale):
        self.delete("all")
        pad_x = self._bw * (1 - scale) / 2
        pad_y = self._bh * (1 - scale) / 2
        x0, y0 = pad_x + 1, pad_y + 1
        x1, y1 = self._bw - pad_x - 1, self._bh - pad_y - 1
        pts = self._round_points(x0, y0, x1, y1, self._r * scale)
        self.create_polygon(pts, fill=fill, outline=self._outline,
                            width=self._ow, smooth=True)
        self.create_text(self._bw / 2, self._bh / 2, text=self._text,
                         fill=self._fg, font=self._font)

    def _animate_to(self, target):
        if self._anim is not None:
            self.after_cancel(self._anim)
            self._anim = None
        start = self._cur
        steps = 8

        def step(i):
            col = lerp_color(start, target, i / steps)
            self._cur = col
            self._draw(col, self._scale)
            if i < steps:
                self._anim = self.after(19, lambda: step(i + 1))
            else:
                self._anim = None

        step(1)

    def _on_enter(self, _):
        self._animate_to(self._hover)

    def _on_leave(self, _):
        self._animate_to(self._bg)

    def _on_press(self, _):
        self._scale = 0.97
        self._draw(self._cur, self._scale)

    def _on_release(self, event):
        self._scale = 1.0
        self._draw(self._cur, self._scale)
        # 仅当指针仍在按钮内才触发，模拟原生点击行为。
        if 0 <= event.x <= self._bw and 0 <= event.y <= self._bh and self._command:
            self._command()
