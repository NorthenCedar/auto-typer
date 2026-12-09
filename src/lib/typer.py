# -*- coding: utf-8 -*-
"""Windows SendInput Unicode 模拟打字引擎（不走剪贴板粘贴，支持全局 Esc 急停）。"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import random
import threading
import time

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004

VK_TAB = 0x09
VK_RETURN = 0x0D
VK_ESCAPE = 0x1B

CF_UNICODETEXT = 13

ULONG_PTR = ctypes.c_size_t


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _anonymous_ = ("_union",)
    _fields_ = [
        ("type", wintypes.DWORD),
        ("_union", _INPUT_UNION),
    ]


user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
user32.SendInput.restype = wintypes.UINT
user32.GetAsyncKeyState.argtypes = (ctypes.c_int,)
user32.GetAsyncKeyState.restype = wintypes.SHORT
user32.OpenClipboard.argtypes = (wintypes.HWND,)
user32.OpenClipboard.restype = wintypes.BOOL
user32.CloseClipboard.argtypes = ()
user32.CloseClipboard.restype = wintypes.BOOL
user32.IsClipboardFormatAvailable.argtypes = (wintypes.UINT,)
user32.IsClipboardFormatAvailable.restype = wintypes.BOOL
user32.GetClipboardData.argtypes = (wintypes.UINT,)
user32.GetClipboardData.restype = wintypes.HANDLE
kernel32.GlobalLock.argtypes = (wintypes.HGLOBAL,)
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalUnlock.argtypes = (wintypes.HGLOBAL,)
kernel32.GlobalUnlock.restype = wintypes.BOOL


PUNCTUATION_PAUSE = set("，。！？；：、,.!?;:")


def get_clipboard_text() -> str:
    """用纯 Win32 API 安全读取剪贴板 Unicode 文本，不依赖任何 GUI 线程。"""
    if not user32.IsClipboardFormatAvailable(CF_UNICODETEXT):
        return ""
    if not user32.OpenClipboard(None):
        return ""
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return ""
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return ""
        try:
            return ctypes.wstring_at(ptr)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def _send_inputs(inputs: list[INPUT]) -> int:
    n = len(inputs)
    arr = (INPUT * n)(*inputs)
    return int(user32.SendInput(n, arr, ctypes.sizeof(INPUT)))


def send_vk(vk_code: int) -> None:
    down = INPUT(
        type=INPUT_KEYBOARD,
        ki=KEYBDINPUT(wVk=vk_code, wScan=0, dwFlags=0, time=0, dwExtraInfo=0),
    )
    up = INPUT(
        type=INPUT_KEYBOARD,
        ki=KEYBDINPUT(
            wVk=vk_code, wScan=0, dwFlags=KEYEVENTF_KEYUP, time=0, dwExtraInfo=0
        ),
    )
    _send_inputs([down, up])


def send_unicode_char(ch: str) -> None:
    utf16_bytes = ch.encode("utf-16-le")
    inputs: list[INPUT] = []
    for i in range(0, len(utf16_bytes), 2):
        code_unit = int.from_bytes(utf16_bytes[i : i + 2], "little")
        inputs.append(
            INPUT(
                type=INPUT_KEYBOARD,
                ki=KEYBDINPUT(
                    wVk=0,
                    wScan=code_unit,
                    dwFlags=KEYEVENTF_UNICODE,
                    time=0,
                    dwExtraInfo=0,
                ),
            )
        )
        inputs.append(
            INPUT(
                type=INPUT_KEYBOARD,
                ki=KEYBDINPUT(
                    wVk=0,
                    wScan=code_unit,
                    dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP,
                    time=0,
                    dwExtraInfo=0,
                ),
            )
        )
    if inputs:
        _send_inputs(inputs)


def is_esc_pressed() -> bool:
    return bool(user32.GetAsyncKeyState(VK_ESCAPE) & 0x8000)


class TypingEngine:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._worker: threading.Thread | None = None
        self._last_text = ""
        self._resume_index = 0
        self._state = {
            "phase": "idle",       # idle | countdown | typing | done | stopped
            "remaining": 0.0,
            "typed": 0,
            "total": 0,
            "can_resume": False,
            "resume_index": 0,
            "message": "就绪 · 等待开始",
        }

    def get_status(self) -> dict:
        with self._lock:
            return dict(self._state)

    def _update(self, **patch) -> None:
        with self._lock:
            self._state.update(patch)

    def reset_resume(self) -> dict:
        with self._lock:
            if self._state["phase"] in ("countdown", "typing"):
                return {"ok": False}
            self._last_text = ""
            self._resume_index = 0
            self._state["can_resume"] = False
            self._state["resume_index"] = 0
        return {"ok": True}

    def start(
        self,
        text: str,
        delay_sec: float = 3.0,
        interval_ms: float = 28.0,
        jitter: bool = True,
        punctuation_pause: bool = True,
        start_index: int = 0,
    ) -> dict:
        with self._lock:
            if self._state["phase"] in ("countdown", "typing"):
                return {"ok": False, "error": "正在输入中，请先停止"}

        normalized = (text or "").replace("\r\n", "\n").replace("\r", "\n")
        if not normalized:
            return {"ok": False, "error": "请先输入或粘贴待录入的文本"}

        total = len(normalized)
        start_idx = max(0, min(total, int(start_index or 0)))
        if start_idx >= total:
            return {"ok": False, "error": "当前文本已全部录入完成"}

        delay_sec = max(0.0, min(30.0, float(delay_sec)))
        interval_ms = max(0.0, min(500.0, float(interval_ms)))

        with self._lock:
            self._last_text = normalized
            self._resume_index = start_idx

        self._stop_event.clear()
        countdown_msg = (
            f"请在 {delay_sec:.1f} 秒内点击目标输入框，将从第 {start_idx + 1} 字继续…"
            if start_idx > 0
            else f"请在 {delay_sec:.1f} 秒内点击目标输入框…"
        )
        self._update(
            phase="countdown",
            remaining=delay_sec,
            typed=start_idx,
            total=total,
            can_resume=False,
            resume_index=start_idx,
            message=countdown_msg,
        )

        self._worker = threading.Thread(
            target=self._run,
            args=(
                normalized,
                delay_sec,
                interval_ms,
                bool(jitter),
                bool(punctuation_pause),
                start_idx,
            ),
            daemon=True,
        )
        self._worker.start()
        return {"ok": True}

    def resume(
        self,
        text: str,
        delay_sec: float = 3.0,
        interval_ms: float = 28.0,
        jitter: bool = True,
        punctuation_pause: bool = True,
    ) -> dict:
        normalized = (text or "").replace("\r\n", "\n").replace("\r", "\n")
        with self._lock:
            if self._state["phase"] in ("countdown", "typing"):
                return {"ok": False, "error": "正在输入中，请先停止"}
            resume_idx = self._resume_index
            same_text = normalized == self._last_text
        if not same_text or resume_idx <= 0 or resume_idx >= len(normalized):
            return {"ok": False, "error": "文本已改动或没有可继续的进度，请重新开始"}
        return self.start(
            text=normalized,
            delay_sec=delay_sec,
            interval_ms=interval_ms,
            jitter=jitter,
            punctuation_pause=punctuation_pause,
            start_index=resume_idx,
        )

    def stop(self) -> dict:
        self._stop_event.set()
        return {"ok": True}

    def _run(
        self,
        text: str,
        delay_sec: float,
        interval_ms: float,
        jitter: bool,
        punctuation_pause: bool,
        start_index: int = 0,
    ) -> None:
        total = len(text)
        # 清理开始前残留的 Esc 状态
        is_esc_pressed()

        remaining = delay_sec
        while remaining > 0:
            if self._stop_event.is_set() or is_esc_pressed():
                can_resume = 0 < start_index < total
                with self._lock:
                    self._resume_index = start_index if can_resume else 0
                self._update(
                    phase="stopped",
                    remaining=0.0,
                    typed=start_index,
                    total=total,
                    can_resume=can_resume,
                    resume_index=start_index if can_resume else 0,
                    message=(
                        f"已暂停 · 已输入 {start_index} / {total} 字（可点「继续打字」接着录入）"
                        if can_resume
                        else "已取消本次输入"
                    ),
                )
                return
            self._update(
                phase="countdown",
                remaining=round(remaining, 1),
                message=(
                    f"请在 {remaining:.1f} 秒内点击目标输入框，将从第 {start_index + 1} 字继续…"
                    if start_index > 0
                    else f"请在 {remaining:.1f} 秒内点击目标输入框…"
                ),
            )
            step = min(0.1, remaining)
            time.sleep(step)
            remaining -= step

        is_esc_pressed()
        self._update(
            phase="typing",
            remaining=0.0,
            typed=start_index,
            total=total,
            can_resume=False,
            resume_index=start_index,
            message=f"正在输入 {start_index} / {total} 字（按 Esc 急停）",
        )

        base_sec = interval_ms / 1000.0
        for idx in range(start_index + 1, total + 1):
            ch = text[idx - 1]
            if self._stop_event.is_set() or is_esc_pressed():
                done_count = idx - 1
                can_resume = 0 < done_count < total
                with self._lock:
                    self._resume_index = done_count if can_resume else 0
                self._update(
                    phase="stopped",
                    typed=done_count,
                    total=total,
                    can_resume=can_resume,
                    resume_index=done_count if can_resume else 0,
                    message=(
                        f"已暂停 · 已输入 {done_count} / {total} 字（可点「继续打字」接着录入）"
                        if can_resume
                        else f"已中止 · 已输入 {done_count} / {total} 字"
                    ),
                )
                return

            if ch == "\n":
                send_vk(VK_RETURN)
            elif ch == "\t":
                send_vk(VK_TAB)
            else:
                send_unicode_char(ch)

            if idx % 3 == 0 or idx == total:
                self._update(
                    phase="typing",
                    typed=idx,
                    total=total,
                    message=f"正在输入 {idx} / {total} 字（按 Esc 急停）",
                )

            if base_sec > 0 and idx < total:
                sleep_sec = base_sec
                if jitter:
                    sleep_sec = max(0.002, base_sec * random.uniform(0.7, 1.35))
                if punctuation_pause and ch in PUNCTUATION_PAUSE:
                    sleep_sec += min(0.14, base_sec * random.uniform(1.6, 2.8))
                elif punctuation_pause and ch == "\n":
                    sleep_sec += min(0.2, base_sec * 2.2)
                time.sleep(sleep_sec)

        with self._lock:
            self._resume_index = 0
        self._update(
            phase="done",
            typed=total,
            total=total,
            can_resume=False,
            resume_index=0,
            message=f"输入完成 · 共 {total} 字",
        )
