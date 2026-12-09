<p align="center">
  <img src="src/autotyper.png" width="96" height="96" alt="模拟打字台图标" />
</p>

<h1 align="center">模拟打字台（AutoTyper）</h1>

<p align="center">
  轻量、零剪贴板依赖的 Windows 原生模拟逐字录入工具。<br/>
  SendInput Unicode 注入 · 四档打字节奏 · 窗口置顶 · 全局 Esc 急停与断点续打 · 附纯脚本备选
</p>

<p align="center">
  <a href="https://pub-3fbbf469ae374bcab05008f594ec09bd.r2.dev/tools/auto-typer.exe">下载桌面版 (.exe)</a> ·
  <a href="https://northcedar.top/downloads/auto-typer-scripts.zip">下载纯脚本备选包 (.zip)</a> ·
  <a href="https://northcedar.top/posts/auto-typer/">实现文章</a> ·
  <a href="https://northcedar.top/forge/auto-typer/">造物台主页</a>
</p>

---

## 为什么做这个项目

写作业或填在线表单时，经常会遇到禁止 `Ctrl+V` 粘贴的网页输入框。传统基于 `SendKeys` 的脚本虽然简单，但极易受中英文输入法状态影响，遇到 `+`、`^`、`%`、`~`、括号等特殊字符还会误触发快捷键。

**模拟打字台（AutoTyper）** 底层改用 Win32 原生 `user32.SendInput` + `KEYEVENTF_UNICODE` 直接向当前焦点窗口注入 UTF-16 字符事件：

- **完全不走剪贴板**：即使网页拦截 `paste` 事件、禁用右键菜单也能正常录入；
- **无视输入法状态**：中英文混排、全半角标点与换行符都能按原样逐字输入；
- **沿用北杉桌面端视觉**：`pywebview` + Windows 11 原生亚克力无边框窗体 + 四边四角原生缩放与悬停高亮红绿灯窗控。

---

## 核心功能

| 模块 | 说明 |
| --- | --- |
| **原生 SendInput 引擎** | 纯 Win32 `SendInput` Unicode 注入，不碰剪贴板、不受输入法干扰；换行与制表符走 `VK_RETURN` / `VK_TAB`。 |
| **四档节奏预设** | 内置「自然打字（28ms）」「极速录入（8ms）」「拟真思考（55ms）」与「自定义参数」，支持随机微抖动与标点/换行微停顿。 |
| **全局 `Esc` 急停 + 断点续打** | 录入中途随时按 `Esc` 立刻暂停并记住进度，底部自动亮出绿色 **「继续打字」** 按钮，切回焦点即可从下一个字接着录入。 |
| **窗口置顶与剪贴板导入** | 支持窗口置顶贴在目标网页旁实时查看进度条、字数与预计耗时；一键导入剪贴板文本。 |
| **纯脚本零编译备选** | 仓库附带 `AutoTyper.ps1` + `启动模拟打字.vbs`，不方便运行 `.exe` 的电脑上可零依赖直接双击启动。 |

---

## 界面预览

<p align="center">
  <img src="assets/preview-main.jpg" alt="模拟打字台主界面" width="49%" />
  <img src="assets/preview-typing.jpg" alt="模拟打字台实测逐字录入" width="49%" />
</p>

---

## 直接下载与使用

### 1. 桌面版（推荐 · 独立 `.exe`，约 17.1 MB）

- 直接下载：[模拟打字台.exe](https://pub-3fbbf469ae374bcab05008f594ec09bd.r2.dev/tools/auto-typer.exe)（无需安装 Python，依赖 Windows 10/11 自带的 WebView2）。
- 用法：粘贴或「剪贴板导入」正文 → 选好节奏预设 → 点 **「开始模拟打字」** → 在倒计时内点一下目标输入框即可。
- 中途按 **`Esc`** 暂停后，点绿色 **「继续打字」** 可从断点接着录入，点 **「重新开始」** 则从头录入。

### 2. 纯脚本备选包（零编译 · `ps1` + `vbs`）

- 直接下载：[auto-typer-scripts.zip](https://northcedar.top/downloads/auto-typer-scripts.zip)（或直接使用本仓库根目录的 `AutoTyper.ps1` 与 `启动模拟打字.vbs`）。
- 解压后双击 **`启动模拟打字.vbs`** 即可无黑框弹出图形界面；若限制运行 `.vbs`，右键 **`AutoTyper.ps1`** 选择「使用 PowerShell 运行」（建议先将输入法切至英文状态）。

---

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
├── assets/                   # README 预览截图
├── AutoTyper.ps1             # 纯 PowerShell + WinForms 备选脚本
└── 启动模拟打字.vbs           # 双击无黑框启动 AutoTyper.ps1
```

---

## 从源码运行与打包

需要 Windows 10/11、WebView2 与 Python 3.10+：

```powershell
git clone https://github.com/NorthenCedar/auto-typer.git
cd auto-typer

# 安装依赖
pip install pywebview pythonnet pyinstaller

# 从源码直接运行
python src/app.py

# 打包为单文件 exe
python -m PyInstaller --noconfirm --clean --onefile --noconsole `
  --name "模拟打字台" --icon autotyper.ico `
  --paths src --add-data "src/ui;ui" --add-data "src/autotyper.ico;." `
  --hidden-import clr --collect-all webview src/app.py
```
