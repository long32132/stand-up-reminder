"""计时器：基于 tk.after 在主线程上调度，避免 threading 与 tkinter 混用。"""

import time


class Timer:
    """到点触发 on_fire；支持暂停 / 恢复（保留剩余时间）。"""

    def __init__(self, root, on_fire):
        self.root = root
        self.on_fire = on_fire
        self._after_id = None
        self._end_time = None       # monotonic 时间戳，预计触发时刻
        self._remaining = None      # 暂停时保存的剩余秒数
        self.paused = False

    def start(self, minutes):
        """重新开始计时，minutes 分钟后触发。"""
        self.cancel()
        self.paused = False
        self._arm(float(minutes) * 60.0)

    def _arm(self, seconds):
        seconds = max(0.0, seconds)
        self._end_time = time.monotonic() + seconds
        self._after_id = self.root.after(int(seconds * 1000), self._fire)

    def _fire(self):
        self._after_id = None
        self._end_time = None
        if not self.paused:
            self.on_fire()

    def cancel(self):
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None
        self._end_time = None
        self._remaining = None

    def pause(self):
        if self.paused:
            return
        self.paused = True
        if self._end_time is not None:
            self._remaining = max(0.0, self._end_time - time.monotonic())
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None
        self._end_time = None

    def resume(self):
        if not self.paused:
            return
        self.paused = False
        seconds = self._remaining if self._remaining is not None else 0.0
        self._remaining = None
        self._arm(seconds)

    def remaining_seconds(self):
        if self.paused and self._remaining is not None:
            return self._remaining
        if self._end_time is not None:
            return max(0.0, self._end_time - time.monotonic())
        return 0.0
