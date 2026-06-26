"""温暖文案集中地：提醒卡片的鼓励语 + 起身成功后的暖心反馈。

想加新句子，直接往下面的列表里塞即可。
"""

import collections

# 起身反馈的结构化结果：title 短（不会换行）、body 是温暖句子、milestone 是否里程碑
Feedback = collections.namedtuple("Feedback", "title body milestone")

# 提醒卡片上（点按钮之前）显示的温柔鼓励语
REMINDER_ENCOURAGEMENTS = [
    "起来走一走，给眼睛和肩膀放个假 ~",
    "去接杯热水，顺便伸个懒腰吧 ☕",
    "站一会儿，让身体松快松快 🌿",
    "慢慢起身，深呼吸三次，很舒服的 ✨",
    "离开椅子一小会儿，世界依旧温柔 🌤️",
]

# 起身成功后（点了「起来了」）的暖心夸夸，随机轮换
STANDUP_PRAISES = [
    "你很棒，给自己一个微笑吧 😊",
    "你的腰椎会感谢你的 💛",
    "又一次对自己温柔，真好 🌷",
    "起来走两步，身体轻盈了不少吧 🍃",
    "看，坚持没那么难，对吧 ✨",
    "颈椎和眼睛都悄悄松了口气 😌",
    "每一次起身，都是在好好爱自己 💗",
    "干得漂亮，继续保持这份自律 👏",
    "身体记得你的每一次温柔对待 🌱",
]

# 累计起身次数到达里程碑时的专属话语（次数放在标题里，这里只写温暖句子）
STANDUP_MILESTONES = {
    1: "万事开头难，你已经迈出了第一步 🌱",
    5: "好习惯正在生根发芽 🌿",
    10: "你的腰椎正在偷偷感谢你 💛",
    20: "坚持的样子，真好看 ✨",
    50: "你对自己真的很好 🌸",
    100: "这份自律值得骄傲，抱抱你 🎉",
    200: "你早已把善待自己变成了习惯 🏆",
    365: "像守护每一天那样守护着自己 🌟",
}


def reminder_encouragement(n):
    """按计数轮换一条提醒鼓励语。"""
    return REMINDER_ENCOURAGEMENTS[n % len(REMINDER_ENCOURAGEMENTS)]


def standup_feedback(total):
    """起身成功后的暖心反馈（结构化）。

    total 为累计起身总次数（不按天清零）。命中里程碑时把次数放进短标题，
    避免长句从中间别扭换行。
    """
    if total in STANDUP_MILESTONES:
        return Feedback(title=f"第 {total} 次达成！",
                        body=STANDUP_MILESTONES[total], milestone=True)
    body = STANDUP_PRAISES[total % len(STANDUP_PRAISES)] if STANDUP_PRAISES else "你做到了"
    return Feedback(title="你做到了", body=body, milestone=False)
