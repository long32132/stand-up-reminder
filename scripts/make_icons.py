"""生成应用图标：assets/icon.ico（Windows / 快捷方式）+ assets/icon.icns（macOS）。

复用 src/tray.py 里的小茶杯画法，保证图标与托盘一致。
用法：python scripts/make_icons.py
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from tray import create_icon_image  # noqa: E402

ASSETS = os.path.join(ROOT, "assets")
os.makedirs(ASSETS, exist_ok=True)

# Windows .ico（多尺寸）
create_icon_image(256).save(
    os.path.join(ASSETS, "icon.ico"),
    sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
)

# macOS .icns（从一张大图生成）
try:
    create_icon_image(1024).save(os.path.join(ASSETS, "icon.icns"))
    print("wrote icon.ico + icon.icns ->", ASSETS)
except Exception as exc:  # pragma: no cover - 平台/Pillow 差异兜底
    print("icon.ico written; icns skipped:", exc)
