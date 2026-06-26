"""配置管理：读写 ~/.stand-up-reminder/config.json。"""

import json
import datetime
from pathlib import Path

CONFIG_DIR = Path.home() / ".stand-up-reminder"
CONFIG_PATH = CONFIG_DIR / "config.json"

DEFAULT_CONFIG = {
    "interval_minutes": 30,                        # 提醒间隔，5~120
    "snooze_minutes": 5,                           # 延后时间，1~30
    "user_name": "陈韵",                           # 用户名，用于 {name} 占位符
    "reminder_text": "{name}，该站起来活动一下啦！",   # 提醒文案
    "auto_dismiss_minutes": 2,                     # 弹窗无人理会多久后自动重提，1~10
    "work_hours_enabled": True,                    # 是否仅在工作时间提醒
    "work_start_hour": 9,                          # 工作开始整点，0~23
    "work_end_hour": 18,                           # 工作结束整点，0~23
    "work_days": [0, 1, 2, 3, 4],                  # 工作日，0=周一 … 6=周日
    "stats_date": "",                              # 统计所属日期（YYYY-MM-DD）
    "stats_reminded": 0,                           # 今日提醒次数
    "stats_stood_up": 0,                           # 今日起身次数
    "total_stood_up": 0,                           # 累计起身总次数（不按天清零）
}


def _clamp(value, low, high, default):
    """把 value 限制在 [low, high]，无法转成 int 时回退到 default。"""
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


class Config:
    """应用配置，启动时加载，修改后调用 save() 持久化。"""

    def __init__(self):
        self.data = dict(DEFAULT_CONFIG)
        self.load()

    def load(self):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            for key in DEFAULT_CONFIG:
                if key in loaded:
                    self.data[key] = loaded[key]
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            # 文件不存在或损坏：用默认配置并写回一份。
            self.save()
        self._normalize()

    def save(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        self._normalize()
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def _normalize(self):
        self.data["interval_minutes"] = _clamp(self.data["interval_minutes"], 5, 120, 30)
        self.data["snooze_minutes"] = _clamp(self.data["snooze_minutes"], 1, 30, 5)
        self.data["auto_dismiss_minutes"] = _clamp(self.data["auto_dismiss_minutes"], 1, 10, 2)
        self.data["work_start_hour"] = _clamp(self.data["work_start_hour"], 0, 23, 9)
        self.data["work_end_hour"] = _clamp(self.data["work_end_hour"], 0, 23, 18)
        self.data["work_hours_enabled"] = bool(self.data["work_hours_enabled"])
        # 工作日：去重、限定 0~6、保证非空。
        try:
            days = sorted({int(d) for d in self.data["work_days"] if 0 <= int(d) <= 6})
        except (TypeError, ValueError):
            days = list(DEFAULT_CONFIG["work_days"])
        self.data["work_days"] = days or list(DEFAULT_CONFIG["work_days"])
        if not str(self.data["user_name"]).strip():
            self.data["user_name"] = DEFAULT_CONFIG["user_name"]
        if not str(self.data["reminder_text"]).strip():
            self.data["reminder_text"] = DEFAULT_CONFIG["reminder_text"]

    # ---- 基本提醒参数 ----
    @property
    def interval_minutes(self):
        return self.data["interval_minutes"]

    @interval_minutes.setter
    def interval_minutes(self, value):
        self.data["interval_minutes"] = _clamp(value, 5, 120, 30)

    @property
    def snooze_minutes(self):
        return self.data["snooze_minutes"]

    @snooze_minutes.setter
    def snooze_minutes(self, value):
        self.data["snooze_minutes"] = _clamp(value, 1, 30, 5)

    @property
    def auto_dismiss_minutes(self):
        return self.data["auto_dismiss_minutes"]

    @auto_dismiss_minutes.setter
    def auto_dismiss_minutes(self, value):
        self.data["auto_dismiss_minutes"] = _clamp(value, 1, 10, 2)

    @property
    def user_name(self):
        return self.data["user_name"]

    @user_name.setter
    def user_name(self, value):
        value = str(value).strip()
        self.data["user_name"] = value or DEFAULT_CONFIG["user_name"]

    @property
    def reminder_text(self):
        return self.data["reminder_text"]

    @reminder_text.setter
    def reminder_text(self, value):
        value = str(value).strip()
        self.data["reminder_text"] = value or DEFAULT_CONFIG["reminder_text"]

    def format_message(self):
        """把文案里的 {name} 替换成用户名；占位符出错时原样返回。"""
        try:
            return self.reminder_text.format(name=self.user_name)
        except (KeyError, IndexError, ValueError):
            return self.reminder_text

    # ---- 工作时间 ----
    @property
    def work_hours_enabled(self):
        return self.data["work_hours_enabled"]

    @work_hours_enabled.setter
    def work_hours_enabled(self, value):
        self.data["work_hours_enabled"] = bool(value)

    @property
    def work_start_hour(self):
        return self.data["work_start_hour"]

    @work_start_hour.setter
    def work_start_hour(self, value):
        self.data["work_start_hour"] = _clamp(value, 0, 23, 9)

    @property
    def work_end_hour(self):
        return self.data["work_end_hour"]

    @work_end_hour.setter
    def work_end_hour(self, value):
        self.data["work_end_hour"] = _clamp(value, 0, 23, 18)

    @property
    def work_days(self):
        return list(self.data["work_days"])

    @work_days.setter
    def work_days(self, value):
        try:
            days = sorted({int(d) for d in value if 0 <= int(d) <= 6})
        except (TypeError, ValueError):
            days = list(DEFAULT_CONFIG["work_days"])
        self.data["work_days"] = days or list(DEFAULT_CONFIG["work_days"])

    def is_within_work_hours(self, now=None):
        """当前是否处于允许提醒的工作时间。未启用工作时间限制时恒为 True。"""
        if not self.work_hours_enabled:
            return True
        now = now or datetime.datetime.now()
        if now.weekday() not in self.work_days:
            return False
        return self.work_start_hour <= now.hour < self.work_end_hour

    # ---- 每日统计 ----
    def _roll_day(self):
        """跨天时把今日统计清零。"""
        today = datetime.date.today().isoformat()
        if self.data.get("stats_date") != today:
            self.data["stats_date"] = today
            self.data["stats_reminded"] = 0
            self.data["stats_stood_up"] = 0
            self.save()

    def record_reminded(self):
        self._roll_day()
        self.data["stats_reminded"] = int(self.data.get("stats_reminded", 0)) + 1
        self.save()

    def record_stood_up(self):
        self._roll_day()
        self.data["stats_stood_up"] = int(self.data.get("stats_stood_up", 0)) + 1
        self.data["total_stood_up"] = int(self.data.get("total_stood_up", 0)) + 1
        self.save()

    def today_stats(self):
        """返回 (今日提醒次数, 今日起身次数)。"""
        self._roll_day()
        return (int(self.data.get("stats_reminded", 0)),
                int(self.data.get("stats_stood_up", 0)))

    @property
    def total_stood_up(self):
        """累计起身总次数（不按天清零，用于里程碑文案）。"""
        return int(self.data.get("total_stood_up", 0))
