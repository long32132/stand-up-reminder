"""messages 模块：里程碑与轮换文案的选择逻辑。"""

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))

import messages


def test_milestone_feedback():
    fb = messages.standup_feedback(10)
    assert fb.milestone is True
    assert fb.title == "第 10 次达成！"
    assert fb.body == messages.STANDUP_MILESTONES[10]


def test_non_milestone_feedback():
    fb = messages.standup_feedback(3)  # 非里程碑
    assert fb.milestone is False
    assert fb.title == "你做到了"
    assert fb.body in messages.STANDUP_PRAISES


def test_feedback_always_nonempty():
    for n in range(0, 120):
        fb = messages.standup_feedback(n)
        assert fb.title and fb.body
    for n in range(0, 20):
        assert messages.reminder_encouragement(n)
