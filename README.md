# 模拟打字台（AutoTyper）

一款轻量的 Windows 模拟逐字录入工具，面向「禁止粘贴」的网页输入框、作业系统或表单场景。

- **桌面端（Python + pywebview + Win32 `SendInput`）**：原生 Unicode 按键事件注入，不走剪贴板粘贴，不受输入法中英文状态影响；采用北杉风格无边框亚克力窗体，内置节奏预设、窗口置顶、全局 `Esc` 急停与**断点继续打字**。
- **纯脚本备选版（PowerShell + WinForms + VBS）**：零编译、零第三方依赖，仅依赖 Windows 系统内置组件即可运行。

## 直接下载

- **Windows 桌面版（独立 `.exe`，约 17.1 MB）**：[下载 模拟打字台.exe](https://pub-3fbbf469ae374bcab05008f594ec09bd.r2.dev/tools/auto-typer.exe)
- **纯脚本备选包（含 `AutoTyper.ps1` 与 `启动模拟打字.vbs`）**：[下载 auto-typer-scripts.zip](https://northcedar.top/downloads/auto-typer-scripts.zip)

## 目录结构

```text
auto-typer/
├── src/
│   ├── app.py                # pywebview 无边框窗口与 JS 桥
│   ├── autotyper.ico / .png  # 应用图标
│   ├── make_icon.py          # 图标生成脚本
│   ├── lib/
│   │   ├── typer.py          # Win32 SendInput Unicode 引擎（含 Esc 急停与断点续打）
│   │   └── window_chrome.py  # Windows 11 原生亚克力、无边框拖拽/缩放与窗口置顶
│   └── ui/
│       ├── index.html
│       ├── style.css
│       └── app.js
├── AutoTyper.ps1             # 纯 PowerShell + WinForms 备选脚本
└── 启动模拟打字.vbs           # 双击无黑框启动 AutoTyper.ps1
```

## 本地运行与打包

```powershell
# 安装依赖
pip install pywebview pythonnet pyinstaller

# 直接从源码运行
python src/app.py

# 打包为单文件 exe
python -m PyInstaller --noconfirm --clean --onefile --noconsole `
  --name "模拟打字台" --icon autotyper.ico `
  --paths src --add-data "src/ui;ui" --add-data "src/autotyper.ico;." `
  --hidden-import clr --collect-all webview src/app.py
```

## 相关链接

- 博客介绍文章：[https://northcedar.top/posts/auto-typer/](https://northcedar.top/posts/auto-typer/)
- 造物台页面：[https://northcedar.top/forge/auto-typer/](https://northcedar.top/forge/auto-typer/)
