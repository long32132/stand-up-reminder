"""系统托盘：pystray 图标 + 右键菜单，运行在 daemon 线程。"""

import pystray
from pystray import Menu, MenuItem
from PIL import Image, ImageDraw

# 暖色调
_CIRCLE = (240, 178, 122, 255)   # 暖琥珀底盘
_CUP = (255, 252, 248, 255)      # 奶白杯身
_LINE = (147, 92, 56, 255)       # 暖棕描边
_STEAM = (255, 255, 255, 220)    # 热气


def create_icon_image(size=64):
    """画一个温暖的小茶杯：暖色圆底盘 + 奶白茶杯 + 袅袅热气。"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size / 64.0

    def sc(*vals):
        return [v * s for v in vals]

    lw = max(1, round(2 * s))
    # 圆形底盘
    d.ellipse(sc(2, 2, 62, 62), fill=_CIRCLE)
    # 茶碟
    d.ellipse(sc(14, 45, 50, 54), fill=_CUP, outline=_LINE, width=lw)
    # 杯身
    d.rounded_rectangle(sc(19, 29, 43, 47), radius=5 * s, fill=_CUP,
                        outline=_LINE, width=lw)
    # 杯口
    d.ellipse(sc(19, 25, 43, 33), fill=_CUP, outline=_LINE, width=lw)
    # 把手
    d.arc(sc(41, 31, 53, 45), start=-80, end=80, fill=_LINE, width=max(1, round(3 * s)))
    # 热气（两道）
    d.line(sc(27, 23, 25, 15), fill=_STEAM, width=lw)
    d.line(sc(34, 23, 36, 15), fill=_STEAM, width=lw)
    return img


class Tray:
    """封装 pystray 图标。所有菜单回调通过 app.schedule 切回 tk 主线程。"""

    def __init__(self, app):
        self.app = app
        self.icon = pystray.Icon(
            "stand-up-reminder",
            create_icon_image(),
            "久坐提醒",
            menu=self._build_menu(),
        )

    def _build_menu(self):
        pause_submenu = Menu(
            MenuItem("暂停 1 小时", self._pause_1h),
            MenuItem("暂停 2 小时", self._pause_2h),
            MenuItem("暂停到今天结束", self._pause_eod),
        )
        return Menu(
            MenuItem("显示设置", self._on_settings, default=True),
            MenuItem("立即提醒（测试）", self._on_test),
            MenuItem("重置计时器", self._on_reset),
            MenuItem("暂停提醒", pause_submenu,
                     enabled=lambda item: not self.app.is_paused()),
            MenuItem("恢复提醒", self._on_resume,
                     visible=lambda item: self.app.is_paused()),
            Menu.SEPARATOR,
            MenuItem(lambda item: self.app.status_text(), self._noop, enabled=False),
            Menu.SEPARATOR,
            MenuItem("退出", self._on_quit),
        )

    # ---- 菜单回调（运行在 pystray 线程，统一切回主线程）----
    def _on_settings(self, icon, item):
        self.app.schedule(self.app.show_settings)

    def _on_test(self, icon, item):
        self.app.schedule(self.app.test_reminder)

    def _on_reset(self, icon, item):
        self.app.schedule(self.app.reset_timer)

    def _pause_1h(self, icon, item):
        self.app.schedule(lambda: self.app.pause_for(60))

    def _pause_2h(self, icon, item):
        self.app.schedule(lambda: self.app.pause_for(120))

    def _pause_eod(self, icon, item):
        self.app.schedule(self.app.pause_until_end_of_day)

    def _on_resume(self, icon, item):
        self.app.schedule(self.app.resume)

    def _on_quit(self, icon, item):
        self.app.schedule(self.app.quit)

    def _noop(self, icon, item):
        pass

    # ---- 生命周期 ----
    def run(self):
        """阻塞运行；应放进 daemon 线程。"""
        self.icon.run()

    def update_menu(self):
        """刷新菜单与提示（暂停状态、统计变化时调用）。"""
        try:
            self.icon.title = "久坐提醒 · " + self.app.status_text()
            self.icon.update_menu()
        except Exception:
            pass

    def stop(self):
        try:
            self.icon.stop()
        except Exception:
            pass
