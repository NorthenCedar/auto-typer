# -*- coding: utf-8 -*-
"""打字台 · 北杉风格亚克力无边框模拟打字桌面端。"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import importlib.util
import os
import sys
from pathlib import Path


def _base_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


BASE_DIR = _base_dir()
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


def _webview_lib_dir() -> Path | None:
    try:
        spec = importlib.util.find_spec("webview")
    except Exception:
        spec = None
    if spec is not None:
        for loc in list(getattr(spec, "submodule_search_locations", None) or []):
            d = Path(loc) / "lib"
            if d.is_dir():
                return d
    for candidate in (
        BASE_DIR / "webview" / "lib",
        Path(sys.prefix) / "Lib" / "site-packages" / "webview" / "lib",
    ):
        if candidate.is_dir():
            return candidate
    return None


# ★★ 必须在 import webview 之前手工加载 WebView2 程序集（复用 blog-desk 实测方案）
_VIEW2_READY = False
try:
    import clr  # type: ignore

    _libdir = _webview_lib_dir()
    if _libdir:
        for _dll_name in (
            "Microsoft.Web.WebView2.Core.dll",
            "Microsoft.Web.WebView2.WinForms.dll",
        ):
            _dll = _libdir / _dll_name
            if _dll.is_file():
                clr.AddReference(str(_dll))
    _VIEW2_READY = True
except Exception:
    _VIEW2_READY = False


from lib.typer import TypingEngine, get_clipboard_text  # noqa: E402
from lib.window_chrome import (  # noqa: E402
    EDGE_HIT,
    HTCAPTION,
    enable_acrylic,
    respect_work_area,
    set_window_topmost,
    start_native_nc_action,
)

WINDOW_TITLE = "打字台 · 模拟录入"


def _user32():
    u = getattr(_user32, "_h", None)
    if u is None:
        u = ctypes.WinDLL("user32", use_last_error=True)
        u.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
        u.FindWindowW.restype = wt.HWND
        u.IsZoomed.argtypes = [wt.HWND]
        u.IsZoomed.restype = wt.BOOL
        _user32._h = u
    return u


class TyperApi:
    """暴露给前端的 JS 桥。所有窗口/控件引用均以下划线开头，避免 pywebview 递归扫描。"""

    def __init__(self, init_size=(960, 650)) -> None:
        self._win = None
        self._form = None
        self._hwnd = 0
        self._init_size = (int(init_size[0]), int(init_size[1]))
        self._maxed = False
        self._topmost = False
        self._engine = TypingEngine()

    def _resolve_hwnd(self) -> int:
        if self._hwnd:
            return self._hwnd
        try:
            return int(_user32().FindWindowW(None, WINDOW_TITLE) or 0)
        except Exception:
            return 0

    def _is_maxed(self) -> bool:
        hwnd = self._resolve_hwnd()
        if hwnd:
            try:
                return bool(_user32().IsZoomed(wt.HWND(hwnd)))
            except Exception:
                pass
        return self._maxed

    # ---- 窗口控制 ----
    def win_min(self):
        try:
            self._win.minimize()
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def win_max(self):
        try:
            maxed = self._is_maxed()
            if maxed:
                self._win.restore()
                try:
                    self._win.resize(*self._init_size)
                except Exception:
                    pass
            else:
                self._win.maximize()
            self._maxed = not maxed
            return {"ok": True, "maximized": self._maxed}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def win_close(self):
        try:
            self._engine.stop()
            self._win.destroy()
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def win_begin_drag(self):
        hwnd = self._resolve_hwnd()
        if not hwnd:
            return {"ok": False}
        ok = start_native_nc_action(self._form, hwnd, HTCAPTION)
        return {"ok": bool(ok)}

    def win_begin_resize(self, edge: str):
        if self._is_maxed():
            return {"ok": False, "maximized": True}
        hwnd = self._resolve_hwnd()
        hit = EDGE_HIT.get(str(edge or "").lower())
        if not hwnd or not hit:
            return {"ok": False}
        ok = start_native_nc_action(self._form, hwnd, hit)
        return {"ok": bool(ok)}

    def win_set_topmost(self, enabled: bool):
        self._topmost = bool(enabled)
        hwnd = self._resolve_hwnd()
        ok = set_window_topmost(hwnd, self._topmost)
        return {"ok": ok, "topmost": self._topmost}

    # ---- 业务接口 ----
    def get_clipboard(self):
        try:
            return {"ok": True, "text": get_clipboard_text()}
        except Exception as e:
            return {"ok": False, "error": str(e), "text": ""}

    def start_typing(
        self,
        text: str,
        delay_sec: float = 3.0,
        interval_ms: float = 28.0,
        jitter: bool = True,
        punctuation_pause: bool = True,
    ):
        return self._engine.start(
            text=text,
            delay_sec=delay_sec,
            interval_ms=interval_ms,
            jitter=jitter,
            punctuation_pause=punctuation_pause,
        )

    def resume_typing(
        self,
        text: str,
        delay_sec: float = 3.0,
        interval_ms: float = 28.0,
        jitter: bool = True,
        punctuation_pause: bool = True,
    ):
        return self._engine.resume(
            text=text,
            delay_sec=delay_sec,
            interval_ms=interval_ms,
            jitter=jitter,
            punctuation_pause=punctuation_pause,
        )

    def reset_resume(self):
        return self._engine.reset_resume()

    def stop_typing(self):
        return self._engine.stop()

    def get_status(self):
        return self._engine.get_status()


def main() -> int:
    import webview

    ui_index = BASE_DIR / "ui" / "index.html"
    init_w, init_h = 960, 650
    api = TyperApi(init_size=(init_w, init_h))

    win = webview.create_window(
        WINDOW_TITLE,
        url=ui_index.as_uri(),
        js_api=api,
        width=init_w,
        height=init_h,
        min_size=(700, 500),
        frameless=True,
        easy_drag=False,
        background_color="#0b100e",
        text_select=True,
    )
    api._win = win

    native_hook = None
    acrylic = False

    def configure_window(window):
        nonlocal native_hook, acrylic
        if not sys.platform.startswith("win") or window.native is None:
            return
        api._form = window.native
        api._hwnd = window.native.Handle.ToInt64()
        try:
            ico_path = BASE_DIR / "autotyper.ico"
            if ico_path.is_file():
                from System.Drawing import Icon  # type: ignore

                window.native.Icon = Icon(str(ico_path))
        except Exception:
            pass
        try:
            native_hook = respect_work_area(api._hwnd)
        except OSError:
            pass
        try:
            acrylic = enable_acrylic(window.native)
        except Exception:
            acrylic = False

    def on_loaded(window):
        if acrylic:
            try:
                window.evaluate_js("document.documentElement.setAttribute('data-acrylic', '1')")
            except Exception:
                pass

    win.events.before_show += configure_window
    win.events.loaded += on_loaded

    webview.start(gui="edgechromium" if _VIEW2_READY else None, debug=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
