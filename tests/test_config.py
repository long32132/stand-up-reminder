"""Config 的单元测试：默认值、范围限制、占位符替换、持久化、工作时间、统计。"""

import datetime
import importlib
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))


@pytest.fixture
def config_module(tmp_path, monkeypatch):
    """每个测试用独立的临时配置目录，避免污染真实 ~/.stand-up-reminder。"""
    import config as config_mod
    importlib.reload(config_mod)
    monkeypatch.setattr(config_mod, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config_mod, "CONFIG_PATH", tmp_path / "config.json")
    return config_mod


def test_defaults(config_module):
    cfg = config_module.Config()
    assert cfg.interval_minutes == 30
    assert cfg.snooze_minutes == 5
    assert cfg.user_name == "陈韵"


def test_interval_clamped(config_module):
    cfg = config_module.Config()
    cfg.interval_minutes = 999
    assert cfg.interval_minutes == 120
    cfg.interval_minutes = 1
    assert cfg.interval_minutes == 5


def test_snooze_clamped(config_module):
    cfg = config_module.Config()
    cfg.snooze_minutes = 0
    assert cfg.snooze_minutes == 1
    cfg.snooze_minutes = 100
    assert cfg.snooze_minutes == 30


def test_empty_name_falls_back(config_module):
    cfg = config_module.Config()
    cfg.user_name = "   "
    assert cfg.user_name == "陈韵"


def test_format_message(config_module):
    cfg = config_module.Config()
    cfg.user_name = "小明"
    cfg.reminder_text = "{name}，站起来！"
    assert cfg.format_message() == "小明，站起来！"


def test_format_message_bad_placeholder(config_module):
    cfg = config_module.Config()
    cfg.reminder_text = "未知占位符 {foo}"
    # 不应抛异常，原样返回。
    assert cfg.format_message() == "未知占位符 {foo}"


def test_save_and_reload(config_module):
    cfg = config_module.Config()
    cfg.interval_minutes = 45
    cfg.user_name = "测试"
    cfg.save()

    cfg2 = config_module.Config()
    assert cfg2.interval_minutes == 45
    assert cfg2.user_name == "测试"


def test_auto_dismiss_clamped(config_module):
    cfg = config_module.Config()
    cfg.auto_dismiss_minutes = 99
    assert cfg.auto_dismiss_minutes == 10
    cfg.auto_dismiss_minutes = 0
    assert cfg.auto_dismiss_minutes == 1


def test_work_hours_disabled_always_true(config_module):
    cfg = config_module.Config()
    cfg.work_hours_enabled = False
    # 周日凌晨 3 点也应允许提醒。
    sunday_3am = datetime.datetime(2026, 6, 28, 3, 0)
    assert cfg.is_within_work_hours(sunday_3am) is True


def test_work_hours_window(config_module):
    cfg = config_module.Config()
    cfg.work_hours_enabled = True
    cfg.work_start_hour = 9
    cfg.work_end_hour = 18
    cfg.work_days = [0, 1, 2, 3, 4]  # 周一至周五
    wed_10 = datetime.datetime(2026, 6, 24, 10, 0)   # 周三 10:00
    wed_20 = datetime.datetime(2026, 6, 24, 20, 0)   # 周三 20:00
    sun_10 = datetime.datetime(2026, 6, 28, 10, 0)   # 周日 10:00
    assert cfg.is_within_work_hours(wed_10) is True
    assert cfg.is_within_work_hours(wed_20) is False
    assert cfg.is_within_work_hours(sun_10) is False


def test_work_days_sanitized(config_module):
    cfg = config_module.Config()
    cfg.work_days = [0, 0, 9, 5, -1, 6]  # 去重 + 过滤越界
    assert cfg.work_days == [0, 5, 6]
    cfg.work_days = []                    # 空则回退默认
    assert cfg.work_days == [0, 1, 2, 3, 4]


def test_stats_record_and_reset(config_module):
    cfg = config_module.Config()
    cfg.record_reminded()
    cfg.record_reminded()
    cfg.record_stood_up()
    assert cfg.today_stats() == (2, 1)

    # 模拟“昨天”的统计，今天应自动清零。
    cfg.data["stats_date"] = "2000-01-01"
    assert cfg.today_stats() == (0, 0)


def test_total_stood_up_never_resets(config_module):
    cfg = config_module.Config()
    cfg.record_stood_up()
    cfg.record_stood_up()
    assert cfg.total_stood_up == 2
    # 跨天后今日清零，但累计总数保留。
    cfg.data["stats_date"] = "2000-01-01"
    assert cfg.today_stats() == (0, 0)
    assert cfg.total_stood_up == 2
