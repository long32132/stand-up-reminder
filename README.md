# 久坐提醒 · Stand Up Reminder

一个常驻系统托盘的久坐提醒小工具。到点弹出置顶提醒，催你站起来活动一下。

> 灵感来源：我老婆陈韵上班总忘记站起来活动 🙂

Windows 优先，代码同时兼容 macOS。

---

## 下载安装（普通用户，推荐）

不想折腾环境的话，直接去 [**Releases**](../../releases) 页面下载对应系统的安装包：

- **Windows**：下载 `StandUpReminder.exe`，**双击即用**，无需安装 Python。
  - 首次运行若弹出蓝色「Windows 已保护你的电脑」（SmartScreen），点 **更多信息 → 仍要运行** 即可（因为这是个人项目、未做付费代码签名，属正常提示）。
- **macOS**（实验性）：下载 `StandUpReminder-macos.zip`，解压后**右键 → 打开**（首次需如此绕过 Gatekeeper）。
  - macOS 上托盘行为尚未在真机充分验证，若异常，建议改用「从源码运行」。

> 运行后程序会安静地待在系统托盘（小茶杯图标），到点从右下角弹出温暖提醒。

---

## 功能

- 🧊 **系统托盘常驻**：不占任务栏，安静地待在右下角。
- ⏱️ **可配置提醒间隔**：默认 30 分钟，可设 5~120 分钟。
- ☕ **温暖治愈系提醒卡片**：到点时从屏幕**右下角**像通知一样轻轻滑入（淡入上移 + 微弱呼吸动效），暖白卡片、圆角暖橙按钮，温柔不咄咄逼人。
  - 文案支持 `{name}` 占位符，默认 “陈韵，该站起来活动一下啦！”
  - 附带温柔鼓励语 + **今日提醒/起身次数**，让坚持有正反馈。
  - **起来了** → 重置计时器，重新开始。
  - **再等 X 分钟** → 延后提醒，X 默认 5 分钟（可设 1~30）。
  - 卡片会**一直温柔地待着，直到你点其中一个按钮**，不自动消失也不打断你。
- 🧪 **立即提醒（测试）**：托盘菜单一键弹出提醒，方便随时验证效果（不计入当日统计、忽略工作时间限制）。
- ⏸️ **定时暂停**：暂停 1 小时 / 2 小时 / 到今天结束，到点**自动恢复**，不怕开完会忘记开回来。
- 🕘 **工作时间段**：可设只在工作时间（默认周一~周五 9:00–18:00）提醒，下班和周末安静。
- 🚀 **开机自动启动**：设置里一键开启，登录 Windows 即在托盘待命（仅 Windows，无需管理员）。
- 📊 **每日小统计**：今日提醒 / 起身次数，托盘菜单与弹窗都能看到，每天自动清零。
- 🖱️ **托盘右键菜单**：显示设置 / 立即提醒 / 重置计时器 / 定时暂停·恢复 / 退出。
- ⚙️ **设置窗口**：随时修改间隔、延后、自动重提、用户名、文案、工作时间、自动启动。
- 🪟 **关闭主窗口 = 隐藏到托盘**，不会退出程序。
- 💾 **配置 + 统计持久化**：保存在 `~/.stand-up-reminder/config.json`。

> 💡 **提示**：默认开启了「仅工作时间提醒」。如果你在晚上或周末测试时没看到弹窗，属正常——点托盘菜单的 **「立即提醒（测试）」** 即可立刻验证，它会跳过时间限制。

---

## 技术栈

| 用途 | 库 |
| --- | --- |
| Python | 3.10+ |
| UI 框架 | [ttkbootstrap](https://ttkbootstrap.readthedocs.io/)（设置页，`cosmo` 基础 + 暖色定制）；提醒卡片用纯 tkinter 自绘以获得圆角、动画与完全自由的配色 |
| 系统托盘 | [pystray](https://github.com/moses-palmer/pystray) |
| 图标绘制 | [Pillow](https://python-pillow.org/) |

设计要点：所有 tkinter 操作都在主线程，计时器用 `tk.after()` 实现；pystray 跑在 daemon 线程，菜单回调通过 `root.after(0, ...)` 切回主线程。

---

## 安装

需要 Python 3.10 或更高版本。

```bash
# 1. 进入项目目录
cd stand-up-reminder

# 2. 创建并激活虚拟环境
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Windows (cmd)
.venv\Scripts\activate.bat
# macOS / Linux
source .venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt
```

---

## 运行

```bash
python src/main.py
```

启动后程序直接隐藏到系统托盘（不会弹窗）。在托盘图标（小茶杯）上：

- **左键 / 双击** 或 右键菜单的 “显示设置”：打开设置窗口。
- **右键** 打开菜单：暂停/恢复、重置计时器、退出。

---

## 项目结构

```
stand-up-reminder/
├── src/
│   ├── main.py       # 入口
│   ├── app.py        # 应用主类，组装所有模块 + 设置窗口
│   ├── timer.py      # 计时器（tk.after 实现，支持暂停/恢复）
│   ├── reminder.py   # 提醒卡片（右下角滑入，温暖治愈系）
│   ├── feedback.py   # 起身成功后的暖心反馈卡片（渐变 + 奖章 + 星光）
│   ├── tray.py       # 系统托盘（pystray，小茶杯图标）
│   ├── config.py     # 配置管理（JSON 读写）
│   ├── messages.py   # 鼓励语 / 里程碑文案集中地
│   ├── theme.py      # 暖色配色与字体
│   ├── widgets.py    # 自绘圆角按钮等组件
│   └── autostart.py  # 开机自启（Windows 注册表）
├── tests/            # 单元测试（pytest）
├── scripts/          # 打包脚本、图标生成
├── .github/workflows/release.yml  # CI：自动构建 Win/Mac 安装包
├── requirements.txt          # 运行依赖
├── requirements-dev.txt      # 打包依赖（pyinstaller）
├── README.md
└── .gitignore
```

---

## 测试

```bash
pip install pytest
pytest
```

---

## 打包与发版（开发者）

**本地打包 Windows exe：**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
# 产物：dist\StandUpReminder.exe
```

**云端自动发版（Windows + macOS）：**

打一个版本标签并推送，[GitHub Actions](.github/workflows/release.yml) 会在 Windows 和 macOS 云端各打一个包，自动创建 Release 并上传：

```bash
git tag v1.0.0
git push origin v1.0.0
```

> macOS 安装包必须在 macOS 上构建（PyInstaller 不支持跨系统打包），所以借助 GitHub Actions 的 macOS runner 自动完成——本机无需 Mac。两端的 exe / app 均未做代码签名，分发时会有系统安全提示，属正常。

---

## 配置文件

位于 `~/.stand-up-reminder/config.json`，由设置窗口自动管理，一般无需手动编辑：

```json
{
  "interval_minutes": 30,
  "snooze_minutes": 5,
  "user_name": "陈韵",
  "reminder_text": "{name}，该站起来活动一下啦！",
  "auto_dismiss_minutes": 2,
  "work_hours_enabled": true,
  "work_start_hour": 9,
  "work_end_hour": 18,
  "work_days": [0, 1, 2, 3, 4],
  "stats_date": "2026-06-25",
  "stats_reminded": 0,
  "stats_stood_up": 0
}
```

> `work_days` 中 `0=周一 … 6=周日`；`stats_*` 为当日统计，跨天自动清零，一般无需手动改动。
