# -*- coding: utf-8 -*-
"""生成北杉系列「模拟打字台」图标（dusk 深场圆角方底 + ∞ 母题 + 极简现代键盘）。"""

from __future__ import annotations

import base64
import io
import shutil
import subprocess
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
INF_WEBP = Path(r"D:\router\blog\public\art\inf-logo.webp")

TILE = 256
SCALE = 2
SIZE = TILE * SCALE


def inf_mask_data_url() -> tuple[str, float] | None:
    if not INF_WEBP.is_file():
        return None
    im = Image.open(INF_WEBP).convert("RGBA")
    bbox = im.getchannel("A").getbbox()
    if bbox:
        im = im.crop(bbox)
    w = 420
    h = max(1, round(im.size[1] * w / im.size[0]))
    im = im.resize((w, h), Image.LANCZOS)
    flat = Image.new("RGBA", im.size, (0, 0, 0, 255))
    flat.putalpha(im.getchannel("A"))
    buf = io.BytesIO()
    flat.save(buf, "PNG", optimize=True)
    return ("data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()), h / w


def build_html() -> str:
    mask_info = inf_mask_data_url()
    if mask_info:
        mask_url, ratio = mask_info
        inf_w = 148
        inf_h = round(inf_w * ratio)
        inf_top = 34
        inf_css = f"""
        #inf {{
          position: absolute;
          left: {(TILE - inf_w) // 2}px;
          top: {inf_top}px;
          width: {inf_w}px;
          height: {inf_h}px;
          background: #4caf50;
          -webkit-mask-image: url({mask_url});
          -webkit-mask-size: 100% 100%;
          -webkit-mask-repeat: no-repeat;
        }}"""
        inf_html = '<div id="inf"></div>'
    else:
        inf_css = ""
        inf_html = """
        <svg width="256" height="256" viewBox="0 0 256 256" style="position:absolute;left:0;top:0">
          <path d="M84 68c-16 0-26 11-26 24s10 24 26 24c22 0 34-24 44-24s22 24 44 24c16 0 26-11 26-24s-10-24-26-24c-22 0-34 24-44 24s-22-24-44-24Z"
                fill="none" stroke="#4caf50" stroke-width="18" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>"""

    # 现代机械键盘主体（与写作台的复古打字机清晰区分，同时沿用纸白 #fafaf7 + 墨黑 #0b100e + 翠绿 #4caf50）
    keyboard_svg = """
    <svg width="256" height="256" viewBox="0 0 256 256" style="position:absolute;left:0;top:0">
      <!-- 连接指示光点（象征自动输入脉冲） -->
      <rect x="116" y="106" width="24" height="6" rx="3" fill="#4caf50" opacity="0.88"/>

      <!-- 键盘纸白机身 -->
      <rect x="34" y="122" width="188" height="96" rx="20" fill="#fafaf7"/>

      <!-- 第一排 4 枚键帽 -->
      <rect x="52"  y="138" width="28" height="19" rx="5.5" fill="#0b100e"/>
      <rect x="90"  y="138" width="28" height="19" rx="5.5" fill="#0b100e"/>
      <rect x="128" y="138" width="28" height="19" rx="5.5" fill="#0b100e"/>
      <rect x="166" y="138" width="38" height="19" rx="5.5" fill="#0b100e"/>

      <!-- 第二排 3 枚普通键 + 1 枚翠绿回车触发键 -->
      <rect x="52"  y="165" width="32" height="19" rx="5.5" fill="#0b100e"/>
      <rect x="94"  y="165" width="28" height="19" rx="5.5" fill="#0b100e"/>
      <rect x="132" y="165" width="28" height="19" rx="5.5" fill="#0b100e"/>
      <rect x="170" y="165" width="34" height="19" rx="5.5" fill="#4caf50"/>

      <!-- 第三排：左右修饰键 + 加长空格键 -->
      <rect x="52"  y="192" width="24" height="14" rx="5" fill="#0b100e"/>
      <rect x="86"  y="192" width="84" height="14" rx="5" fill="#0b100e"/>
      <rect x="180" y="192" width="24" height="14" rx="5" fill="#0b100e"/>
    </svg>"""

    return f"""<!doctype html><meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; background: transparent; }}
  #tile {{
    position: relative;
    width: {TILE}px;
    height: {TILE}px;
    border-radius: 52px;
    background: radial-gradient(120% 120% at 30% 18%, #131b17 0%, #0b100e 72%);
    box-shadow: inset 0 0 0 1px #ffffff1f;
    overflow: hidden;
  }}
  {inf_css}
</style>
<div id="tile">
  {keyboard_svg}
  {inf_html}
</div>"""


def main() -> None:
    html_path = HERE / "_icon_render.html"
    png_path = HERE / "autotyper.png"
    ico_path = HERE / "autotyper.ico"
    prof_dir = HERE / "_chrome_icon_prof"

    html_path.write_text(build_html(), encoding="utf-8")
    shutil.rmtree(prof_dir, ignore_errors=True)
    png_path.unlink(missing_ok=True)

    subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={prof_dir}",
            f"--window-size={TILE},{TILE}",
            f"--force-device-scale-factor={SCALE}",
            "--default-background-color=00000000",
            f"--screenshot={png_path}",
            html_path.as_uri(),
        ],
        check=True,
        capture_output=True,
        timeout=60,
    )

    im = Image.open(png_path).convert("RGBA")
    im.save(
        ico_path,
        format="ICO",
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
    )

    shutil.rmtree(prof_dir, ignore_errors=True)
    html_path.unlink(missing_ok=True)
    print(f"OK: {png_path} ({im.size}) -> {ico_path} ({ico_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
