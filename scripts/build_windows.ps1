# 本地打包 Windows 单文件 exe（命令与 GitHub Actions 保持一致）。
# 用法（在项目根目录）：  powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

# 优先用项目自带的虚拟环境，否则用 PATH 上的 python
$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }

Push-Location $root
try {
    & $py -m pip install -r requirements.txt -r requirements-dev.txt
    & $py -m PyInstaller --noconfirm --clean --onefile --windowed `
        --name StandUpReminder --icon assets/icon.ico `
        --collect-data ttkbootstrap --paths src src/main.py
    Write-Host "`n打包完成 -> dist\StandUpReminder.exe" -ForegroundColor Green
}
finally {
    Pop-Location
}
